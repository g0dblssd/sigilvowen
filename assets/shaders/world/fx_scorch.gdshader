// Lingering ground mark (soot, frost, ooze) left by an impact.
shader_type spatial;
render_mode blend_mix, depth_draw_never, cull_disabled, shadows_disabled;

uniform sampler2D noise_tex : filter_linear_mipmap, repeat_enable;
instance uniform vec4 tint : source_color = vec4(0.0, 0.0, 0.0, 0.8);
instance uniform float fade = 1.0;
instance uniform float glow = 0.0;
varying vec3 wpos;

void vertex() {
	wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	vec2 p = UV * 2.0 - 1.0;
	float n = texture(noise_tex, wpos.xz * 0.3).r;
	float m = 1.0 - smoothstep(0.35, 0.95, length(p) + (n - 0.5) * 0.9);
	float veins = smoothstep(0.86, 1.0, 1.0 - abs(texture(noise_tex, wpos.xz * 0.22).b * 2.0 - 1.0));
	ALBEDO = tint.rgb;
	EMISSION = (tint.rgb + vec3(0.25, 0.08, 0.0) * step(0.001, glow)) * glow * (veins * 3.0 + 0.15) * fade;
	ROUGHNESS = 0.8;
	ALPHA = m * tint.a * fade;
}
