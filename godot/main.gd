extends Node3D
## Real-time stage for the Sagar Roadways site. The page (HTML) sends commands
## through window.sagar.send(json); this script answers through window.sagar.on(json).

const LANE := -2.4
const STRETCH := 96.0
var fleet: Dictionary
var buses := {}          # id -> {root, shell, details, cabin, wheels, info, cabin_mats}
var words := {}
var current := ""
var chunks: Array[Node3D] = []
var ground_mat: ShaderMaterial
var sea_mat: ShaderMaterial
var solid: ShaderMaterial
var glass_mats: Array[ShaderMaterial] = []
var led_mats: Array[StandardMaterial3D] = []
var env: Environment
var fill: DirectionalLight3D
var sun: DirectionalLight3D
var cam: Camera3D
var markers: Node3D
var marker_mats := {}
var seat_state := {}
var seat_nodes := {}
var web := false
var js_cb = null
var js_sagar = null

var mode := "hero"       # hero | fly | aisle | seat | top
var yaw := 0.0
var pitch := 0.0
var yaw_v := 0.0
var pitch_v := 0.0
var look_yaw := 0.0      # smoothed
var look_pitch := 0.0
var pos := Vector3.ZERO  # smoothed camera position
var aisle_t := 0.12
var deck := "lower"
var seat := {}
var travel := 0.0
var speed := 0.0
var riding := false
var switching := false
var drag := false
var drag_from := Vector2.ZERO
var moved := 0.0
var hover := ""
var intro := 0.0
var slow := 0.0
var frames := 0
var quality := 2
var panel := 0.30        # share of the screen height the bottom panel covers
var clock := 0.0
var touches := {}

func _ready() -> void:
	web = OS.has_feature("web")
	fleet = JSON.parse_string(FileAccess.get_file_as_string("res://data/fleet.json"))
	_bridge()
	_stage()
	if web and JavaScriptBridge.eval("!!window.sagar.light", true):
		_set_quality(1)
	var n := 0
	for b in fleet.buses:
		_load_bus(b)
		n += 1
		_emit({"ev": "loading", "p": float(n) / fleet.buses.size()})
		await get_tree().process_frame
	# Draw every bus once behind the loading screen so nothing stutters later.
	var k := 0
	for id in buses:
		buses[id].root.visible = true
		buses[id].root.position = Vector3(-k * 1.5, 0, LANE)
		words[id].visible = true
		k += 1
	_glass(0.0)
	for i in 3:
		await get_tree().process_frame
	for id in buses:
		buses[id].root.visible = false
		words[id].visible = false
	var first: String = fleet.buses[2].id
	if web:
		var want = JavaScriptBridge.eval("window.sagar.first||''", true)
		if want is String and buses.has(want):
			first = want
	_show(first)
	pos = _hero_pos()
	_emit({"ev": "ready", "id": current})
	if not web:
		_shots()

func _bridge() -> void:
	if web:
		js_sagar = JavaScriptBridge.get_interface("sagar")
		js_cb = JavaScriptBridge.create_callback(func(a): _command(JSON.parse_string(a[0])))
		js_sagar.send = js_cb

func _emit(d: Dictionary) -> void:
	if js_sagar:
		js_sagar.on(JSON.stringify(d))

func _tex(n: String) -> Texture2D:
	return load("res://tex/" + n)

