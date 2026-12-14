// Glowing ribbon for bolts and beams: hot core, coloured halo. UV.x runs across the ribbon.
shader_type spatial;
render_mode unshaded, blend_add, depth_draw_never, cull_disabled, fog_disabled, shadows_disabled;

instance uniform vec4 tint : source_color = vec4(1.0);
instance uniform float fade = 1.0;

void fragment() {
	float x = abs(UV.x * 2.0 - 1.0);
	float core = 1.0 - smoothstep(0.08, 0.3, x);
	float halo = pow(max(1.0 - x, 0.0), 2.0);
	ALBEDO = mix(tint.rgb * 1.5, vec3(2.2, 2.1, 2.0), core);
	ALPHA = clamp(core + halo * 0.45, 0.0, 1.0) * fade;
}
