shader_type spatial;
render_mode unshaded, depth_test_disabled, depth_draw_never, cull_disabled, fog_disabled;
#include "panel.gdshaderinc"

// Ink lines and the CMYK print. Drawn before every other transparent object, so effects sit on top.
global uniform vec4 plates;
uniform sampler2D screen : hint_screen_texture, filter_nearest, repeat_disable;
uniform sampler2D depth_tex : hint_depth_texture, filter_nearest, repeat_disable;
uniform sampler2D normal_tex : hint_normal_roughness_texture, filter_nearest, repeat_disable;
// Half the width of an outline, in pixels of a 900 line screen.
uniform float thickness = 1.15;
// The city is a backdrop: less colour, lifted shadows and lighter lines than the characters, who are printed at full strength.
uniform float city_colour = 0.55;
uniform float city_lift = 0.22;
uniform float city_line = 0.5;

// Cool and mid-light, so paper beyond the panel still reads as brighter.
const vec3 BACKDROP = vec3(0.42, 0.44, 0.50);
const vec2 SIDES[4] = {vec2(1.0, 0.0), vec2(0.0, 1.0), vec2(0.7071, 0.7071), vec2(0.7071, -0.7071)};

void vertex() {
	POSITION = vec4(VERTEX.xy, 1.0, 1.0);
}

// One ink laid as a screen of dots, the way a tired press prints it.
float screened(float ink, vec2 at, float angle) {
	float c = cos(angle);
	float s = sin(angle);
	vec2 q = fract(mat2(vec2(c, s), vec2(-s, c)) * at / 5.0) - 0.5;
	return ink * mix(0.66, 0.9, 1.0 - smoothstep(0.34, 0.46, length(q)));
}

void fragment() {
	vec4 nc = texture(normal_tex, SCREEN_UV);
	float depth = texture(depth_tex, SCREEN_UV).r;
	vec4 view = INV_PROJECTION_MATRIX * vec4(SCREEN_UV * 2.0 - 1.0, depth, 1.0);
	view /= view.w;
	vec3 world = (INV_VIEW_MATRIX * view).xyz;

	// A pen is never perfectly even: the line swells and thins slowly along the street.
	float pressure = 1.0 + 0.16 * sin(world.x * 1.9 + world.y * 2.3) * sin(world.z * 1.7 - world.y * 1.3);
	vec2 px = VIEWPORT_SIZE.y / 900.0 / VIEWPORT_SIZE;
	vec2 far = px * thickness * pressure;
	vec2 near = px * max(thickness * 0.55, 0.75 * 900.0 / VIEWPORT_SIZE.y);
	// Stored depth is linear across a flat surface, so its bend is exactly the step to whatever lies behind.
	// An antialiased pixel halfway over an edge bends neither way, so its neighbour gets a say too.
	float beside = texture(depth_tex, SCREEN_UV + vec2(1.0, 1.0) / VIEWPORT_SIZE).r;
	float to_metres = view.z * view.z / PROJECTION_MATRIX[3][2];
	float cut_out = step(nc.a, 0.4);
	float outline = 0.0;
	float crease = 0.0;
	for (int i = 0; i < 4; i++) {
		float a = texture(depth_tex, SCREEN_UV + SIDES[i] * far).r;
		float b = texture(depth_tex, SCREEN_UV - SIDES[i] * far).r;
		outline = max(outline, max(abs(a + b - 2.0 * depth), abs(a + b - 2.0 * beside)) * to_metres);
		cut_out = max(cut_out, step(min(texture(normal_tex, SCREEN_UV + SIDES[i] * (far + px)).a, texture(normal_tex, SCREEN_UV - SIDES[i] * (far + px)).a), 0.4));
		vec4 na = texture(normal_tex, SCREEN_UV + SIDES[i] * near);
		vec4 nb = texture(normal_tex, SCREEN_UV - SIDES[i] * near);
		cut_out = max(cut_out, step(min(na.a, nb.a), 0.4));
		crease = max(crease, 1.0 - dot(normalize(na.xyz * 2.0 - 1.0), normalize(nb.xyz * 2.0 - 1.0)));
	}
	float edge = max(smoothstep(0.13, 0.24, outline), 0.85 * smoothstep(0.2, 0.42, crease));
	edge *= 1.0 - cut_out;
	float outside = step(0.0, panel_sd(world.xz));

	// Characters are always printed properly; it is the city that has lost its ink.
	bool printed = nc.a < 0.4;
	vec4 full = printed ? vec4(1.0) : clamp(plates, 0.0, 1.0);
	vec3 col = clamp(texture(screen, SCREEN_UV).rgb, 0.0, 1.0);
	vec3 cmy = 1.0 - col;
	float k = min(cmy.x, min(cmy.y, cmy.z));
	vec3 tone = cmy - k;
	vec2 at = FRAGCOORD.xy * 900.0 / VIEWPORT_SIZE.y;
	vec3 worn = vec3(screened(tone.x, at, 0.26), screened(tone.y, at, 1.31), screened(tone.z, at, 0.0));
	tone = mix(worn, tone, full.xyz);
	k *= mix(0.94, 1.0, full.w);
	col = clamp(1.0 - tone - k, 0.0, 1.0);
	float hero = step(0.12, nc.a) * step(nc.a, 0.4);
	float grey = step(plates.x + plates.y + plates.z + plates.w, -0.5) * (1.0 - hero);
	col = mix(col, vec3(dot(col, vec3(0.35, 0.5, 0.15))) * vec3(1.02, 1.0, 0.94), grey);
	float city = (1.0 - outside) * (printed ? 0.0 : 1.0);
	vec3 pale = mix(vec3(dot(col, vec3(0.35, 0.5, 0.15))), col, city_colour);
	col = mix(col, mix(pale, BACKDROP, city_lift), city);
	col = mix(col, mix(INK, PENCIL, outside), edge * mix(city_line, 0.75, outside));
	ALBEDO = col;
	ALPHA = 1.0;
}
