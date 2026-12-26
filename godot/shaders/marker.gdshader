shader_type spatial;
render_mode unshaded, cull_disabled, depth_draw_never, shadows_disabled;
uniform vec3 color : source_color = vec3(0.2, 0.9, 0.5);
uniform vec2 size = vec2(0.4, 0.4);
uniform float fill = 0.30;
uniform float pulse = 0.0;
void fragment() {
	vec2 q = abs((UV - 0.5) * size) - size * 0.5 + 0.075;
	float d = length(max(q, 0.0)) + min(max(q.x, q.y), 0.0) - 0.06;
	float line = smoothstep(0.012, 0.004, abs(d + 0.012));
	float body = smoothstep(0.004, -0.004, d);
	float halo = exp(-max(d, 0.0) * 60.0) * step(0.0, d) * 0.4;
	ALBEDO = color * (1.15 + 0.5 * line);
	ALPHA = clamp(body * fill * (1.0 + pulse * 0.5 * sin(TIME * 3.0)) + line * 0.95 + halo, 0.0, 1.0);
}
