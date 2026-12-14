// World-space triplanar surface for rocks, masonry, wood and metal; vertex colour tints.
shader_type spatial;
render_mode blend_mix, cull_back, diffuse_burley, specular_schlick_ggx;

#include "res://assets/shaders/world/occlusion.gdshaderinc"

uniform sampler2D albedo_tex : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D normal_tex : filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D hrm_tex : filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D noise_tex : filter_linear_mipmap, repeat_enable;
uniform vec3 tint : source_color = vec3(1.0);
uniform float uv_scale = 0.4;
uniform float roughness_value = 0.9;
uniform float metallic_value = 0.0;
uniform float normal_strength = 1.0;
uniform float moss_amount = 0.0;
uniform float saturation = 0.6;
uniform vec3 moss_color : source_color = vec3(0.09, 0.1, 0.055);
uniform float ground_shade = 1.0;
uniform float grain_stretch = 1.0;

varying vec3 wpos;
varying vec3 wnormal;

void vertex() {
	wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	wnormal = normalize(MODEL_NORMAL_MATRIX * NORMAL);
}

void fragment() {
	if (occludes_player(VERTEX, SCREEN_UV, FRAGCOORD.xy, VIEW_MATRIX, PROJECTION_MATRIX, CAMERA_POSITION_WORLD, wpos, VIEWPORT_SIZE)) {
		discard;
	}
	vec3 n = normalize(wnormal);
	vec3 w = pow(abs(n), vec3(4.0));
	w /= (w.x + w.y + w.z);
	vec3 sp = wpos * uv_scale * vec3(1.0, 1.0 / grain_stretch, 1.0);
	vec2 ux = sp.zy, uy = sp.xz, uz = sp.xy;
	vec3 col = texture(albedo_tex, ux).rgb * w.x + texture(albedo_tex, uy).rgb * w.y + texture(albedo_tex, uz).rgb * w.z;
	vec2 tx = texture(normal_tex, ux).rg * 2.0 - 1.0;
	vec2 ty = texture(normal_tex, uy).rg * 2.0 - 1.0;
	vec2 tz = texture(normal_tex, uz).rg * 2.0 - 1.0;
	vec3 perturbed = n + (vec3(0.0, tx.y, tx.x) * w.x + vec3(ty.x, 0.0, -ty.y) * w.y + vec3(tz.x, tz.y, 0.0) * w.z) * normal_strength;

	vec3 hrm = texture(hrm_tex, ux).rgb * w.x + texture(hrm_tex, uy).rgb * w.y + texture(hrm_tex, uz).rgb * w.z;
	col = mix(vec3(dot(col, vec3(0.3, 0.59, 0.11))), col, saturation);
	col *= tint * COLOR.rgb * mix(0.55, 1.0, hrm.b);
	// rain streaks and blotches break up large faces
	float grime = texture(noise_tex, vec2((wpos.x + wpos.z) * 0.33, wpos.y * 0.07)).g;
	col *= mix(0.68, 1.12, grime) * (0.85 + texture(noise_tex, wpos.xz * 0.047).b * 0.3);
	float nz = texture(noise_tex, wpos.xz * 0.21 + wpos.y * 0.13).r;
	float moss = smoothstep(0.55, 0.9, n.y * 0.75 + nz * 0.65) * moss_amount;
	col = mix(col, moss_color * (0.7 + nz * 0.6), moss);
	float grounded = mix(1.0, mix(0.45, 1.0, smoothstep(0.0, 1.1, wpos.y)), ground_shade);
	ALBEDO = col * grounded;
	AO = hrm.b;
	ROUGHNESS = mix(clamp(hrm.g * roughness_value * 1.15, 0.0, 1.0), 1.0, moss);
	METALLIC = metallic_value * (1.0 - moss);
	NORMAL = normalize((VIEW_MATRIX * vec4(normalize(perturbed), 0.0)).xyz);
}
