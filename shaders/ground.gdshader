shader_type spatial;
render_mode ambient_light_disabled, specular_disabled;
#include "panel.gdshaderinc"

varying vec3 world;

const vec3 ROAD = vec3(0.105, 0.122, 0.205);
const vec3 WALK = vec3(0.42, 0.40, 0.50);
const vec3 GRASS = vec3(0.118, 0.375, 0.105);
const vec3 SAND = vec3(0.70, 0.52, 0.32);
const vec3 PAINT = vec3(0.86, 0.84, 0.78);
const vec3 AMBER = vec3(1.0, 0.60, 0.03);

float hash(vec2 p) { return fract(sin(dot(p, vec2(41.3, 289.1))) * 43758.5); }
vec2 hash2(vec2 p) { return vec2(hash(p), hash(p + 17.7)); }

float noise(vec2 p) {
	vec2 i = floor(p);
	vec2 f = p - i;
	f *= f * (3.0 - 2.0 * f);
	return mix(mix(hash(i), hash(i + vec2(1.0, 0.0)), f.x), mix(hash(i + vec2(0.0, 1.0)), hash(i + 1.0), f.x), f.y);
}

// How much of a pixel of width w lies inside a shape at signed distance d.
float fill(float d, float w) { return clamp(0.5 - d / w, 0.0, 1.0); }
float band(float x, float half_width, float w) { return fill(abs(x) - half_width, w); }

float segment(vec2 p, vec2 a, vec2 b) {
	vec2 d = b - a;
	return length(p - a - d * clamp(dot(p - a, d) / dot(d, d), 0.0, 1.0));
}

// Distance to the nearest joint of a grid of slabs.
float joints(vec2 p, float pitch) {
	vec2 g = abs(fract(p / pitch) - 0.5);
	return (0.5 - max(g.x, g.y)) * pitch;
}

// A short pen crack that wanders through some cells of a grid.
float crack(vec2 p, float cell, float odds, float w) {
	vec2 id = floor(p / cell);
	if (hash(id + 3.1) > odds) { return 0.0; }
	vec2 q = (p / cell - id - 0.5) * cell;
	float turn = hash(id) * 6.28;
	q = mat2(vec2(cos(turn), sin(turn)), vec2(-sin(turn), cos(turn))) * q;
	vec2 a = vec2(-0.40, 0.03) * cell;
	vec2 b = vec2(-0.12, -0.07) * cell;
	vec2 c = vec2(0.10, 0.06) * cell;
	vec2 e = vec2(0.36, -0.03) * cell;
	float d = min(min(segment(q, a, b), segment(q, b, c)), min(segment(q, c, e), segment(q, b, vec2(-0.02, -0.26) * cell)));
	return fill(d - 0.032 * (1.0 - abs(q.x) / cell * 1.8), w);
}

vec3 asphalt(vec2 p, vec3 base, float w) {
	base *= 1.0 - 0.16 * step(0.955, hash(floor(p * 0.5)));
	// Loose grit, as pairs of pen dots.
	vec2 id = floor(p / 1.3);
	vec2 q = p - (id + 0.2 + 0.6 * hash2(id)) * 1.3;
	float grit = step(0.45, hash(id + 9.0)) * max(fill(length(q) - 0.045, w), fill(length(q - vec2(0.17, 0.08)) - 0.03, w));
	base = mix(base, base * (hash(id + 5.0) > 0.5 ? 1.6 : 0.6), grit);
	return mix(base, base * 0.42, crack(p, 7.0, 0.22, w));
}

vec3 manhole(vec3 col, vec2 q, float w) {
	float r = length(q);
	float lid = fill(r - 0.62, w);
	vec2 g = abs(fract(q / 0.26) - 0.5);
	vec3 iron = ROAD * mix(1.5, 0.75, fill(0.17 - min(g.x, g.y), w / 0.26) * fill(r - 0.44, w));
	col = mix(col, iron, lid);
	return mix(col, INK, max(band(r - 0.62, 0.045, w), 0.7 * band(r - 0.48, 0.02, w)));
}

vec3 slabs(vec2 p, vec3 base, float pitch, float w) {
	vec2 id = floor(p / pitch);
	base *= 0.94 + 0.12 * hash(id);
	base = mix(base, base * 0.55, crack(p + 1.7, pitch * 2.0, 0.13, w));
	return mix(base, base * 0.6, fill(joints(p, pitch) - 0.035, w));
}