# ---------------------------------------------------------------- stage
func _stage() -> void:
	env = Environment.new()
	var sky := Sky.new()
	var pan := PanoramaSkyMaterial.new()
	pan.panorama = _tex("sky.jpg")
	sky.sky_material = pan
	sky.radiance_size = Sky.RADIANCE_SIZE_256
	env.background_mode = Environment.BG_SKY
	env.sky = sky
	env.ambient_light_source = Environment.AMBIENT_SOURCE_SKY
	env.ambient_light_energy = 0.9
	env.reflected_light_source = Environment.REFLECTION_SOURCE_SKY
	env.sky_rotation = Vector3(0, PI, 0)
	env.tonemap_mode = Environment.TONE_MAPPER_LINEAR
	env.fog_enabled = true
	env.fog_light_color = Color(0.72, 0.55, 0.46)
	env.fog_density = 0.0016
	env.fog_sky_affect = 0.0
	env.fog_sun_scatter = 0.12
	env.glow_enabled = true
	env.glow_intensity = 0.45
	env.glow_bloom = 0.0
	env.glow_hdr_threshold = 1.0
	var we := WorldEnvironment.new()
	we.environment = env
	add_child(we)
	sun = DirectionalLight3D.new()
	sun.light_color = Color(1.0, 0.70, 0.44)
	sun.light_energy = 2.0
	sun.shadow_enabled = true
	sun.shadow_blur = 2.6
	sun.shadow_opacity = 0.9
	sun.directional_shadow_max_distance = 46.0
	sun.directional_shadow_mode = DirectionalLight3D.SHADOW_PARALLEL_2_SPLITS
	add_child(sun)
	sun.look_at_from_position(Vector3(-0.38, 0.30, -0.92), Vector3.ZERO)
	fill = DirectionalLight3D.new()
	fill.light_color = Color(0.96, 0.97, 1.0)
	fill.light_energy = 0.42
	fill.light_specular = 0.35
	add_child(fill)
	fill.look_at_from_position(Vector3(0.75, 0.62, 1.0), Vector3.ZERO)
	cam = Camera3D.new()
	cam.near = 0.05
	cam.far = 4000.0
	add_child(cam)
	cam.make_current()

	ground_mat = ShaderMaterial.new()
	ground_mat.shader = load("res://shaders/ground.gdshader")
	for t in ["asphalt", "asphalt_n", "grass", "sand", "road_wear"]:
		ground_mat.set_shader_parameter(t.trim_prefix("road_"), _tex(t + ".png"))
	# cross-section of the land from the hills down to the water
	var prof := [[260.0, 7.0], [80.0, 1.6], [30.0, 0.35], [15.0, 0.0], [5.6, 0.0], [-7.0, 0.0], [-7.4, -0.25], [-14.0, -0.9], [-22.0, -1.7], [-36.0, -3.6]]
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var xs: Array[float] = []
	for i in 41:
		xs.append(-600.0 + i * 30.0)
	for i in prof.size() - 1:
		for j in xs.size() - 1:
			var a := Vector3(xs[j], prof[i][1], prof[i][0])
			var b := Vector3(xs[j + 1], prof[i][1], prof[i][0])
			var c := Vector3(xs[j + 1], prof[i + 1][1], prof[i + 1][0])
			var d := Vector3(xs[j], prof[i + 1][1], prof[i + 1][0])
			for v in [a, d, c, a, c, b]:
				st.set_uv(Vector2(v.x, v.z))
				st.add_vertex(v)
	st.index()
	st.generate_normals()
	st.generate_tangents()
	var gm := MeshInstance3D.new()
	gm.mesh = st.commit()
	gm.material_override = ground_mat
	gm.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(gm)
	sea_mat = ShaderMaterial.new()
	sea_mat.shader = load("res://shaders/sea.gdshader")
	sea_mat.set_shader_parameter("waves", _tex("water_n.png"))
	var sea := MeshInstance3D.new()
	var pm := PlaneMesh.new()
	pm.size = Vector2(6000, 3000)
	pm.subdivide_width = 20
	pm.subdivide_depth = 20
	sea.mesh = pm
	sea.position = Vector3(0, -1.75, -1518)
	sea.material_override = sea_mat
	sea.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(sea)

	var world: Node3D = load("res://models/world.glb").instantiate()
	var src := world.find_child("chunk") as MeshInstance3D
	_world_mats(src.mesh)
	var chunk := _merge(src.mesh, ["w_leaf"])
	for k in range(-3, 4):
		var c := MeshInstance3D.new()
		c.mesh = chunk
		c.set_meta("k", k)
		if absi(k) > 1:
			c.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		add_child(c)
		chunks.append(c)
	for b in fleet.buses:
		var w := MeshInstance3D.new()
		w.mesh = (world.find_child("word_" + b.id) as MeshInstance3D).mesh
		var m := _paint(null, Color(b.word))
		m.set_shader_parameter("dust", 0.0)
		w.material_override = m
		w.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		w.visible = false
		add_child(w)
		words[b.id] = w
	world.free()
	markers = Node3D.new()
	add_child(markers)

func _world_mats(mesh: Mesh) -> void:
	for i in mesh.get_surface_count():
		var m: StandardMaterial3D = mesh.surface_get_material(i).duplicate()
		m.cull_mode = BaseMaterial3D.CULL_DISABLED
		m.roughness = 0.85
		var n := mesh.surface_get_material(i).resource_name
		if n == "w_leaf":
			m.backlight_enabled = true
			m.backlight = Color(0.10, 0.09, 0.015)
			m.roughness = 0.6
		if n == "w_lamp":
			m.emission_enabled = true
			m.emission = Color(1, 0.78, 0.5)
			m.emission_energy_multiplier = 3.0
		if n == "w_steel":
			m.metallic = 0.8
			m.roughness = 0.4
		m.resource_name = n
		mesh.surface_set_material(i, m)

