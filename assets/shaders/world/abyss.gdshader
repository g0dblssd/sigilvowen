// Slow glowing murk far below ledges (chasm and vault void).
shader_type spatial;
render_mode unshaded, cull_back, fog_disabled;

uniform sampler2D noise_tex : filter_linear_mipmap, repeat_enable;
uniform vec3 dark : source_color = vec3(0.004, 0.005, 0.012);
uniform vec3 glow : source_color = vec3(0.05, 0.1, 0.18);
uniform float energy = 1.0;
varying vec3 wpos;

void vertex() {
	wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	vec2 p = wpos.xz;
	vec2 warp = texture(noise_tex, p * 0.012 + TIME * 0.004).rg * 14.0;
	float a = texture(noise_tex, (p + warp) * 0.021 - TIME * 0.006).r;
	float veins = pow(1.0 - abs(a * 2.0 - 1.0), 5.0);
	float swell = texture(noise_tex, p * 0.008 + TIME * 0.003).g;
	ALBEDO = dark + glow * (veins * 0.9 + swell * swell * 0.5) * energy;
}
