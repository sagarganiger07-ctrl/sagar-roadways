shader_type spatial;
uniform sampler2D waves : hint_normal, repeat_enable, filter_linear_mipmap_anisotropic;
uniform float scroll = 0.0;
varying vec3 w;
void vertex() { w = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; }
void fragment() {
	vec2 p = vec2(w.x + scroll, w.z);
	vec3 a = texture(waves, p / 16.0 + vec2(0.012, 0.030) * TIME).rgb;
	vec3 b = texture(waves, p / 48.0 + vec2(-0.008, 0.013) * TIME).rgb;
	NORMAL_MAP = (a + b) * 0.5;
	float far = smoothstep(30.0, 500.0, length(w.xz));
	NORMAL_MAP_DEPTH = mix(0.9, 0.25, far);
	float shore = -w.z - 22.0 + sin(p.x * 0.131 + TIME * 0.5) * 0.9 + sin(p.x * 0.065 - TIME * 0.35) * 1.4;
	float foam = smoothstep(1.6, 0.0, abs(shore - 1.0 - 0.8 * sin(TIME * 0.6))) * smoothstep(0.42, 0.62, a.r * 0.6 + b.g * 0.45);
	foam += smoothstep(0.9, 0.0, abs(shore - 7.5 - sin(TIME * 0.4))) * 0.5 * smoothstep(0.45, 0.6, a.g);
	ALBEDO = mix(vec3(0.030, 0.095, 0.115), vec3(0.95, 0.86, 0.78), clamp(foam, 0.0, 0.9));
	ROUGHNESS = mix(0.16, 0.9, clamp(foam, 0.0, 1.0)) + far * 0.12;
	SPECULAR = 0.6;
}