## Joins all plain-coloured surfaces of a mesh into one, so it costs one draw instead of ten.
func _merge(mesh: Mesh, keep: Array) -> ArrayMesh:
	var out := ArrayMesh.new()
	var v := PackedVector3Array()
	var n := PackedVector3Array()
	var c := PackedColorArray()
	var u := PackedVector2Array()
	var ao := PackedVector2Array()
	var ix := PackedInt32Array()
	for i in mesh.get_surface_count():
		var m := mesh.surface_get_material(i)
		var a := mesh.surface_get_arrays(i)
		if not m is StandardMaterial3D or m.albedo_texture or m.transparency != 0 or m.shading_mode == 0 or keep.has(m.resource_name):
			out.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, a)
			out.surface_set_material(out.get_surface_count() - 1, m)
			continue
		var base := v.size()
		var count: int = a[Mesh.ARRAY_VERTEX].size()
		v.append_array(a[Mesh.ARRAY_VERTEX])
		n.append_array(a[Mesh.ARRAY_NORMAL])
		var col: Color = m.albedo_color
		col.a = m.emission_energy_multiplier / 4.0 if m.emission_enabled else 0.0
		var cs := PackedColorArray()
		cs.resize(count)
		cs.fill(col)
		c.append_array(cs)
		var us := PackedVector2Array()
		us.resize(count)
		us.fill(Vector2(m.roughness, m.metallic))
		u.append_array(us)
		var shade: PackedVector2Array = []
		shade.resize(count)
		shade.fill(Vector2.ONE)
		if a[Mesh.ARRAY_COLOR] != null:
			for k in count:
				shade[k].x = a[Mesh.ARRAY_COLOR][k].r
		ao.append_array(shade)
		for k in a[Mesh.ARRAY_INDEX]:
			ix.append(base + k)
	if v.size() > 0:
		var arr := []
		arr.resize(Mesh.ARRAY_MAX)
		arr[Mesh.ARRAY_VERTEX] = v
		arr[Mesh.ARRAY_NORMAL] = n
		arr[Mesh.ARRAY_COLOR] = c
		arr[Mesh.ARRAY_TEX_UV2] = u
		arr[Mesh.ARRAY_TEX_UV] = ao
		arr[Mesh.ARRAY_INDEX] = ix
		out.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arr)
		if solid == null:
			solid = ShaderMaterial.new()
			solid.shader = load("res://shaders/solid.gdshader")
			solid.set_shader_parameter("around", _tex("around.jpg"))
			solid.set_shader_parameter("wear", _tex("road_wear.png"))
		out.surface_set_material(out.get_surface_count() - 1, solid)
	return out

# ---------------------------------------------------------------- buses
func _paint(tex: Texture2D, tint := Color.WHITE) -> ShaderMaterial:
	var m := ShaderMaterial.new()
	m.shader = load("res://shaders/paint.gdshader")
	m.set_shader_parameter("around", _tex("around.jpg"))
	m.set_shader_parameter("wear", _tex("road_wear.png"))
	if tex:
		m.set_shader_parameter("albedo_tex", tex)
	m.set_shader_parameter("tint", tint)
	return m

func _ext(n: String, src: StandardMaterial3D, b: Dictionary) -> Material:
	if n == "livery":
		return _paint(_tex("livery_%s.png" % b.id))
	if n == "glass" or n == "windshield":
		var g := ShaderMaterial.new()
		g.shader = load("res://shaders/glass.gdshader")
		g.set_shader_parameter("around", _tex("around.jpg"))
		g.set_shader_parameter("tint", 0.80 if n == "glass" else 0.42)
		glass_mats.append(g)
		return g
	var m := StandardMaterial3D.new()
	m.resource_name = n
	m.albedo_color = src.albedo_color
	m.roughness = src.roughness
	m.metallic = src.metallic
	m.cull_mode = BaseMaterial3D.CULL_DISABLED
	match n:
		"headlight", "drl", "tail", "amber":
			m.emission_enabled = true
			m.emission = src.albedo_color
			m.emission_energy_multiplier = {"headlight": 1.6, "drl": 3.0, "tail": 1.4, "amber": 1.8}[n]
		"ledboard", "ledrear", "screen", "led":
			m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
			m.cull_mode = BaseMaterial3D.CULL_BACK if n.begins_with("ledb") else BaseMaterial3D.CULL_DISABLED
			if n == "led":
				m.albedo_color = Color(b.cabin.led).lerp(Color.WHITE, 0.35) * 1.5
			else:
				m.albedo_color = Color.WHITE * (1.5 if n != "screen" else 1.0)
				m.albedo_texture = _tex({"ledboard": "led_front.png", "ledrear": "led_rear.png", "screen": "screen_%s.png" % b.id}[n])
		"gloss":
			m.roughness = 0.08
			m.metallic_specular = 0.7
	return m

