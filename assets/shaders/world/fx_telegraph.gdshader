// Readable danger area: crisp outline, faint hatching and a fill that reaches the edge on impact.
shader_type spatial;
render_mode unshaded, blend_mix, depth_draw_never, cull_disabled, fog_disabled, shadows_disabled;

uniform sampler2D noise_tex : filter_linear_mipmap, repeat_enable;
varying vec3 wpos;

void vertex() {
	wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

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
	float n = texture(noise_tex, wpos.xz * 0.27).r;
	float veins = smoothstep(0.86, 0.99, 1.0 - abs(texture(noise_tex, wpos.xz * 0.19 + 0.3).g * 2.0 - 1.0));
	float outline = 1.0 - smoothstep(0.045, 0.1, border + (n - 0.5) * 0.1);
	float inner = (1.0 - smoothstep(0.0, 0.7, border)) * 0.32;
	float urgency = smoothstep(0.7, 1.0, progress) * (0.5 + 0.5 * sin(TIME * 30.0));
	float heat = outline * 1.1 + veins * (0.35 + fill * 0.9) + urgency * 0.6;
	ALBEDO = tint.rgb * (0.3 + heat + fill * 0.2);
	ALPHA = clamp(outline * 0.85 + inner + fill * (0.28 + n * 0.3) + veins * 0.3 + 0.1, 0.0, 0.9) * tint.a;
}
