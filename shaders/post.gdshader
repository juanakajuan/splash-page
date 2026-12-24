shader_type spatial;
render_mode unshaded, depth_test_disabled, depth_draw_never, cull_disabled, fog_disabled;
#include "panel.gdshaderinc"

// Ink lines and the CMYK print. Drawn before every other transparent object, so effects sit on top.
global uniform vec4 plates;
uniform sampler2D screen : hint_screen_texture, filter_linear, repeat_disable;
uniform sampler2D depth_tex : hint_depth_texture, filter_nearest, repeat_disable;
uniform sampler2D normal_tex : hint_normal_roughness_texture, filter_nearest, repeat_disable;
uniform float thickness = 1.25;

void vertex() {
	POSITION = vec4(VERTEX.xy, 1.0, 1.0);
}

vec3 view_at(vec2 uv, mat4 inv_proj) {
	vec4 v = inv_proj * vec4(uv * 2.0 - 1.0, texture(depth_tex, uv).r, 1.0);
	return v.xyz / v.w;
}

vec3 to_cmy(vec3 c) { return 1.0 - clamp(c, 0.0, 1.0); }

void fragment() {
	vec2 px = thickness * (VIEWPORT_SIZE.y / 900.0) / VIEWPORT_SIZE;
	vec2 o[4] = {vec2(px.x, 0.0), vec2(-px.x, 0.0), vec2(0.0, px.y), vec2(0.0, -px.y)};
	vec4 nc = texture(normal_tex, SCREEN_UV);
	vec3 n = nc.xyz * 2.0 - 1.0;
	vec3 v = view_at(SCREEN_UV, INV_PROJECTION_MATRIX);
	float edge = 0.0;
	float cut_out = step(nc.a, 0.4);
	float plane = 0.0;
	for (int i = 0; i < 4; i++) {
		vec4 nn = texture(normal_tex, SCREEN_UV + o[i]);
		cut_out = max(cut_out, step(nn.a, 0.4));
		vec3 vv = view_at(SCREEN_UV + o[i], INV_PROJECTION_MATRIX);
		plane = max(plane, abs(dot(n, vv - v)));
		edge = max(edge, step(0.35, 1.0 - dot(n, nn.xyz * 2.0 - 1.0)));
	}
	edge = max(edge, smoothstep(0.18, 0.3, plane));
	edge *= 1.0 - cut_out;
	vec3 world = (INV_VIEW_MATRIX * vec4(v, 1.0)).xyz;
	float outside = step(0.0, panel_sd(world.xz));

	vec2 slip = px * 1.3;
	// Characters are always printed properly; it is the city that has lost its ink.
	vec4 full = nc.a < 0.4 ? vec4(1.0) : clamp(plates, 0.0, 1.0);
	vec3 cmy;
	cmy.x = to_cmy(texture(screen, SCREEN_UV + slip * (1.0 - full.x) * vec2(1.0, 0.4)).rgb).x;
	cmy.y = to_cmy(texture(screen, SCREEN_UV - slip * (1.0 - full.y) * vec2(0.8, -0.7)).rgb).y;
	cmy.z = to_cmy(texture(screen, SCREEN_UV).rgb).z;
	float k = min(cmy.x, min(cmy.y, cmy.z));
	vec3 tone = cmy - k;
	tone *= mix(vec3(0.62), vec3(1.12), full.xyz);
	k *= mix(0.86, 1.04, full.w);
	vec3 col = clamp(1.0 - tone - k, 0.0, 1.0);
	float hero = step(0.12, nc.a) * step(nc.a, 0.4);
	float grey = step(plates.x + plates.y + plates.z + plates.w, -0.5) * (1.0 - hero);
	col = mix(col, vec3(dot(col, vec3(0.35, 0.5, 0.15))) * vec3(1.02, 1.0, 0.94), grey);
	col = mix(col, mix(INK, PENCIL, outside), edge * mix(1.0, 0.75, outside));
	ALBEDO = col;
	ALPHA = 1.0;
}
