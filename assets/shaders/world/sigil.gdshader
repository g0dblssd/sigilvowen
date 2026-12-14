// Ritual ground mark: a broken ring scorched into the earth with a few live embers in the groove.
shader_type spatial;
render_mode unshaded, blend_mix, depth_draw_never, cull_disabled, fog_disabled, shadows_disabled;

uniform sampler2D noise_tex : filter_linear_mipmap, repeat_enable;
uniform vec4 color : source_color = vec4(0.8, 0.3, 0.1, 1.0);
uniform float energy = 1.6;
uniform float fill = 0.12;
uniform float runes = 24.0;
uniform float spin = 0.15;
instance uniform float fade = 1.0;

float hash(float n) { return fract(sin(n * 91.345) * 47453.5453); }
varying float radius; // metres

void vertex() {
	// all four corners of the quad are equally far from the centre
	radius = max(length(mat3(MODEL_MATRIX) * VERTEX) / 1.41421, 0.3);
}

void fragment() {
	vec2 p = UV * 2.0 - 1.0;
	float r = length(p);
	float a = atan(p.y, p.x) / 6.28318 + 0.5;
	vec2 wobble = p * radius * 0.23;
	float n = texture(noise_tex, wobble).r;
	float fine = texture(noise_tex, wobble * 3.7 + 0.4).g;
	float w = 0.09 / radius; // groove half width stays about 9 cm whatever the circle size
	float rr = r + (n - 0.5) * 0.22 / radius;
	float groove = 1.0 - smoothstep(w * 0.4, w * 1.6, abs(rr - 0.93));
	groove *= smoothstep(0.24, 0.46, texture(noise_tex, p * 0.9 + 0.13).b + fine * 0.3);
	// short scratched strokes instead of glyphs
	float cell = floor(a * runes);
	float q = fract(a * runes) - 0.5 + (r - 0.83) * radius * (hash(cell) - 0.5) * 1.6;
	float stroke = (1.0 - smoothstep(0.03, 0.08, abs(q))) * step(0.79, rr) * step(rr, 0.87) * step(0.45, hash(cell + 7.0)) * step(radius, 6.0);
	float scar = max(groove, stroke * 0.8);
	float soot = fill * 2.2 * smoothstep(0.35, 0.95, n) * (1.0 - smoothstep(0.75, 1.0, r));
	float time = TIME * (0.8 + abs(spin) * 0.3);
	float ember = smoothstep(0.62, 0.86, texture(noise_tex, wobble * 2.3 + vec2(time * 0.03, -time * 0.021)).b);
	float glow = scar * (0.6 + ember * 1.3 * energy);
	float speck = smoothstep(0.8, 0.92, fine) * ember * soot;
	vec3 base = color.rgb * 0.22;
	ALBEDO = mix(vec3(0.015, 0.01, 0.008), base + color.rgb * (glow + speck * energy), clamp(glow + speck * 2.0, 0.0, 1.0));
	float halo = (1.0 - smoothstep(0.0, w * 6.0, abs(rr - 0.93))) * 0.35;
	ALPHA = clamp(scar * 0.85 + halo + soot + speck, 0.0, 0.92) * mix(0.55, 1.0, color.a) * fade * step(r, 1.0);
}
