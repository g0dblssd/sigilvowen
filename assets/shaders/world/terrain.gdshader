// Splat-blended PBR ground: leaf litter and dead grass with dirt, wet mud, ash, rock, cobbles and flagstone.
// Layers are height-blended and sampled stochastically so no texture visibly repeats.
shader_type spatial;
render_mode blend_mix, cull_back, diffuse_burley, specular_schlick_ggx;

uniform sampler2D splat_a : filter_linear, repeat_disable; // path, dirt, mud, ash
uniform sampler2D splat_b : filter_linear, repeat_disable; // paving, rock, wet, unused
uniform sampler2D tint_map : filter_linear, repeat_disable;
uniform float map_half = 90.0;

#define LAYER(n) \
uniform sampler2D n##_a : source_color, filter_linear_mipmap_anisotropic, repeat_enable; \
uniform sampler2D n##_n : filter_linear_mipmap_anisotropic, repeat_enable; \
uniform sampler2D n##_h : filter_linear_mipmap_anisotropic, repeat_enable;
LAYER(litter)
LAYER(grass)
LAYER(dirt)
LAYER(mud)
LAYER(rock)
LAYER(path)
LAYER(flag)
uniform sampler2D ash_cracks : filter_linear_mipmap, repeat_enable;
uniform sampler2D noise_tex : filter_linear_mipmap, repeat_enable;

varying vec3 wpos;
varying vec3 wnormal;

void vertex() {
	wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	wnormal = normalize(MODEL_NORMAL_MATRIX * NORMAL);
}

float luma(vec3 c) { return dot(c, vec3(0.3, 0.59, 0.11)); }

struct Surf { vec3 col; vec3 nrm; vec3 hrm; };

// Two randomly offset copies of the texture, switched by low frequency noise (after I. Quilez).
Surf fetch(sampler2D a, sampler2D n, sampler2D h, vec2 uv, float index) {
	vec2 dx = dFdx(uv), dy = dFdy(uv);
	float k = index * 8.0;
	float i = floor(k);
	vec2 o1 = sin(vec2(3.0, 7.0) * i);
	vec2 o2 = sin(vec2(3.0, 7.0) * (i + 1.0));
	vec3 c1 = textureGrad(a, uv + o1, dx, dy).rgb;
	vec3 c2 = textureGrad(a, uv + o2, dx, dy).rgb;
	float m = smoothstep(0.25, 0.75, fract(k) - 0.3 * dot(c1 - c2, vec3(1.0)));
	Surf s;
	s.col = mix(c1, c2, m);
	s.nrm = mix(textureGrad(n, uv + o1, dx, dy).rgb, textureGrad(n, uv + o2, dx, dy).rgb, m);
	s.hrm = mix(textureGrad(h, uv + o1, dx, dy).rgb, textureGrad(h, uv + o2, dx, dy).rgb, m);
	return s;
}

// Height-aware blend: stones poke through mud instead of cross-fading.
void blend(inout Surf base, Surf top, float w) {
	float k = smoothstep(-0.12, 0.12, w * 2.0 - 1.0 + (top.hrm.r - base.hrm.r) * 0.6 * (1.0 - abs(w * 2.0 - 1.0)));
	base.col = mix(base.col, top.col, k);
	base.nrm = mix(base.nrm, top.nrm, k);
	base.hrm = mix(base.hrm, top.hrm, k);
}

