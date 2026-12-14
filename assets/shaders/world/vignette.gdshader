// Screen-edge darkening with a cool cast; drawn under the HUD.
shader_type canvas_item;

uniform float strength = 0.78;
uniform vec4 edge_color : source_color = vec4(0.008, 0.006, 0.005, 1.0);

void fragment() {
	vec2 p = UV - 0.5;
	p.x *= 1.15;
	float v = smoothstep(0.26, 0.76, length(p));
	COLOR = vec4(edge_color.rgb, v * strength);
}
