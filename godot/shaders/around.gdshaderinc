// Reflections: a 360 picture taken at the bus stop, projected on the ground and on a ring of scenery 20 m away,
// so palms, sea and road slide correctly across paint and glass as you move.
uniform sampler2D around : source_color, repeat_enable, filter_linear_mipmap;
vec3 surroundings(vec3 p, vec3 d, float lod) {
	vec3 c = p - vec3(0.0, 1.6, -2.4);
	float a = dot(d.xz, d.xz) + 1e-5;
	float b = dot(c.xz, d.xz);
	float t = (-b + sqrt(max(b * b - a * (dot(c.xz, c.xz) - 400.0), 0.0))) / a;
	if (d.y < -0.001) t = min(t, -p.y / d.y);
	vec3 h = normalize(c + d * min(t, 200.0));
	vec2 uv = vec2(atan(h.z, h.x) / TAU + 0.5, acos(clamp(h.y, -1.0, 1.0)) / PI);
	vec3 r = textureLod(around, uv, lod).rgb;
	return r * (1.0 + 2.2 * smoothstep(0.55, 1.0, max(r.r, r.g)));
}
