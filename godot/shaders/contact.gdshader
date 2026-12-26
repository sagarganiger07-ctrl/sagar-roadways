shader_type spatial;
render_mode unshaded, depth_draw_never, shadows_disabled;
void fragment() {
	vec2 q = max(abs(UV - 0.5) * 2.0 - vec2(0.72, 0.42), 0.0) / vec2(0.28, 0.58);
	ALBEDO = vec3(0.02, 0.012, 0.015);
	ALPHA = 0.82 * pow(clamp(1.0 - length(q), 0.0, 1.0), 1.6);
}
