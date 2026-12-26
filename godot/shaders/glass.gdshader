shader_type spatial;
// Tinted coach glass. clear = 0 seen from the road, 1 when you are inside looking out.
render_mode unshaded, cull_disabled, blend_mix, depth_draw_never, shadows_disabled;
#include "around.gdshaderinc"
uniform float clear = 0.0;
uniform float tint = 0.62;
varying vec3 w;
void vertex() { w = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; }
void fragment() {
	vec3 n = normalize((INV_VIEW_MATRIX * vec4(NORMAL, 0.0)).xyz);
	vec3 v = normalize(CAMERA_POSITION_WORLD - w);
	float f = 0.10 + 0.90 * pow(1.0 - abs(dot(n, v)), 5.0);
	float outside = FRONT_FACING ? 1.0 - clear : 0.0;
	vec3 r = surroundings(w, reflect(-v, n), 0.0) * f * (1.0 + outside * 1.5) * mix(0.35, 1.0, outside);
	float t = (1.0 - f * outside) * (1.0 - tint * outside - 0.10 * (1.0 - outside));
	ALPHA = clamp(1.0 - t, 0.02, 1.0);
	ALBEDO = (r + vec3(0.004, 0.006, 0.007)) / ALPHA;
}