func _cabin(n: String, src: StandardMaterial3D, b: Dictionary) -> ShaderMaterial:
	var m := ShaderMaterial.new()
	m.shader = load("res://shaders/cabin.gdshader")
	m.set_shader_parameter("tint", src.albedo_color)
	var spec := {
		"c_bed": ["quilt_n.png", 1.6, 0.55, 0.0], "c_seat": ["leather_n.png", 2.2, 0.35, 0.35], "c_seat2": ["quilt_n.png", 3.4, 0.5, 0.35],
		"c_curtain": ["fabric_n.png", 3.0, 0.45, 0.25], "c_blanket": ["fabric_n.png", 3.0, 0.5, 0.2], "c_pillow": ["leather_n.png", 1.2, 0.2, 0.0],
		"c_wall": ["leather_n.png", 3.0, 0.05, 0.0], "c_floor": ["leather_n.png", 1.0, 0.0, 0.25]}
	if spec.has(n):
		m.set_shader_parameter("normal_tex", _tex(spec[n][0]))
		m.set_shader_parameter("uv_scale", spec[n][1])
		m.set_shader_parameter("bump", spec[n][2])
		m.set_shader_parameter("sheen", spec[n][3])
	if n == "c_floor":
		m.set_shader_parameter("albedo_tex", _tex("wood.png"))
		m.set_shader_parameter("tint", Color(b.cabin.floor))
		m.set_shader_parameter("uv_scale", 0.9)
	return m

func _load_bus(b: Dictionary) -> void:
	var root := Node3D.new()
	add_child(root)
	var g: Node3D = load("res://models/%s.glb" % b.id).instantiate()
	root.add_child(g)
	var out := {"root": root, "info": b, "wheels": [], "cabin_mats": []}
	for n in ["shell", "details", "wheel", "cabin"]:
		var mi := g.find_child(n) as MeshInstance3D
		out[n] = mi
		for i in mi.mesh.get_surface_count():
			var s := mi.mesh.surface_get_material(i) as StandardMaterial3D
			var name_ := s.resource_name
			var m: Material
			if name_.begins_with("c_"):
				m = _cabin(name_, s, b)
				out.cabin_mats.append(m)
			else:
				m = _ext(name_, s, b)
			mi.mesh.surface_set_material(i, m)
		if n != "cabin":
			mi.mesh = _merge(mi.mesh, [])
	out.cabin.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	var w: MeshInstance3D = out.wheel
	for x in [b.front_axle] + b.rear_axles:
		for s in [-1.0, 1.0]:
			var c := MeshInstance3D.new()
			c.mesh = w.mesh
			c.position = Vector3(x, b.wheel_r, s * b.wheel_y)
			c.set_meta("s", s)
			root.add_child(c)
			out.wheels.append(c)
	w.visible = false
	var sh := MeshInstance3D.new()
	var q := PlaneMesh.new()
	q.size = Vector2(b.length + 1.6, 4.6)
	sh.mesh = q
	var sm := ShaderMaterial.new()
	sm.shader = load("res://shaders/contact.gdshader")
	sh.material_override = sm
	sh.position.y = 0.025
	sh.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	root.add_child(sh)
	# tinted windows keep the sun out: a shadow-only box behind the glass
	var tb := BoxMesh.new()
	tb.size = Vector3(b.length - 1.9, 1.62, 2.42)
	var tm := ShaderMaterial.new()
	tm.shader = load("res://shaders/solid.gdshader")
	var tint := MeshInstance3D.new()
	tint.mesh = tb
	tint.material_override = tm
	tint.position = Vector3(-0.1, 2.62, 0)
	tint.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY
	root.add_child(tint)
	out.tint = tint
	root.position = Vector3(0, 0, LANE)
	root.visible = false
	buses[b.id] = out

func _word_place(id: String, up: float) -> void:
	var w: MeshInstance3D = words[id]
	var b: Dictionary = buses[id].info
	var ratio: float = w.mesh.get_aabb().size.x
	var s: float = minf(12.5 / ratio, 3.7)
	var high := 2.75
	var base: float = 4.0 - (14.6 - b.length) * 0.22
	w.scale = Vector3(s, high, s * 0.6)
	w.position = Vector3(-b.length * 0.5 - 0.6 + ratio * s * 0.5, base - (1.0 - up) * (high + base + 0.5), -6.0)

func _show(id: String) -> void:
	current = id
	for k in buses:
		buses[k].root.visible = k == id
		words[k].visible = k == id
	buses[id].root.position = Vector3(0, 0, LANE)
	_word_place(id, 1.0)
	_glass(0.0)

func _glass(clear: float) -> void:
	for m in glass_mats:
		m.set_shader_parameter("clear", clear)
	for id in buses:
		buses[id].tint.visible = clear < 0.5

