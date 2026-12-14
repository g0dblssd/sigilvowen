// Dithers away tall scenery that would hide the hero from the fixed camera.
global uniform vec3 player_pos;

float bayer4(vec2 fc) {
	ivec2 p = ivec2(mod(fc, 4.0));
	float m[16] = { 0.0, 8.0, 2.0, 10.0, 12.0, 4.0, 14.0, 6.0, 3.0, 11.0, 1.0, 9.0, 15.0, 7.0, 13.0, 5.0 };
	return (m[p.x + p.y * 4] + 0.5) / 16.0;
}

bool occludes_player(vec3 view_vertex, vec2 screen_uv, vec2 fc, mat4 view, mat4 proj, vec3 cam, vec3 world, vec2 viewport) {
	if (world.y < 1.3 || distance(cam, player_pos + vec3(0.0, 17.6, 14.0)) > 5.0) {
		return false;
	}
	vec3 pv = (view * vec4(player_pos + vec3(0.0, 1.0, 0.0), 1.0)).xyz;
	if (view_vertex.z < pv.z + 1.6) {
		return false;
	}
	vec4 clip = proj * vec4(pv, 1.0);
	vec2 puv = clip.xy / clip.w * 0.5 + 0.5;
	vec2 d = (screen_uv - puv) * vec2(viewport.x / viewport.y, 1.0);
	float fade = 1.0 - smoothstep(0.11, 0.2, length(d));
	return fade * 0.82 > bayer4(fc);
}
