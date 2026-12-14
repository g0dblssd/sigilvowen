// A crescent blade trail that sweeps across a flat quad.
shader_type spatial;
render_mode unshaded, blend_add, depth_draw_never, cull_disabled, fog_disabled, shadows_disabled;

instance uniform vec4 tint : source_color = vec4(1.0, 0.85, 0.6, 1.0);
instance uniform float sweep = 0.0;

void fragment() {
	vec2 p = UV * 2.0 - 1.0;
	float r = length(p);
	float a = (atan(p.y, p.x) + 3.14159) / 6.28318; // 0..1
	float head = sweep * 0.95;
	float behind = head - a;
	float trail = step(0.0, behind) * (1.0 - smoothstep(0.0, 0.34, behind));
	float blade = smoothstep(0.68, 0.93, r) * (1.0 - smoothstep(0.92, 0.99, r));
	ALBEDO = tint.rgb * 1.25;
	ALPHA = 0.7 * trail * trail * blade * (1.0 - smoothstep(0.8, 1.0, sweep));
}
