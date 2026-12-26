shader_type spatial;
// Every plain-coloured part. COLOR = paint and glow, UV.x = contact shading, UV2 = roughness and metal.
render_mode cull_disabled;
#include "around.gdshaderinc"
uniform sampler2D wear : repeat_enable, filter_linear_mipmap;
uniform float grime = 0.35;
varying flat vec4 paint;
varying flat vec2 surf;
varying float ao;
varying vec3 w;
varying vec3 o;
void vertex() { paint = COLOR; surf = UV2; ao = UV.x; o = VERTEX; w = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; }
void fragment() {
	vec3 c = mix(pow((paint.rgb + vec3(0.055)) / 1.055, vec3(2.4)), paint.rgb / 12.92, lessThan(paint.rgb, vec3(0.04045)));
	vec3 n = normalize((INV_VIEW_MATRIX * vec4(NORMAL, 0.0)).xyz);
	vec3 v = normalize(CAMERA_POSITION_WORLD - w);
	float gloss = 1.0 - surf.x;
	float g = texture(wear, vec2(o.x * 0.21 + o.z * 0.07, o.y * 0.37 + o.z * 0.23)).r;
	float shade = mix(1.0, ao, 0.9);
	float f = 0.04 + 0.96 * pow(1.0 - abs(dot(n, v)), 5.0);
	vec3 spec = mix(vec3(f), c, surf.y) * gloss * gloss * 1.4;
	ALBEDO = c * mix(1.0, 0.45 + 0.9 * g, grime * (0.4 + surf.x)) * shade * (1.0 - surf.y * 0.6);
	ROUGHNESS = max(surf.x, 0.25);
	SPECULAR = 0.35;
	EMISSION = c * paint.a * 4.0 + surroundings(w, reflect(-v, n), surf.x * 7.0) * spec * shade;
}