func _switch(id: String) -> void:
	if id == current or not buses.has(id):
		return
	if mode != "hero":
		_show(id)
		_hero()
		return
	while switching:
		await get_tree().process_frame
	if id == current:
		return
	switching = true
	var old := current
	current = id
	var a: Node3D = buses[old].root
	var b: Node3D = buses[id].root
	b.position = Vector3(-46, 0, LANE)
	b.visible = true
	words[id].visible = true
	_word_place(id, 0.0)
	var t := create_tween().set_parallel(true)
	t.tween_property(a, "position:x", 46.0, 1.15).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_IN)
	t.tween_property(b, "position:x", 0.0, 1.45).set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_OUT).set_delay(0.25)
	t.tween_method(func(v): _word_place(old, v), 1.0, 0.0, 0.5).set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_IN)
	t.tween_method(func(v): _word_place(id, v), 0.0, 1.0, 0.8).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT).set_delay(0.75)
	await t.finished
	a.visible = false
	words[old].visible = false
	switching = false
	_emit({"ev": "arrived", "id": id})

# ---------------------------------------------------------------- commands from the page
func _command(d: Dictionary) -> void:
	match d.cmd:
		"select": _switch(d.id)
		"enter": _enter()
		"exit": _hero()
		"aisle":
			if d.has("t"): aisle_t = d.t
			if d.has("deck") and d.deck != deck:
				deck = d.deck
				_paint_markers()
			if d.get("go", false): _aisle()
		"top": _top()
		"sit": _sit(d.id)
		"seats":
			seat_state = d.map
			_paint_markers()
		"ride": riding = d.on
		"panel": panel = d.h
		"look":
			yaw += d.get("x", 0.0)
			pitch = clampf(pitch + d.get("y", 0.0), -1.0, 1.0)

func _word_hidden(h: bool) -> void:
	words[current].visible = not h

func _hero() -> void:
	mode = "hero"
	markers.visible = false
	_clip(100.0)
	buses[current].shell.visible = true
	buses[current].details.visible = true
	_word_hidden(false)
	_glass(0.0)
	yaw = 0.0
	pitch = 0.0
	look_yaw = 0.0
	look_pitch = 0.0
	pos = _hero_pos() * 1.0
	_emit({"ev": "mode", "mode": mode})

func _enter() -> void:
	if mode == "fly":
		return
	while switching:
		await get_tree().process_frame
	mode = "fly"
	var b: Dictionary = buses[current].info
	var a := cam.global_transform
	var nose := Vector3(b.length * 0.5 + 3.2, 2.75, LANE)
	var inside := Vector3(b.length * 0.5 - 1.0, 2.75, LANE)
	var f0 := cam.fov
	var t := create_tween()
	t.tween_method(func(k: float):
		var p := a.origin.lerp(nose, k)
		p += Vector3(3.0, 0.4, 2.5) * sin(k * PI)
		var q := a.basis.get_rotation_quaternion().slerp(Basis.looking_at(Vector3(-1, -0.05, 0)).get_rotation_quaternion(), smoothstep(0.1, 0.95, k))
		cam.global_transform = Transform3D(Basis(q), p)
		cam.fov = lerpf(f0, 55.0, k), 0.0, 1.0, 1.25).set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_IN_OUT)
	t.tween_callback(func(): _emit({"ev": "dip"}))
	t.tween_property(cam, "position", inside, 0.38).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_IN)
	await t.finished
	aisle_t = 0.06
	deck = "lower"
	_aisle(true)
	pos = _aisle_pos() + Vector3(-0.5, 0, 0)

func _aisle(fresh := false) -> void:
	mode = "aisle"
	_clip(100.0)
	buses[current].shell.visible = true
	buses[current].details.visible = true
	_word_hidden(true)
	_glass(1.0)
	markers.visible = true
	_paint_markers()
	yaw = 0.0
	pitch = -0.10
	if fresh:
		look_yaw = 0.0
		look_pitch = -0.10
	_emit({"ev": "mode", "mode": mode})

func _top() -> void:
	mode = "top"
	buses[current].shell.visible = false
	buses[current].details.visible = false
	_word_hidden(true)
	_clip(2.36 if deck == "lower" and _has_upper() else (3.40 if _has_upper() else 3.10))
	markers.visible = true
	_paint_markers()
	_emit({"ev": "mode", "mode": mode})

func _has_upper() -> bool:
	for s in buses[current].info.seats:
		if s.deck == "upper":
			return true
	return false

