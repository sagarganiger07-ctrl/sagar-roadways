shader_type spatial;
uniform sampler2D asphalt : source_color, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D asphalt_n : hint_normal, repeat_enable, filter_linear_mipmap;
uniform sampler2D wear : repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D grass : source_color, repeat_enable, filter_linear_mipmap;
uniform sampler2D sand : source_color, repeat_enable, filter_linear_mipmap;
uniform float scroll = 0.0;
varying vec3 w;
void vertex() { w = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; }
float aa(float d) { float f = fwidth(d) + 0.0005; return clamp(0.5 - d / f, 0.0, 1.0); }
void fragment() {
	vec2 p = vec2(w.x + scroll, w.z);
	vec3 k = texture(wear, p / 24.0).rgb;                 // stains, cracks, dust
	vec3 sandy = texture(sand, p / 6.0).rgb;
	float lanes = smoothstep(0.62, 0.0, abs(abs(abs(p.y) - 2.7) - 0.95));
	float oil = smoothstep(0.9, 0.0, abs(abs(p.y) - 2.7)) * 0.25;
	vec3 road = texture(asphalt, p / 3.0).rgb * (0.62 + 0.95 * k.r) * vec3(1.02, 1.0, 1.0);
	road *= (1.0 - 0.20 * lanes - oil * k.r) * (1.0 - 0.80 * k.g);
	float worn = smoothstep(0.20, 0.62, k.r * 0.75 + k.b * 0.45 - lanes * 0.05);
	float line = aa(abs(abs(p.y) - 5.15) - 0.075);
	float dash = aa(abs(p.y) - 0.075) * aa(abs(mod(p.x, 12.0) - 6.0) - 2.0);
	float paint = max(line, dash) * worn * (1.0 - k.g);
	road = mix(road, vec3(0.52, 0.51, 0.47), paint * 0.9);
	float edge = (k.b - 0.5) * 2.4;
	float drift = smoothstep(5.0, 7.4, abs(p.y) + edge * 0.8) * 0.75;   // sand blown onto the shoulders
	vec3 dirt = sandy * vec3(0.36, 0.28, 0.22);
	road = mix(road, dirt, drift * (0.35 + 0.65 * k.b));
	float land = smoothstep(9.2, 10.6, p.y + edge);
	float tuft = smoothstep(0.35, 0.75, k.b + 0.35 * smoothstep(11.0, 19.0, p.y));
	vec3 green = mix(dirt, texture(grass, p / 4.0).rgb * vec3(0.30, 0.42, 0.22) * (0.55 + 0.8 * k.r), tuft);
	vec3 beach = sandy * vec3(0.80, 0.72, 0.66) * mix(1.0, 0.38, smoothstep(-1.30, -1.70, w.y));
	float sea = smoothstep(-6.7, -7.0, p.y);
	ALBEDO = mix(mix(road, green, land), beach, sea);
	float hard = (1.0 - land) * (1.0 - sea) * (1.0 - drift);
	float wet = sea * smoothstep(-1.45, -1.72, w.y);
	ROUGHNESS = mix(mix(0.95, 0.62 + 0.18 * k.r - 0.10 * lanes - 0.2 * k.g, hard), 0.25, wet);
	SPECULAR = mix(mix(0.15, 0.42, hard), 0.5, wet);
	NORMAL_MAP = mix(vec3(0.5, 0.5, 1.0), texture(asphalt_n, p / 3.0).rgb, hard * (1.0 - paint * 0.6));
	NORMAL_MAP_DEPTH = 0.9;
}
