// Ragged expanding shockwave ring or ground flash on a flat quad.
shader_type spatial;
render_mode unshaded, blend_add, depth_draw_never, cull_disabled, fog_disabled, shadows_disabled;

uniform sampler2D noise_tex : filter_linear_mipmap, repeat_enable;
instance uniform vec4 tint : source_color = vec4(1.0);
instance uniform float fade = 1.0;
instance uniform float energy = 2.0;

void fragment() {
	vec2 p = UV * 2.0 - 1.0;
	float r = length(p);
	float a = atan(p.y, p.x) / 6.28318;
	float n = texture(noise_tex, vec2(a * 3.0, r * 0.6 - TIME * 0.8)).r;
	float edge = smoothstep(0.72, 0.92, r + (n - 0.5) * 0.25) * (1.0 - smoothstep(0.92, 1.0, r));
	float rays = pow(texture(noise_tex, vec2(a * 6.0, 0.3)).g, 3.0) * (1.0 - r) * step(r, 1.0);
	ALBEDO = tint.rgb * energy * 0.55;
	ALPHA = clamp(edge * smoothstep(0.3, 0.75, n) + rays * 0.6, 0.0, 1.0) * fade * 0.75;
}
