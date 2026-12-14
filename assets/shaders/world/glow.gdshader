// Emissive crystals, coals, lamp glass and runes.
shader_type spatial;
render_mode blend_mix, cull_back;

uniform float energy = 1.9;
uniform float flicker = 0.18;
varying float phase;

void vertex() {
	vec3 w = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	phase = w.x * 3.1 + w.z * 2.7 + w.y * 1.9;
}

void fragment() {
	float f = 1.0 + (sin(TIME * 7.0 + phase) * 0.6 + sin(TIME * 13.0 + phase * 1.7) * 0.4) * flicker;
	ALBEDO = COLOR.rgb * 0.35;
	ROUGHNESS = 0.4;
	EMISSION = COLOR.rgb * energy * f;
}
