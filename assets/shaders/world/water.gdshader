// Shallow black bog water: rippling normals, fresnel sheen, soft shore from vertex alpha.
shader_type spatial;
render_mode blend_mix, depth_draw_opaque, cull_back, specular_schlick_ggx;

global uniform vec3 player_pos;
uniform sampler2D noise_tex : filter_linear_mipmap, repeat_enable;
uniform vec3 deep : source_color = vec3(0.015, 0.05, 0.045);
uniform vec3 shallow : source_color = vec3(0.07, 0.15, 0.1);
uniform vec3 sheen : source_color = vec3(0.16, 0.34, 0.36);

varying vec3 wpos;

void vertex() {
	wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

float height(vec2 p) {
	float h = texture(noise_tex, p * 0.11 + vec2(TIME * 0.011, TIME * 0.007)).r;
	h += texture(noise_tex, p * 0.23 - vec2(TIME * 0.015, -TIME * 0.012)).g * 0.5;
	float d = distance(p, player_pos.xz);
	h += sin(d * 9.0 - TIME * 7.0) * 0.12 * (1.0 - smoothstep(0.3, 2.4, d));
	return h;
}

void fragment() {
	vec2 p = wpos.xz;
	float h = height(p);
	vec3 n = normalize(vec3(h - height(p + vec2(0.12, 0.0)), 0.16, h - height(p + vec2(0.0, 0.12))));
	NORMAL = normalize((VIEW_MATRIX * vec4(n, 0.0)).xyz);
	float fres = pow(1.0 - clamp(dot(NORMAL, VIEW), 0.0, 1.0), 3.0);
	float edge = COLOR.a;
	float scum = smoothstep(0.55, 0.8, texture(noise_tex, p * 0.07).g) * (1.0 - smoothstep(0.3, 1.0, edge));
	ALBEDO = mix(mix(shallow, deep, edge), vec3(0.1, 0.17, 0.04), scum);
	ROUGHNESS = mix(0.06, 0.8, scum);
	METALLIC = 0.15;
	SPECULAR = 0.7;
	EMISSION = sheen * (fres * 1.1 + smoothstep(0.8, 1.0, h) * 0.3 + smoothstep(0.47, 0.5, fract(h * 3.0)) * (1.0 - smoothstep(0.5, 0.53, fract(h * 3.0))) * 0.25) * (1.0 - scum);
	ALPHA = smoothstep(0.02, 0.4, edge + (texture(noise_tex, p * 0.3).b - 0.5) * 0.35) * mix(0.72, 0.94, edge);
}