func _sit(id: String) -> void:
	for s in buses[current].info.seats:
		if s.id == id:
			seat = s
	mode = "seat"
	_clip(100.0)
	buses[current].shell.visible = true
	buses[current].details.visible = true
	_word_hidden(true)
	_glass(1.0)
	markers.visible = false
	var side := signf(-seat.y)       # which way the window is, in Godot z
	yaw = -side * (0.55 if seat.kind == "seat" else 0.42)
	pitch = -0.10 if seat.kind == "seat" else -0.16
	_emit({"ev": "mode", "mode": mode, "id": id})

func _clip(y: float) -> void:
	for m in buses[current].cabin_mats:
		m.set_shader_parameter("clip_y", y)

# ---------------------------------------------------------------- seat markers
func _paint_markers() -> void:
	for c in markers.get_children():
		c.queue_free()
	seat_nodes.clear()
	if mode != "aisle" and mode != "top":
		return
	for s in buses[current].info.seats:
		if s.deck != deck and (mode == "top" or true):
			continue
		var st: String = seat_state.get(s.id, "free")
		var sz := Vector2(0.38, s.w - 0.10) if s.kind == "seat" else Vector2(s.l * 0.50, s.w - 0.12)
		var mi := MeshInstance3D.new()
		var pm := PlaneMesh.new()
		pm.size = sz + Vector2(0.10, 0.10)
		mi.mesh = pm
		var key := "%s_%.2f_%.2f" % [st, pm.size.x, pm.size.y]
		if not marker_mats.has(key):
			var m := ShaderMaterial.new()
			m.shader = load("res://shaders/marker.gdshader")
			m.set_shader_parameter("size", pm.size)
			m.set_shader_parameter("color", {"free": Color("#2fe08a"), "taken": Color("#e2483d"), "mine": Color("#ffc53a")}[st])
			m.set_shader_parameter("fill", {"free": 0.30, "taken": 0.16, "mine": 0.92}[st])
			m.set_shader_parameter("pulse", 1.0 if st == "free" else 0.0)
			marker_mats[key] = m
		mi.material_override = marker_mats[key]
		mi.position = _seat_pos(s) + (Vector3(0.09, 0.03, 0) if s.kind == "seat" else Vector3(s.l * 0.5 - 0.42, 0.05, 0))
		markers.add_child(mi)
		seat_nodes[s.id] = mi

func _seat_pos(s: Dictionary) -> Vector3:
	return Vector3(s.x, s.z, -s.y + LANE)

func _pick(p: Vector2) -> String:
	var o := cam.project_ray_origin(p)
	var d := cam.project_ray_normal(p)
	var best := 1e9
	var hit := ""
	for s in buses[current].info.seats:
		if s.deck != deck:
			continue
		var c := _seat_pos(s)
		var box: AABB
		if s.kind == "seat":
			box = AABB(c + Vector3(-0.32, -0.12, -s.w * 0.5), Vector3(0.66, 0.95, s.w))
		else:
			box = AABB(c + Vector3(-0.35, -0.16, -s.w * 0.5), Vector3(s.l, 0.36, s.w))
		var r = box.intersects_ray(o, d)
		if r != null and not box.has_point(o):
			var l := o.distance_to(r)
			if l < best:
				best = l
				hit = s.id
	return hit

# ---------------------------------------------------------------- input
func _unhandled_input(e: InputEvent) -> void:
	if mode == "fly":
		return
	if e is InputEventMouseButton:
		if e.button_index == MOUSE_BUTTON_LEFT:
			if e.pressed:
				drag = true
				moved = 0.0
				drag_from = e.position
				_emit({"ev": "press"})
			else:
				drag = false
				if moved < 7.0 and (mode == "aisle" or mode == "top"):
					var id := _pick(e.position)
					if id != "":
						_emit({"ev": "pick", "id": id})
				elif moved > 60.0 and mode == "hero" and e.position.distance_to(drag_from) > 60.0:
					_emit({"ev": "dragged"})
		elif e.pressed and mode == "aisle" and e.button_index in [MOUSE_BUTTON_WHEEL_UP, MOUSE_BUTTON_WHEEL_DOWN]:
			var dir := 1.0 if e.button_index == MOUSE_BUTTON_WHEEL_UP else -1.0
			aisle_t = clampf(aisle_t + dir * signf(cos(yaw) + 0.001) * 0.035, 0.0, 1.0)
			_emit({"ev": "walk", "t": aisle_t})
	elif e is InputEventMouseMotion:
		if drag:
			moved += e.relative.length()
			var h := float(get_viewport().get_visible_rect().size.y)
			if mode == "hero":
				yaw -= e.relative.x / h * 2.6
				pitch = clampf(pitch + e.relative.y / h * 1.2, -0.10, 0.62)
			else:
				yaw += e.relative.x / h * 2.0
				pitch = clampf(pitch + e.relative.y / h * 2.0, -1.25, 1.25)
		elif mode == "aisle" or mode == "top":
			var id := _pick(e.position)
			if id != hover:
				hover = id
				Input.set_default_cursor_shape(Input.CURSOR_POINTING_HAND if id != "" else Input.CURSOR_ARROW)
				_emit({"ev": "hover", "id": id})

