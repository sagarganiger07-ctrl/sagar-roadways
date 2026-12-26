shader_type spatial;
render_mode unshaded, cull_disabled;
// Light was baked in Blender into vertex colour as sqrt(light / 2).
uniform vec3 tint : source_color = vec3(1.0);
uniform sampler2D albedo_tex : source_color, repeat_enable, filter_linear_mipmap_anisotropic, hint_default_white;
uniform sampler2D normal_tex : hint_normal, repeat_enable, filter_linear_mipmap_anisotropic;
uniform float uv_scale = 1.0;
uniform float bump = 0.0;
uniform float sheen = 0.0;
uniform float clip_y = 100.0;
varying vec3 wpos;
void vertex() { wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; }
void fragment() {
	if (wpos.y > clip_y) discard;
	vec2 uv = UV * uv_scale;
	vec3 light = COLOR.rgb * COLOR.rgb * 2.0 + 0.035;
	vec2 n = texture(normal_tex, uv).rg * 2.0 - 1.0;
	float relief = 1.0 + bump * (n.x * 0.5 + n.y * 0.8);
	float rim = pow(1.0 - abs(dot(normalize(NORMAL), normalize(VIEW))), 3.0) * sheen;
	vec3 base = tint * texture(albedo_tex, uv).rgb;
	ALBEDO = light * relief * (base + rim * (base * 0.5 + 0.1));
}
