// Echoing Vault floor: great slabs, engraved rings and seeping light tinted per floor.
shader_type spatial;
render_mode cull_back;

uniform sampler2D flag_a : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D flag_n : filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D rock_a : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D ash_cracks : filter_linear_mipmap, repeat_enable;
uniform sampler2D noise_tex : filter_linear_mipmap, repeat_enable;
uniform vec3 accent : source_color = vec3(0.45, 0.2, 1.0);
varying vec3 wpos;
varying vec3 wnormal;

void vertex() {
	wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	wnormal = normalize(MODEL_NORMAL_MATRIX * NORMAL);
}

float ring(float r, float at, float width) {
	return 1.0 - smoothstep(width * 0.5, width, abs(r - at));
}

void fragment() {
	vec2 p = wpos.xz;
	float side = 1.0 - step(0.7, wnormal.y);
	vec2 uv = mix(p, vec2(p.x + p.y, wpos.y), side) * 0.11;
	vec3 col = texture(flag_a, uv).rgb * mix(vec3(1.0), texture(rock_a, p * 0.045).rgb * 6.0, 0.6) * 1.35;
	vec3 nm = texture(flag_n, uv).rgb;
	float stain = texture(noise_tex, p * 0.027).r;
	col *= mix(0.4, 1.15, smoothstep(0.3, 0.7, stain));
	float r = length(p);
	float ang = atan(p.y, p.x);
	float engraved = ring(r, 7.0, 0.14) + ring(r, 8.3, 0.08) + ring(r, 22.0, 0.16) + ring(r, 40.0, 0.2) + ring(r, 56.0, 0.3);
	float ticks = step(0.55, fract(ang * 18.0 / 6.28318)) * step(0.35, fract(ang * 83.0 / 6.28318)) * ring(r, 7.65, 0.5);
	float spokes = (1.0 - smoothstep(0.05, 0.11, abs(sin(ang * 4.0)) * r / 4.0)) * step(8.3, r) * step(r, 56.0);
	float crack = smoothstep(0.3, 0.95, texture(ash_cracks, p * 0.085).r) * smoothstep(0.52, 0.68, texture(noise_tex, p * 0.019 + 0.4).g);
	float pulse = 0.65 + 0.35 * sin(TIME * 1.4 - r * 0.22);
	float lit = clamp(engraved + ticks + spokes * 0.5, 0.0, 1.0) * (0.35 + 0.65 * smoothstep(0.3, 0.6, stain));
	col = mix(col, col * 0.25, max(lit, crack));
	ALBEDO = col;
	ROUGHNESS = mix(0.82, 0.3, smoothstep(0.55, 0.75, stain));
	EMISSION = accent * (lit * 0.9 * pulse + crack * 2.0 * pulse) * (1.0 - side);
	vec2 t = nm.rg * 2.0 - 1.0;
	NORMAL = normalize((VIEW_MATRIX * vec4(normalize(wnormal + vec3(t.x, 0.0, -t.y) * (1.0 - side)), 0.0)).xyz);
}
