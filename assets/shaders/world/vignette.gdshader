// Screen-edge darkening with a cool cast; drawn under the HUD.
shader_type canvas_item;

uniform float strength = 0.55;
uniform vec4 edge_color : source_color = vec4(0.01, 0.012, 0.03, 1.0);

void fragment() {
	vec2 p = UV - 0.5;
	p.x *= 1.15;
	float v = smoothstep(0.32, 0.78, length(p));
	COLOR = vec4(edge_color.rgb, v * strength);
}
