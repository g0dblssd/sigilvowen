// Drifting ground mist on flat quads; soft where it meets geometry.
shader_type spatial;
render_mode unshaded, blend_mix, depth_draw_never, cull_disabled, fog_disabled, shadows_disabled;

uniform sampler2D noise_tex : filter_linear_mipmap, repeat_enable;
uniform sampler2D depth_tex : hint_depth_texture, filter_nearest;
uniform vec3 color : source_color = vec3(0.4, 0.45, 0.55);
uniform float density = 0.3;
uniform float speed = 0.012;
varying vec3 wpos;

void vertex() {
	wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	vec2 c = UV * 2.0 - 1.0;
	float edge = 1.0 - smoothstep(0.35, 1.0, length(c));
	float a = texture(noise_tex, wpos.xz * 0.031 + vec2(TIME * speed, TIME * speed * 0.4)).r;
	float b = texture(noise_tex, wpos.xz * 0.067 - vec2(TIME * speed * 0.7, TIME * speed)).g;
	float puff = smoothstep(0.34, 0.82, a * 0.65 + b * 0.35);
	float depth = texture(depth_tex, SCREEN_UV).r;
	vec4 v = INV_PROJECTION_MATRIX * vec4(SCREEN_UV * 2.0 - 1.0, depth, 1.0);
	float scene_z = v.z / v.w;
	float soft = clamp((VERTEX.z - scene_z) * 1.4, 0.0, 1.0);
	ALBEDO = color;
	ALPHA = edge * puff * density * soft;
}