vec3 lawn(vec2 p, float w) {
	vec3 col = GRASS * mix(0.92, 1.06, fill(abs(fract((p.x + p.y) / 11.0) - 0.5) - 0.25, w / 11.0));
	for (int i = 0; i < 2; i++) {
		vec2 at = p + float(i) * vec2(1.13, 0.71);
		vec2 id = floor(at / vec2(2.3, 1.5));
		vec2 q = at - (id + 0.25 + 0.5 * hash2(id + float(i) * 7.0)) * vec2(2.3, 1.5);
		float kind = hash(id + 31.0 + float(i));
		// Tufts: three blades flicked up from one root.
		if (kind < 0.52) {
			float size = 0.75 + 0.5 * hash(id + 2.0);
			q /= size;
			float d = min(segment(q, vec2(0.0), vec2(0.02, -0.34)), min(segment(q, vec2(-0.06, 0.0), vec2(-0.20, -0.22)), segment(q, vec2(0.06, 0.0), vec2(0.22, -0.20))));
			d -= 0.045 * clamp(1.0 + q.y * 2.6, 0.2, 1.0);
			col = mix(col, kind < 0.34 ? GRASS * 0.50 : GRASS * 1.55, fill(d, w / size));
		} else if (kind > 0.93) {
			float petals = length(q) - 0.085 - 0.03 * cos(atan(q.y, q.x) * 5.0);
			col = mix(col, GRASS * 0.45, fill(petals - 0.035, w));
			col = mix(col, kind > 0.965 ? vec3(1.0, 0.92, 0.80) : vec3(1.0, 0.63, 0.05), fill(petals, w));
			col = mix(col, vec3(0.9, 0.25, 0.05), fill(length(q) - 0.035, w));
		}
	}
	return col;
}

vec3 gravel(vec2 p, float w) {
	vec2 id = floor(p / 0.9);
	vec2 q = p - (id + 0.2 + 0.6 * hash2(id)) * 0.9;
	float pebble = step(0.5, hash(id + 4.0)) * fill(length(q * vec2(1.0, 1.5)) - 0.05 - 0.05 * hash(id + 8.0), w);
	return SAND * mix(1.0, hash(id + 6.0) > 0.5 ? 0.72 : 1.22, pebble);
}

// Ground beside a path or bed: grass, the inked edge, then the path itself. d is negative on the path.
vec3 verge(vec3 grass, vec3 path, float d, float w) {
	vec3 col = mix(grass, path * 0.78, fill(d - 0.2, w));
	col = mix(col, path, fill(d, w));
	return mix(col, INK, 0.8 * band(d - 0.2, 0.035, w));
}

vec3 plaza(vec2 p, float r, float w) {
	float a = atan(p.y, p.x) / 6.28318 * 16.0;
	float ring = floor(r / 3.5);
	float turn = a + ring * 0.5;
	vec3 stone = mod(floor(turn) + ring, 2.0) < 1.0 ? vec3(0.78, 0.55, 0.36) : vec3(0.86, 0.70, 0.48);
	float wedge = abs(fract(turn + 0.5) - 0.5) * 6.28318 / 16.0 * r;
	// Each big stone is laid as courses, so the plaza keeps detail close up.
	float course = abs(fract(r / 1.1667 + 0.5) - 0.5) * 1.1667;
	stone *= 0.95 + 0.1 * hash(vec2(floor(r / 1.1667), floor(turn * 2.0)));
	stone = mix(stone, stone * 0.72, 0.8 * fill(course - 0.022, w));
	stone = mix(stone, stone * 0.5, fill(wedge - 0.035, w));
	float seam = abs(r - round(r / 3.5) * 3.5);
	vec3 col = mix(stone, WALK * 0.85, fill(seam - 0.13, w));
	return mix(col, INK, 0.75 * band(seam - 0.15, 0.025, w));
}

vec3 court(vec2 c, float w) {
	vec2 b = abs(c);
	vec3 col = mix(asphalt(c + 100.0, vec3(0.05, 0.30, 0.40), w), asphalt(c + 130.0, vec3(0.75, 0.22, 0.07), w), fill(max(b.x - 7.5, b.y - 9.5), w));
	float key = max(b.x - 2.2, abs(b.y - 7.2) - 2.3);
	col = mix(col, vec3(0.62, 0.13, 0.06), fill(key, w));
	float in_play = max(b.x - 7.5, b.y - 9.5);
	float l = min(abs(length(c) - 2.4), max(b.y, in_play));
	l = min(l, abs(in_play));
	l = min(l, abs(key));
	l = min(l, max(abs(length(c - vec2(0.0, sign(c.y) * 9.5)) - 5.6), in_play));
	return mix(col, PAINT, fill(l - 0.075, w));
}