void fragment() {
	vec2 p = wpos.xz;
	vec3 n1 = texture(noise_tex, p * 0.043).rgb;
	vec3 n2 = texture(noise_tex, p * 0.011 + vec2(0.37, 0.11)).rgb;
	float index = texture(noise_tex, p * 0.021 + vec2(0.63, 0.27)).b;
	vec2 warp = (texture(noise_tex, p * 0.09).rg - 0.5) * 3.0 + (texture(noise_tex, p * 0.31).gr - 0.5) * 0.9;
	vec2 suv = (p + warp) / (map_half * 2.0) + 0.5;
	vec4 a = texture(splat_a, suv);
	vec4 b = texture(splat_b, suv);
	vec3 tint = texture(tint_map, suv).rgb * 2.0;
	float steep = 1.0 - smoothstep(0.7, 0.93, wnormal.y);
	float ash = a.a;
	float paving = b.r;
	float rocky = max(b.g, steep);

	Surf s = fetch(litter_a, litter_n, litter_h, p * 0.23, index);
	s.col *= 0.9;
	float patches = smoothstep(0.46, 0.68, n2.g * 0.6 + n1.r * 0.4) * (1.0 - step(0.999, paving));
	if (patches > 0.001) {
		Surf g = fetch(grass_a, grass_n, grass_h, p * 0.2, index);
		g.col = mix(vec3(luma(g.col)), g.col, 0.45) * vec3(0.48, 0.45, 0.37);
		blend(s, g, patches);
	}
	float earth = max(a.g, smoothstep(0.62, 0.8, n2.b) * 0.7);
	if (earth > 0.001) {
		Surf d = fetch(dirt_a, dirt_n, dirt_h, p * 0.2, index);
		d.col *= vec3(0.48, 0.43, 0.39);
		blend(s, d, earth);
	}
	float mudw = max(a.b, smoothstep(0.66, 0.78, n1.g) * 0.75);
	if (mudw > 0.001) {
		Surf m = fetch(mud_a, mud_n, mud_h, p * 0.19, index);
		m.col = mix(vec3(luma(m.col)), m.col, 0.6) * 0.72;
		m.hrm.g = 0.55;
		blend(s, m, mudw);
	}
	if (ash > 0.001) {
		Surf d = fetch(litter_a, litter_n, litter_h, p * 0.17 + 0.31, index);
		d.col = vec3(luma(d.col)) * vec3(0.78, 0.73, 0.7);
		d.hrm.g = 0.97;
		blend(s, d, ash);
	}
	if (rocky > 0.001) {
		// Cliff faces are projected from the side, otherwise the texture smears down the drop.
		vec2 wall_uv = vec2(wpos.x + wpos.z * step(abs(wnormal.z), abs(wnormal.x)), wpos.y) * 0.16;
		Surf r = fetch(rock_a, rock_n, rock_h, mix(wpos.xz * 0.13, wall_uv, step(0.5, steep)), index);
		r.col *= 0.8;
		blend(s, r, rocky);
	}
	if (a.r > 0.001) {
		Surf c = fetch(path_a, path_n, path_h, p * 0.27, index);
		c.col = mix(vec3(luma(c.col)), c.col, 0.4) * 0.62;
		blend(s, c, a.r);
	}
	if (paving > 0.001) {
		Surf f = fetch(flag_a, flag_n, flag_h, p * 0.105, index);
		// the pale mortar of the source is pushed down into dark, packed filth
		f.col = mix(vec3(luma(f.col)), f.col, 0.3) * mix(0.36, 0.5, smoothstep(0.25, 0.6, f.hrm.r));
		f.col = mix(vec3(0.075, 0.068, 0.06), f.col, 0.72);
		f.nrm = mix(vec3(0.5, 0.5, 1.0), f.nrm, 0.5);
		f.hrm.g = mix(0.6, f.hrm.g, 0.6);
		// sunken, mud-choked and broken patches so the paving never reads as a grid
		float ruin = smoothstep(0.44, 0.7, texture(noise_tex, p * 0.075 + 0.2).r * 0.7 + n1.b * 0.3);
		blend(s, f, paving * (1.0 - ruin * 0.62));
	}

	vec3 col = s.col * tint * (0.8 + n2.r * 0.35) * (0.85 + n1.b * 0.3);
	col *= mix(0.6, 1.0, s.hrm.b);
	col *= mix(1.0, 0.25, smoothstep(1.0, 11.0, -wpos.y)); // the chasm swallows the light
	// compress local contrast so the ground stays behind the characters
	col = mix(vec3(0.062, 0.056, 0.05), col, 0.68);
	float rough = s.hrm.g;

	// standing water collects in the low places of mud, ruts and joints
	float soak = max(b.b, smoothstep(0.55, 0.72, texture(noise_tex, p * 0.058 + 0.7).g) * (1.0 - steep));
	float puddle = smoothstep(0.0, 0.2, soak * 0.85 - s.hrm.r) * (1.0 - ash);
	col *= 1.0 - soak * 0.3;
	col = mix(col, col * 0.45, puddle);
	rough = mix(mix(rough, rough * 0.65, soak), 0.06, puddle);

	// smouldering fissures in the ashlands
	float crack = texture(ash_cracks, p * 0.11).r * smoothstep(0.6, 0.95, ash) * smoothstep(0.42, 0.62, n1.b + n2.g * 0.3 - 0.12);
	float pulse = 0.7 + 0.3 * sin(TIME * 1.7 + n2.b * 20.0);
	EMISSION = vec3(1.0, 0.2, 0.02) * crack * pulse * 1.8;
	col = mix(col, vec3(0.04, 0.012, 0.008), crack);

	ALBEDO = col;
	ROUGHNESS = rough;
	SPECULAR = 0.3 + puddle * 0.3;
	vec2 t = (s.nrm.rg * 2.0 - 1.0) * (1.0 - puddle * 0.92);
	vec3 wn = normalize(wnormal + vec3(t.x, 0.0, -t.y) * 0.7);
	NORMAL = normalize((VIEW_MATRIX * vec4(wn, 0.0)).xyz);
}