# ---------------------------------------------------------------- camera
func _view() -> Vector2:
	return get_viewport().get_visible_rect().size

func _hero_pos() -> Vector3:
	var v := _view()
	var asp := v.x / maxf(v.y, 1.0)
	var b: Dictionary = buses[current].info
	var fit := maxf(1.0, 1.62 / asp)
	var r: float = (16.7 + (b.length - 12.4) * 0.75) * lerpf(1.0, fit, 0.93)
	var a := deg_to_rad(33.0) + look_yaw
	var el := deg_to_rad(3.2) + look_pitch
	return Vector3(sin(a) * cos(el) * r, 1.7 + sin(el) * r, LANE + cos(a) * cos(el) * r)

func _aisle_pos() -> Vector3:
	var b: Dictionary = buses[current].info
	var y := 2.78
	if _has_upper():
		y = 2.02 if deck == "lower" and b.layout != "mixed" else (3.12 if deck == "upper" else 2.22)
	return Vector3(lerpf(b.span[0] + 0.55, b.span[1] - 0.6, aisle_t), y, LANE + (0.0 if b.layout == "seat22" else (0.0 if b.layout == "suite11" else -0.22)))

func _process(dt: float) -> void:
	dt = minf(dt, 0.1)
	clock += dt
	speed = move_toward(speed, 19.0 if riding else 0.0, dt * (5.0 if riding else 9.0))
	travel += speed * dt
	var s := fposmod(travel, STRETCH)
	ground_mat.set_shader_parameter("scroll", s)
	sea_mat.set_shader_parameter("scroll", s)
	for c in chunks:
		c.position.x = c.get_meta("k") * STRETCH - s
	if current == "":
		return
	for id in buses:
		var b: Dictionary = buses[id]
		if b.root.visible:
			# A coach wheel at speed turns so far per frame that it seems to stand still or run backwards.
			# Never turn it more than 11 degrees a frame, so the eye can follow it.
			var gone: float = speed * dt + b.root.position.x - b.get("last_x", b.root.position.x)
			b.last_x = b.root.position.x
			b.turn = fposmod(b.get("turn", 0.0) - clampf(gone / b.info.wheel_r, -0.19, 0.19), TAU)
			for w in b.wheels:
				var ang: float = b.turn
				w.basis = Basis(Vector3(0, 0, 1), ang) * (Basis(Vector3.UP, PI) if w.get_meta("s") > 0.0 else Basis())
	var bob := speed / 19.0
	var sway := Vector3(0, sin(clock * 11.0) * 0.0025 + sin(clock * 3.1) * 0.006, sin(clock * 1.7) * 0.007) * bob
	var k := 1.0 - exp(-dt * 9.0)
	look_yaw = lerpf(look_yaw, yaw, k)
	look_pitch = lerpf(look_pitch, pitch, k)
	var slowk := 1.0 - exp(-dt * 4.2)
	match mode:
		"hero":
			if not drag and absf(yaw) < 0.001:
				look_yaw += sin(clock * 0.35) * 0.00025
			cam.position = _hero_pos() + sway
			var b: Dictionary = buses[current].info
			cam.fov = 34.0
			# lift the bus above the booking panel
			var dist := cam.position.distance_to(Vector3(0, 1.8, LANE))
			var drop := tan(deg_to_rad(17.0)) * dist * (panel - 0.15)
			cam.look_at(Vector3(-0.35, 2.05 - drop, LANE))
		"aisle", "seat":
			var target := _aisle_pos()
			if mode == "seat":
				var up := (0.60 if _has_upper() else 0.70) if seat.kind == "seat" else (0.52 if seat.deck == "lower" else 0.52)
				target = _seat_pos(seat) + Vector3(-0.02 if seat.kind == "seat" else -0.02, up, 0)
			pos = pos.lerp(target, slowk)
			cam.position = pos + sway
			cam.basis = Basis(Vector3.UP, look_yaw - PI * 0.5) * Basis(Vector3.RIGHT, look_pitch)
			var portrait := _view().x < _view().y
			cam.fov = lerpf(cam.fov, (78.0 if portrait else 66.0) if mode == "seat" else (80.0 if portrait else 68.0), slowk)
		"top":
			var b2: Dictionary = buses[current].info
			var v := _view()
			var asp := v.x / v.y
			var tall := asp < 0.9
			var need: float = b2.length + 1.4 if not tall else 4.0
			var hgt: float = maxf((b2.length + 1.4) / 2.0 / tan(deg_to_rad(20.0)) / maxf(asp, 0.01), 3.6 / tan(deg_to_rad(20.0)) * 0.5 / (1.0 - panel * 1.5))
			if tall:
				hgt = maxf(need / 2.0 / tan(deg_to_rad(20.0)) / asp, (b2.length + 1.0) / 2.0 / tan(deg_to_rad(20.0)) / (0.84 - panel))
			cam.fov = lerpf(cam.fov, 40.0, slowk)
			var shift := tan(deg_to_rad(20.0)) * hgt * (panel - (0.16 if tall else 0.06))      # on phones the header covers the top 16%
			var centre := Vector3(-0.8, 0, LANE)
			pos = pos.lerp(centre + Vector3(0, hgt + 2.0, 0) + (Vector3(-shift, 0, 0) if tall else Vector3(0, 0, shift)), slowk)
			cam.position = pos
			var want := Basis.looking_at(Vector3.DOWN, Vector3.RIGHT if tall else Vector3.FORWARD).get_rotation_quaternion()
			cam.basis = Basis(cam.basis.get_rotation_quaternion().slerp(want, slowk))
	_tune(dt)

