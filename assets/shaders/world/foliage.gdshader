// Two-sided grass, reeds, leaves and cloth with wind sway; colour comes from the mesh.
shader_type spatial;
render_mode blend_mix, cull_disabled, diffuse_lambert_wrap, specular_disabled;

#include "res://assets/shaders/world/occlusion.gdshaderinc"

uniform float sway = 0.12;
uniform float brightness = 1.0;
uniform float push_radius = 1.3;
uniform float glow_base = 0.0;

varying vec3 wpos;
varying float instance_shade;

uniform sampler2D weave_tex : source_color, filter_linear_mipmap, repeat_enable;
uniform sampler2D noise_tex : filter_linear_mipmap, repeat_enable;
uniform float weave_amount = 0.0;

void vertex() {
	vec3 w = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	float h = max(VERTEX.y, 0.0);
	float phase = TIME * 1.6 + w.x * 0.35 + w.z * 0.27;
	vec3 offset = vec3(sin(phase) + sin(phase * 2.3) * 0.35, 0.0, cos(phase * 0.8) * 0.6) * sway * h;
	vec2 away = w.xz - player_pos.xz;
	float d = length(away);
	if (d < push_radius && push_radius > 0.0) {
		offset.xz += normalize(away + vec2(0.001)) * (push_radius - d) * min(h, 0.8) * 0.7;
	}
	VERTEX += (inverse(mat3(MODEL_MATRIX)) * offset);
	wpos = w + offset;
	instance_shade = 0.75 + fract(sin(dot(MODEL_MATRIX[3].xz, vec2(12.9898, 78.233))) * 43758.5453) * 0.5;
}

void fragment() {
	if (occludes_player(VERTEX, SCREEN_UV, FRAGCOORD.xy, VIEW_MATRIX, PROJECTION_MATRIX, CAMERA_POSITION_WORLD, wpos, VIEWPORT_SIZE)) {
		discard;
	}
	vec2 cuv = vec2(wpos.x + wpos.z, wpos.y + wpos.z * 0.4);
	vec3 weave = mix(vec3(1.0), texture(weave_tex, cuv * 0.9).rgb * 1.5 * (0.45 + texture(noise_tex, cuv * 0.45).r), weave_amount);
	vec3 base = mix(vec3(dot(COLOR.rgb, vec3(0.3, 0.59, 0.11))), COLOR.rgb, 0.55);
	ALBEDO = base * weave * brightness * instance_shade * mix(0.5, 1.0, smoothstep(0.0, 0.35, wpos.y));
	ROUGHNESS = 1.0;
	EMISSION = COLOR.rgb * glow_base;
	// Keep blades lit from above on both faces.
	NORMAL = normalize(mix(NORMAL * (FRONT_FACING ? 1.0 : -1.0), (VIEW_MATRIX * vec4(0.0, 1.0, 0.0, 0.0)).xyz, 0.55));
}
