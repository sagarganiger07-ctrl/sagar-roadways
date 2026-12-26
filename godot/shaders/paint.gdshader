shader_type spatial;
// Lacquered coach paint: colour coat, clear coat with real reflections, baked contact shading, road dust low down.
render_mode cull_back;
#include "around.gdshaderinc"
uniform sampler2D albedo_tex : source_color, filter_linear_mipmap_anisotropic, hint_default_white;
uniform sampler2D wear : repeat_enable, filter_linear_mipmap;
uniform vec4 tint : source_color = vec4(1.0);
uniform float dust = 1.0;
varying vec3 w;
varying vec3 o;
varying float ao;
void vertex() { w = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; o = VERTEX; ao = COLOR.r; }
void fragment() {
	vec3 n = normalize((INV_VIEW_MATRIX * vec4(NORMAL, 0.0)).xyz);
	vec3 v = normalize(CAMERA_POSITION_WORLD - w);
	// large sheet-metal panels are never perfectly flat
	n = normalize(n + 0.010 * vec3(sin(o.x * 2.3 + sin(o.y * 3.1)), sin(o.y * 4.7 + o.x * 1.3), 0.0) * dust);
	float f = 0.075 + 0.925 * pow(1.0 - clamp(dot(n, v), 0.0, 1.0), 5.0);
	float dirt = dust * smoothstep(1.35, 0.30, o.y) * (0.25 + 0.75 * texture(wear, vec2(o.x * 0.11, o.y * 0.35 + o.z * 0.1)).b);
	float shade = mix(1.0, ao, 0.85);
	vec3 c = tint.rgb * texture(albedo_tex, UV).rgb;
	ALBEDO = mix(c, vec3(0.15, 0.115, 0.085), dirt * 0.42) * shade;
	ROUGHNESS = mix(0.32, 0.8, dirt);
	SPECULAR = 0.35;
	EMISSION = surroundings(w, reflect(-v, n), 1.0 + dirt * 4.0) * f * 2.1 * (1.0 - dirt * 0.6) * shade;
}