## Picture quality steps: 2 full, 1 lighter, 0 lightest. Weak graphics chips start lower.
func _set_quality(q: int) -> void:
	quality = q
	var vp := get_viewport()
	vp.msaa_3d = [Viewport.MSAA_DISABLED, Viewport.MSAA_2X, Viewport.MSAA_4X][q]
	vp.scaling_3d_scale = [0.7, 0.85, 1.0][q]
	env.glow_enabled = q == 2
	sun.directional_shadow_mode = DirectionalLight3D.SHADOW_PARALLEL_2_SPLITS if q == 2 else DirectionalLight3D.SHADOW_ORTHOGONAL
	RenderingServer.directional_shadow_atlas_set_size([1024, 2048, 4096][q], true)
	RenderingServer.directional_soft_shadow_filter_set_quality([2, 2, 4][q])

## Steps down if the device can't hold a smooth frame rate.
func _tune(dt: float) -> void:
	if clock < 2.0 or not web or quality == 0:
		return
	slow += dt
	frames += 1
	if slow > 1.5:
		var fps := frames / slow
		slow = 0.0
		frames = 0
		if fps < 48.0:
			_set_quality(quality - 1)

# ---------------------------------------------------------------- desktop screenshots for checking the look
func _shots() -> void:
	var dir := OS.get_environment("SHOT_DIR")
	if dir == "":
		return
	var only := OS.get_environment("SHOT_BUS")
	if only == "coast":         # the empty road, for the loading screen
		mode = "still"
		buses[current].root.visible = false
		words[current].visible = false
		cam.position = Vector3(0, 1.6, LANE + 15.0)
		cam.rotation = Vector3.ZERO
		cam.fov = 2.0 * rad_to_deg(atan(9.1 / 15.0))
		for i in 30:
			await get_tree().process_frame
		get_viewport().get_texture().get_image().save_png(dir + "/coast.png")
		get_tree().quit()
		return
	if only == "around":        # six pictures for the reflection map
		mode = "still"
		buses[current].root.visible = false
		words[current].visible = false
		cam.position = Vector3(0, 1.6, LANE)
		cam.fov = 90.0
		var faces := {"px": Vector3.RIGHT, "nx": Vector3.LEFT, "pz": Vector3.BACK, "nz": Vector3.FORWARD, "py": Vector3.UP, "ny": Vector3.DOWN}
		for f in faces:
			cam.basis = Basis.looking_at(faces[f], Vector3.UP if absf(faces[f].y) < 0.5 else Vector3.FORWARD)
			for i in 12:
				await get_tree().process_frame
			get_viewport().get_texture().get_image().save_png(dir + "/" + f + ".png")
		get_tree().quit()
		return
	for id in buses:
		if only != "" and only != id:
			continue
		_show(id)
		_hero()
		await _snap(dir, id + "_hero")
		aisle_t = 0.06
		deck = "lower"
		_aisle(true)
		pos = _aisle_pos()
		await _snap(dir, id + "_aisle")
		var list: Array = buses[id].info.seats
		_sit(list[int(list.size() * 0.62)].id)
		await _snap(dir, id + "_seat")
		deck = "upper" if _has_upper() else "lower"
		_top()
		await _snap(dir, id + "_top")
	get_tree().quit()

func _snap(dir: String, n: String) -> void:
	for i in 70:
		await get_tree().process_frame
	get_viewport().get_texture().get_image().save_jpg(dir + "/" + n + ".jpg", 0.9)