vec3 street(vec2 p, float w) {
	vec2 near = abs(abs(p) - 30.0);
	bool on_x = near.x < 4.5;
	bool on_z = near.y < 4.5;
	if (on_x || on_z) {
		vec3 col = asphalt(p, ROAD, w);
		vec2 q = on_x ? vec2(near.x, p.y) : vec2(near.y, p.x);
		float along = abs(abs(q.y) - 30.0);
		if (on_x && on_z) {
			return manhole(col, abs(p) - 30.0 - vec2(1.6, -1.2), w);
		}
		// Tyres have scuffed the paint off in thin streaks along the way they roll.
		vec2 roll = vec2(q.x * 9.0, q.y * 0.9);
		float scuff = noise(roll) * 0.65 + noise(roll * 2.3 + 40.0) * 0.35;
		float worn = 1.0 - 0.6 * smoothstep(0.66, 0.66 + 0.02 + w, scuff);
		float stripes = band(along - 6.3, 1.3, w) * fill(abs(fract(q.x * 0.6 + 0.5) - 0.5) - 0.27, w * 0.6);
		stripes = max(stripes, band(along - 8.35, 0.17, w));
		col = mix(col, PAINT, stripes * worn);
		col = mix(col, AMBER, fill(9.4 - along, w) * band(q.x, 0.12, w) * fill(abs(fract(q.y * 0.25) - 0.5) - 0.29, w * 0.25) * worn);
		// The gutter runs dark along the kerb.
		col = mix(col, ROAD * 0.62, fill(4.08 - q.x, w));
		vec2 lid = vec2(q.x - 2.1, mod(q.y, 23.0) - 11.5);
		return along > 9.0 ? manhole(col, lid, w) : col;
	}
	vec2 id = step(vec2(30.0), abs(p)) * sign(p);
	vec2 c = p - id * 47.0;
	vec2 edge = id * id;
	float rim = min(mix(25.5 - abs(p.x), abs(p.x) - 34.5, edge.x), mix(25.5 - abs(p.y), abs(p.y) - 34.5, edge.y));
	if (rim < 3.2) {
		vec3 col = slabs(p, WALK, 1.5, w);
		vec3 kerb = WALK * 1.4 * mix(1.0, 0.6, fill(joints(p, 3.0) - 0.04, w));
		col = mix(col, kerb, fill(rim - 0.38, w));
		col = mix(col, INK, 0.85 * max(fill(rim - 0.07, w), band(rim - 0.38, 0.03, w)));
		return mix(col, INK, 0.8 * fill(3.14 - rim, w));
	}
	if (id == vec2(0.0)) {
		float r = length(p);
		vec3 round_plaza = r < 14.6 ? plaza(p, r, w) : vec3(0.0);
		if (r < 13.6) { return round_plaza; }
		vec3 col = verge(lawn(p, w), gravel(p, w), min(abs(p.x), abs(p.y)) - 2.2, w);
		col = mix(col, WALK * 1.15, fill(r - 14.2, w));
		col = mix(col, INK, 0.85 * band(r - 14.2, 0.05, w));
		return mix(col, INK, 0.75 * band(r - 13.6, 0.03, w));
	}
	float k = mod(id.x * 2.0 + id.y * 3.0 + 8.0, 5.0);
	if (k < 1.0) {
		vec3 lot = asphalt(p, vec3(0.16, 0.17, 0.26), w);
		float row = abs(fract(c.y / 12.0) - 0.5) * 12.0;
		float lines = max(fill(1.6 - row, w) * band((fract(c.x / 3.2 + 0.5) - 0.5) * 3.2, 0.075, w), band(row - 1.6, 0.075, w));
		return mix(lot, PAINT, lines);
	}
	if (k < 2.0) { return court(c, w); }
	if (k < 3.0) {
		vec2 t = floor(p / 2.5);
		vec3 tile = mod(t.x + t.y, 2.0) < 1.0 ? vec3(0.62, 0.40, 0.40) : vec3(0.76, 0.62, 0.54);
		return slabs(p, tile, 1.25, w);
	}
	if (k < 4.0) { return verge(lawn(p, w), gravel(p, w), abs(c.x + sin(c.y * 0.35) * 3.0) - 1.6, w); }
	return slabs(p, vec3(0.34, 0.35, 0.47), 2.5, w);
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
	float pixel = max(length(fwidth(p)) * 0.72, 0.004);
	vec3 col = vec3(0.0);
	vec3 paper = PAPER;
	if (sd < 0.5) {
		col = street(p, pixel);
	} else {
		float e = 0.07;
		vec3 here = street(p, 0.01);
		float sketch = step(0.012, distance(here, street(p + vec2(e, 0.0), 0.01)) + distance(here, street(p + vec2(0.0, e), 0.01)));
		vec2 grid = abs(fract(p / 4.0) - 0.5) * 4.0;
		float faint = fill(1.965 - max(grid.x, grid.y), pixel);
		paper = mix(PAPER, mix(PAPER, PENCIL, 0.16), faint);
		paper = mix(paper, mix(PAPER, PENCIL, 0.42), sketch);
	}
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
	float lit = smoothstep(0.42, 0.58, ATTENUATION);
	float shade = mix(mix(0.42, 0.70, 1.0 - dots(world.xz, 0.3, 0.36)), 1.0, lit);
	DIFFUSE_LIGHT += vec3(shade) * mix(vec3(0.72, 0.74, 1.1), vec3(1.0), lit);
}
