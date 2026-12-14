// Flat rune circle used for the sanctuary dais, encounter markers and spell circles.
shader_type spatial;
render_mode unshaded, blend_add, depth_draw_never, cull_disabled, fog_disabled, shadows_disabled;

uniform vec4 color : source_color = vec4(0.3, 0.7, 1.0, 1.0);
uniform float energy = 1.6;
uniform float fill = 0.12;
uniform float runes = 24.0;
uniform float spin = 0.15;
instance uniform float fade = 1.0;

float band(float r, float at, float w) {
	float aa = fwidth(r) * 1.2;
	return 1.0 - smoothstep(w, w + aa, abs(r - at));
}

float hash(float n) { return fract(sin(n * 91.345) * 47453.5453); }

void fragment() {
	vec2 p = UV * 2.0 - 1.0;
	float r = length(p);
	float a = atan(p.y, p.x) / 6.28318 + TIME * spin * 0.1;
	float m = band(r, 0.965, 0.012) + band(r, 0.9, 0.005) * 0.7 + band(r, 0.7, 0.006) * 0.6;
	float cell = floor(a * runes);
	vec2 q = vec2(fract(a * runes), (r - 0.74) / 0.12);
	if (q.y > 0.0 && q.y < 1.0 && q.x > 0.2 && q.x < 0.8) {
		vec2 g = floor(vec2((q.x - 0.2) / 0.6 * 3.0, q.y * 4.0));
		m += step(0.52, hash(cell * 13.0 + g.x + g.y * 3.0)) * 0.75;
	}
	// inner star
	float a2 = atan(p.y, p.x) - TIME * spin * 0.6;
	float star = abs(r * cos(mod(a2, 1.0472) - 0.5236) - 0.6);
	m += (1.0 - smoothstep(0.004, 0.012, star)) * step(r, 0.7) * 0.45;
	m += fill * smoothstep(0.25, 1.0, r) * step(r, 0.97);
	ALBEDO = color.rgb * energy;
	ALPHA = clamp(m, 0.0, 1.0) * color.a * fade;
}
