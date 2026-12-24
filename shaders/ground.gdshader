shader_type spatial;
render_mode ambient_light_disabled, specular_disabled;
#include "panel.gdshaderinc"

varying vec3 world;

float hash(vec2 p) { return fract(sin(dot(p, vec2(41.3, 289.1))) * 43758.5); }

float stripe(float x, float w) { return step(abs(x), w); }

vec3 street(vec2 p) {
	vec3 road = vec3(0.105, 0.122, 0.205);
	vec3 walk = vec3(0.42, 0.40, 0.50);
	vec3 grass = vec3(0.115, 0.37, 0.10);
	vec3 white = vec3(0.86, 0.84, 0.78);
	vec2 near = abs(abs(p) - 30.0);
	bool on_x = near.x < 4.5;
	bool on_z = near.y < 4.5;
	if (on_x || on_z) {
		if (on_x && on_z) { return road; }
		vec2 q = on_x ? vec2(near.x, p.y) : vec2(near.y, p.x);
		float along = abs(abs(q.y) - 30.0);
		if (along > 5.0 && along < 7.6 && fract(q.x * 0.6 + 0.25) < 0.5) { return white; }
		if (along > 9.0 && q.x < 0.14 && fract(q.y * 0.25) < 0.55) { return vec3(1.0, 0.60, 0.03); }
		return road * (hash(floor(p * 0.5)) > 0.965 ? 0.8 : 1.0);
	}
	vec2 id = step(vec2(30.0), abs(p)) * sign(p);
	vec2 c = p - id * 47.0;
	vec2 edge = id * id;
	float rim = min(mix(25.5 - abs(p.x), abs(p.x) - 34.5, edge.x), mix(25.5 - abs(p.y), abs(p.y) - 34.5, edge.y));
	if (rim < 0.35) { return walk * 1.35; }
	if (rim < 3.0) {
		vec2 g = fract(p / 3.0);
		return walk * (min(g.x, g.y) < 0.03 ? 0.72 : 1.0);
	}
	if (id == vec2(0.0)) {
		float r = length(p);
		if (r < 14.0) {
			float a = atan(p.y, p.x) / 6.28318 * 16.0;
			float ring = floor(r / 3.5);
			if (r > 13.4 || abs(fract(r / 3.5) - 0.02) < 0.02) { return walk * 0.75; }
			return mod(floor(a + ring * 0.5) + ring, 2.0) < 1.0 ? vec3(0.78, 0.55, 0.36) : vec3(0.86, 0.70, 0.48);
		}
		if (min(abs(p.x), abs(p.y)) < 2.2) { return vec3(0.70, 0.52, 0.32); }
		return grass * (dots(p, 2.6, 0.2) > 0.5 ? 0.82 : 1.0);
	}
	float k = mod(id.x * 2.0 + id.y * 3.0 + 8.0, 5.0);
	if (k < 1.0) {
		vec3 lot = vec3(0.16, 0.17, 0.26);
		float row = abs(fract(c.y / 12.0) - 0.5) * 12.0;
		return (row > 1.6 && fract(c.x / 3.2) < 0.045) || stripe(row - 1.6, 0.07) > 0.5 ? white : lot;
	}
	if (k < 2.0) {
		vec2 b = abs(c);
		vec3 court = b.x < 7.5 && b.y < 9.5 ? vec3(0.75, 0.22, 0.07) : vec3(0.05, 0.30, 0.40);
		float l = min(abs(length(c) - 2.4), min(b.y, abs(b.y - 9.5) + step(7.5, b.x)));
		l = min(l, abs(b.x - 7.5) + step(9.5, b.y));
		l = min(l, abs(length(c - vec2(0.0, sign(c.y) * 9.5)) - 4.2) + step(9.5, b.y));
		return l < 0.09 ? white : court;
	}
	if (k < 3.0) {
		vec2 t = floor(p / 2.5);
		return mod(t.x + t.y, 2.0) < 1.0 ? vec3(0.62, 0.40, 0.40) : vec3(0.76, 0.62, 0.54);
	}
	if (k < 4.0) {
		if (abs(c.x + sin(c.y * 0.35) * 3.0) < 1.6) { return vec3(0.70, 0.52, 0.32); }
		return grass * (dots(p, 2.6, 0.2) > 0.5 ? 0.82 : 1.0);
	}
	vec2 g = fract(p / 5.0);
	return vec3(0.34, 0.35, 0.47) * (min(g.x, g.y) < 0.018 ? 0.65 : 1.0);
}

void vertex() {
	world = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

float march(vec2 p, vec4 r, float a) {
	float d = box_sd(p, r, a);
	float dash = step(0.4, fract((p.x + p.y) * 0.45 - TIME * 1.6));
	return step(abs(d), 0.28) * dash + step(d, 0.0) * dots(p + TIME * 0.6, 1.3, 0.17) * 0.8;
}

void fragment() {
	vec2 p = world.xz;
	float sd = panel_sd(p);
	float w = fwidth(sd);
	vec3 col = street(p);
	float e = 0.07;
	float sketch = step(0.004, distance(col, street(p + vec2(e, 0.0))) + distance(col, street(p + vec2(0.0, e))));
	vec2 grid = abs(fract(p / 4.0) - 0.5);
	float faint = step(0.488, max(grid.x, grid.y));
	vec3 paper = mix(PAPER, mix(PAPER, PENCIL, 0.16), faint);
	paper = mix(paper, mix(PAPER, PENCIL, 0.55), sketch);
	// The panel casts a small printed shadow of its frame.
	paper = mix(paper, PAPER * 0.72, step(panel_sd(p - vec2(0.5, 0.7)), 0.45) * 0.8);
	float out_mask = smoothstep(-w, w, sd);
	float line = 1.0 - smoothstep(0.34 - w, 0.34 + w, abs(sd));
	float marker = 0.0;
	if (panel_next_on > 0.5) {
		float m = max(march(p, panel_next_a, panel_next_rot.x), march(p, panel_next_b, panel_next_rot.y));
		marker = clamp(m, 0.0, 1.0);
		col = mix(col, vec3(1.0, 0.63, 0.03), marker);
	}
	vec3 flat_part = mix(paper, INK, line);
	float is_flat = max(out_mask, line);
	ALBEDO = col * (1.0 - is_flat);
	EMISSION = flat_part * is_flat;
	// Low roughness tells post.gdshader to print this at full strength.
	ROUGHNESS = max(marker, line) > 0.5 ? 0.0 : 1.0;
}

void light() {
	float lit = step(0.5, ATTENUATION);
	float shade = lit > 0.5 ? 1.0 : mix(0.36, 0.72, 1.0 - dots(world.xz, 0.34, 0.36));
	DIFFUSE_LIGHT += vec3(shade) * mix(vec3(0.72, 0.74, 1.1), vec3(1.0), lit);
}
