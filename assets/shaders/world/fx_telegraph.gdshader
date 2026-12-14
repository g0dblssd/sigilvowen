// Readable danger area: crisp outline, faint hatching and a fill that reaches the edge on impact.
shader_type spatial;
render_mode unshaded, blend_mix, depth_draw_never, cull_disabled, fog_disabled, shadows_disabled;

instance uniform vec4 tint : source_color = vec4(1.0, 0.1, 0.03, 1.0);
instance uniform float progress = 0.0;
instance uniform vec2 size = vec2(2.0, 2.0); // metres
instance uniform float is_line = 0.0;

void fragment() {
	vec2 m = (UV - 0.5) * size;
	float border; // metres inside the edge
	float fill;
	if (is_line > 0.5) {
		border = min(size.x * 0.5 - abs(m.x), size.y * 0.5 - abs(m.y));
		float along = 1.0 - UV.y; // grows from the attacker towards the victim
		fill = 1.0 - smoothstep(progress - 0.02, progress, along);
	} else {
		float r = length(m);
		float radius = size.x * 0.5;
		border = radius - r;
		fill = 1.0 - smoothstep(progress * radius - 0.05, progress * radius, r);
	}
	if (border < 0.0) {
		discard;
	}
	float outline = 1.0 - smoothstep(0.07, 0.11, border);
	float inner = (1.0 - smoothstep(0.0, 0.5, border)) * 0.35;
	float hatch = step(0.5, fract((m.x + m.y) * 2.2 - TIME * 1.5)) * 0.06;
	float urgency = smoothstep(0.7, 1.0, progress) * (0.5 + 0.5 * sin(TIME * 30.0));
	ALBEDO = tint.rgb * (1.3 + outline * 1.8 + urgency);
	ALPHA = clamp(outline * 0.95 + inner + fill * 0.34 + hatch + 0.07, 0.0, 0.96) * tint.a;
}
