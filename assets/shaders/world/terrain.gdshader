// Splat-blended ground: dead grass base with dirt, mud, ash, rock, cobbled paths and paving.
shader_type spatial;
render_mode blend_mix, cull_back, diffuse_burley, specular_schlick_ggx;

uniform sampler2D splat_a : filter_linear, repeat_disable; // path, dirt, mud, ash
uniform sampler2D splat_b : filter_linear, repeat_disable; // paving, rock, wet, unused
uniform sampler2D tint_map : filter_linear, repeat_disable;
uniform float map_half = 90.0;

uniform sampler2D grass_a : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D grass_n : filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D dirt_a : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D dirt_n : filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D mud_a : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D mud_n : filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D ash_a : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D ash_n : filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D rock_a : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D rock_n : filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D path_a : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D path_n : filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D flag_a : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D flag_n : filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D ash_cracks : filter_linear_mipmap, repeat_enable;
uniform sampler2D noise_tex : filter_linear_mipmap, repeat_enable;

varying vec3 wpos;
varying vec3 wnormal;

void vertex() {
	wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	wnormal = normalize(MODEL_NORMAL_MATRIX * NORMAL);
}

float luma(vec3 c) { return dot(c, vec3(0.3, 0.59, 0.11)); }

// Height-aware blend so stones poke through dirt instead of cross-fading.
void layer(inout vec3 col, inout vec3 nrm, inout float rough, vec3 lc, vec3 ln, float lr, float w, float bias) {
	float k = smoothstep(0.32, 0.68, w + (luma(lc) - bias) * 1.6 * step(0.001, w) * step(w, 0.999));
	col = mix(col, lc, k);
	nrm = mix(nrm, ln, k);
	rough = mix(rough, lr, k);
}

void fragment() {
	vec2 p = wpos.xz;
	vec3 n1 = texture(noise_tex, p * 0.043).rgb;
	vec3 n2 = texture(noise_tex, p * 0.011 + vec2(0.37, 0.11)).rgb;
	vec2 warp = (texture(noise_tex, p * 0.09).rg - 0.5) * 2.6;
	vec2 suv = (p + warp) / (map_half * 2.0) + 0.5;
	vec4 a = texture(splat_a, suv);
	vec4 b = texture(splat_b, suv);
	vec3 tint = texture(tint_map, (p + warp) / (map_half * 2.0) + 0.5).rgb * 2.0;

	// two scales of the base layer hide the repeat
	vec3 col = mix(texture(grass_a, p * 0.21).rgb, texture(grass_a, p * 0.057).rgb, 0.35 + n1.r * 0.3);
	vec3 nrm = texture(grass_n, p * 0.21).rgb;
	float rough = 0.96;

	layer(col, nrm, rough, texture(dirt_a, p * 0.17).rgb, texture(dirt_n, p * 0.17).rgb, 0.95, max(a.g, smoothstep(0.58, 0.78, n2.g) * 0.75), 0.2);
	layer(col, nrm, rough, texture(mud_a, p * 0.14).rgb, texture(mud_n, p * 0.14).rgb, 0.55, a.b, 0.08);
	vec3 ash_c = texture(ash_a, p * 0.13).rgb;
	layer(col, nrm, rough, ash_c, texture(ash_n, p * 0.13).rgb, 0.94, a.a, 0.11);
	float steep = 1.0 - smoothstep(0.7, 0.93, wnormal.y);
	// Cliff faces are projected from the side, otherwise the texture smears down the drop.
	vec2 flat_uv = wpos.xz * 0.12;
	vec2 wall_uv = vec2(wpos.x + wpos.z * step(abs(wnormal.z), abs(wnormal.x)), wpos.y) * 0.16;
	vec3 rock_c = mix(texture(rock_a, flat_uv).rgb, texture(rock_a, wall_uv).rgb, steep);
	vec3 rock_nm = mix(texture(rock_n, flat_uv).rgb, texture(rock_n, wall_uv).rgb, steep);
	layer(col, nrm, rough, rock_c * 0.8, rock_nm, 0.9, max(b.g, steep), 0.25);
	vec3 path_c = texture(path_a, p * 0.24).rgb * vec3(0.72, 0.7, 0.68);
	layer(col, nrm, rough, path_c, texture(path_n, p * 0.24).rgb, 0.82, a.r, 0.24);
	vec3 flag_c = texture(flag_a, p * 0.145).rgb;
	layer(col, nrm, rough, flag_c, texture(flag_n, p * 0.145).rgb, 0.78, b.r, 0.2);

	col *= tint * (0.82 + n2.r * 0.36);
	col *= mix(1.0, 0.25, smoothstep(1.0, 11.0, -wpos.y)); // the chasm swallows the light
	float wet = max(b.b, smoothstep(0.66, 0.74, n1.g) * 0.55 * max(a.r, b.r));
	col *= 1.0 - wet * 0.35;
	rough = mix(rough, 0.18, wet);

	// smouldering fissures in the ashlands
	float crack = smoothstep(0.35, 0.95, texture(ash_cracks, p * 0.13).r) * smoothstep(0.6, 0.95, a.a) * smoothstep(0.42, 0.62, n1.b + n2.g * 0.3 - 0.12);
	float pulse = 0.7 + 0.3 * sin(TIME * 1.7 + n2.b * 20.0);
	EMISSION = vec3(1.0, 0.22, 0.025) * crack * pulse * 2.6;
	col = mix(col, vec3(0.05, 0.015, 0.01), crack);

	ALBEDO = col;
	ROUGHNESS = rough;
	SPECULAR = 0.3 + wet * 0.25;
	vec2 t = nrm.rg * 2.0 - 1.0;
	t *= 1.0 - wet * 0.7;
	vec3 wn = normalize(wnormal + vec3(t.x, 0.0, -t.y) * 0.9);
	NORMAL = normalize((VIEW_MATRIX * vec4(wn, 0.0)).xyz);
}
