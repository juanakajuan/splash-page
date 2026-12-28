shader_type spatial;
render_mode unshaded, cull_disabled, shadows_disabled, depth_draw_never;

// Flat comic effects: every ring, puddle, telegraph, beam, bolt and splat in the game.
// INSTANCE_CUSTOM = mode, progress 0..1, parameter, seed. Quads lie on the ground, UV.x along the length.
varying flat vec4 d;
varying vec2 size;
varying vec4 tint;
const vec3 INK = vec3(0.007, 0.006, 0.014);

void vertex() {
	d = INSTANCE_CUSTOM;
	tint = COLOR;
	size = vec2(length(MODEL_MATRIX[0].xyz), length(MODEL_MATRIX[2].xyz));
}

float h1(float x) { return fract(sin(x * 91.17) * 43758.55); }
float noise1(float x) { float i = floor(x); return mix(h1(i), h1(i + 1.0), smoothstep(0.0, 1.0, fract(x))); }

vec4 outlined(float dist, float line, vec3 col, float alpha) {
	float w = max(fwidth(dist), 0.0005);
	float inside = 1.0 - smoothstep(-w, w, dist);
	float fill = 1.0 - smoothstep(-w, w, dist + line);
	return vec4(mix(INK, col, fill), inside * alpha);
}

// A screen of dots lying on the ground; fill 0..1 grows them until they join up.
float dots(vec2 p, float pitch, float fill) {
	vec2 q = fract(mat2(vec2(0.7071, 0.7071), vec2(-0.7071, 0.7071)) * p / pitch) - 0.5;
	float dist = length(q) - fill * 0.72;
	float w = max(fwidth(p.x) + fwidth(p.y), 0.001) / pitch * 0.7;
	return 1.0 - smoothstep(-w, w, dist);
}

// Thrown ink: a pool, arms of uneven reach that end in beads, and the drops that flew off.
float splash(vec2 p, float R, float seed) {
	float dist = length(p) - R * 0.40;
	for (int i = 0; i < 8; i++) {
		float n = float(i);
		float a = (n + 0.7 * h1(seed * 31.0 + n)) * 0.7854;
		vec2 dir = vec2(cos(a), sin(a));
		float reach = R * (0.42 + 0.40 * h1(seed * 17.0 + n * 3.1));
		float bead = R * (0.05 + 0.08 * h1(seed * 7.0 + n * 5.3));
		float t = clamp(dot(p, dir) / reach, 0.0, 1.0);
		float arm = length(p - dir * reach * t) - mix(R * 0.17, bead * 0.55, sqrt(t));
		arm = min(arm, length(p - dir * reach) - bead);
		float k = R * 0.10;
		float h = clamp(0.5 + 0.5 * (arm - dist) / k, 0.0, 1.0);
		dist = mix(arm, dist, h) - k * h * (1.0 - h);
		if (h1(seed * 3.0 + n) > 0.45) { dist = min(dist, length(p - dir * (reach + bead * 2.6)) - bead * 0.62); }
	}
	return dist;
}

void fragment() {
	int mode = int(d.x + 0.5);
	float t = d.y;
	vec2 p = (UV - 0.5) * size;
	float r = length(p);
	float R = size.x * 0.5;
	float ang = atan(p.y, p.x);
	vec4 c = vec4(0.0);
	if (mode == 0) { // shock ring, trailing dots
		float at = R * (1.0 - pow(1.0 - t, 3.0));
		float thick = max(R * 0.20 * (1.0 - t), 0.02);
		float wob = (noise1(ang * 5.0 + d.w * 9.0) - 0.5) * thick * 0.5;
		float fade = 1.0 - smoothstep(0.75, 0.95, t);
		float trail = smoothstep(at * 0.45, at - thick, r) * step(r, at - thick * 0.5);
		c = vec4(tint.rgb, tint.a * fade * 0.9 * dots(p, 0.42, trail * 0.62 * (1.0 - t)));
		vec4 band = outlined(abs(r - at + thick * 0.5 + wob) - thick * 0.5, 0.07, mix(tint.rgb, vec3(1.0), 0.6 * step(at - thick * 0.38, r)), tint.a * fade);
		c = mix(c, vec4(band.rgb, 1.0), band.a);
	} else if (mode == 1) { // punch swoosh, opens towards +x, param = half angle
		float at = R * (0.40 + 0.60 * (1.0 - pow(1.0 - t, 3.0)));
		float taper = clamp(1.0 - abs(ang) / d.z, 0.0, 1.0);
		float body = R * 0.46 * (1.0 - t) * sqrt(taper);
		// The inner side breaks up into dry-brush speed lines.
		float strand = ang * 9.0 + d.w * 20.0;
		float comb = mix(h1(floor(strand)), h1(floor(strand) + 1.0), smoothstep(0.25, 0.75, fract(strand)));
		float inner = at - body * (0.45 + 0.75 * comb);
		vec3 paint = r > at - body * 0.26 ? vec3(1.0) : tint.rgb;
		c = outlined(max(r - at, inner - r), 0.07, paint, step(0.03, body) * step(abs(ang), d.z));
		float mist = smoothstep(at * 0.35, inner, r) * step(r, inner) * taper;
		c = mix(vec4(tint.rgb, 0.85 * dots(p, 0.36, mist * 0.55 * (1.0 - t))), c, c.a);
		c.a *= tint.a;
	} else if (mode == 2) { // puddle
		float edge = R * min(t * 9.0, 1.0) * (0.80 + 0.12 * sin(ang * 5.0 + d.w * 20.0 + TIME * 1.3) + 0.08 * sin(ang * 9.0 - TIME * 2.0 + d.w * 7.0));
		edge *= 1.0 - smoothstep(0.88, 1.0, t);
		float bub = step(0.78, noise1(p.x * 1.7 + d.w * 40.0 + TIME) * noise1(p.y * 1.7 - TIME * 0.8 + d.w * 17.0) * 1.7);
		c = outlined(r - edge, 0.08, mix(tint.rgb, tint.rgb * 2.2 + 0.05, bub), tint.a);
	} else if (mode == 3) { // danger circle filling up
		float w = fwidth(r);
		float hatch = step(0.5, fract((p.x + p.y) * 0.9));
		float fill = step(r, R * t);
		c.rgb = tint.rgb;
		c.a = (0.22 + 0.33 * fill + 0.13 * hatch) * (1.0 - smoothstep(R - w, R, r));
		c = mix(c, vec4(INK, 1.0), (1.0 - smoothstep(0.08, 0.08 + w, abs(r - R + 0.12))));
	} else if (mode == 4) { // danger lane, fills along x
		vec2 q = abs(p) - size * 0.5;
		float b = max(q.x, q.y);
		float hatch = step(0.5, fract((p.x - abs(p.y)) * 0.5 - TIME * 2.0));
		c.rgb = tint.rgb;
		c.a = 0.20 + 0.32 * step(UV.x, t) + 0.16 * hatch;
		c = mix(c, vec4(INK, 1.0), step(-0.13, b));
	} else if (mode == 5) { // beam: hot core, bright sheath, streaks racing along it
		float full = size.y * 0.5 * (1.0 - t * t) * smoothstep(0.0, 0.02, UV.x);
		float half_w = full * (0.86 + 0.14 * noise1(p.x * 2.2 - TIME * 34.0));
		float y = abs(p.y);
		float core = half_w * (0.40 + 0.12 * noise1(p.x * 3.1 - TIME * 46.0 + 7.0));
		float lane = floor((p.y / max(full, 0.01) + 1.0) * 5.0);
		float streak = step(0.80, noise1(p.x * 0.55 - TIME * 15.0 + lane * 13.7));
		vec3 paint = y < core ? vec3(1.0, 1.0, 0.95) : (y < core + half_w * 0.18 ? mix(tint.rgb, vec3(1.0, 0.9, 0.6), 0.62) : mix(tint.rgb, vec3(1.0), 0.45 * streak));
		c = outlined(y - half_w, 0.075, paint, step(0.03, half_w) * tint.a);
	} else if (mode == 6) { // lightning segment, struck afresh many times a second
		float roll = floor(TIME * 20.0) + d.w * 50.0;
		float s = p.x * 0.95 + d.w * 13.0;
		float pin = smoothstep(0.0, 0.10, UV.x) * smoothstep(1.0, 0.90, UV.x) * size.y;
		float kink = mix(h1(floor(s) + roll), h1(floor(s) + 1.0 + roll), fract(s)) - 0.5;
		float fine = mix(h1(floor(s * 2.7) - roll), h1(floor(s * 2.7) + 1.0 - roll), fract(s * 2.7)) - 0.5;
		float bolt = abs(p.y - (kink * 0.80 + fine * 0.26) * pin);
		// A thinner fork that leaves the main stroke and comes back.
		float fork = abs(p.y - (kink * 0.35 - fine * 1.0) * pin);
		float half_w = size.y * 0.10 * (1.0 - t);
		float gone = 1.0 - smoothstep(0.7, 1.0, t);
		vec4 thin = outlined(fork - half_w * 0.34 - 0.03, 0.035, tint.rgb, gone);
		c = outlined(bolt - half_w - 0.06, 0.055, bolt < half_w * 0.55 ? vec3(1.0) : tint.rgb, gone);
		c = mix(thin, c, max(c.a, step(thin.a, 0.001)));
	} else if (mode == 7) { // ink splat that soaks in
		float spread = R * min(t * 14.0, 1.0);
		float dist = splash(p, max(spread, 0.01), d.w);
		float w = max(fwidth(dist), 0.0005);
		vec3 wet = mix(tint.rgb * 0.62, tint.rgb, 1.0 - smoothstep(-w, w, dist + 0.055));
		float shine = max(dist + R * 0.13, -(splash(p + R * vec2(0.06, 0.07), max(spread, 0.01), d.w) + R * 0.13));
		wet = mix(wet, mix(tint.rgb, vec3(1.0), 0.45), 1.0 - smoothstep(-w, w, shine + 0.012));
		c = vec4(wet, tint.a * (1.0 - smoothstep(-w, w, dist)) * (1.0 - smoothstep(0.7, 1.0, t)));
	} else if (mode == 8) { // orb shot
		float pulse = 0.9 + 0.1 * sin(TIME * 22.0 + d.w * 30.0);
		float lit = length(p + R * vec2(0.16, 0.18));
		vec3 paint = lit < R * 0.26 ? vec3(1.0, 0.98, 0.9) : (lit < R * 0.46 ? mix(tint.rgb, vec3(1.0), 0.45) : tint.rgb);
		c = outlined(r - R * pulse, R * 0.17, paint, 1.0);
	} else if (mode == 9) { // aura marker under heroes, civilians and pickups; param = arc filled
		float w = fwidth(r);
		float ring = 1.0 - smoothstep(0.07, 0.07 + w, abs(r - R + 0.15));
		float a01 = fract(atan(p.x, -p.y) / 6.28318 + 1.0);
		float fill = step(a01, d.z) * step(r, R - 0.1);
		c = vec4(tint.rgb, max(ring * tint.a, fill * 0.55 * tint.a));
	} else if (mode == 10) { // editor's cut line
		float y = abs(p.y);
		float half_w = size.y * 0.5 * (0.6 + 0.4 * noise1(p.x * 1.4 + d.w * 9.0));
		float dash = t < 0.999 ? step(0.35, fract(p.x * 0.35 - TIME * 2.5)) * step(UV.x, t * 1.4) : 1.0;
		c = vec4(tint.rgb, step(y, half_w) * dash);
	} else if (mode == 11) { // speed streak
		float half_w = size.y * 0.5 * (1.0 - t) * UV.x;
		c = vec4(tint.rgb, step(abs(p.y), half_w) * tint.a);
	} else if (mode == 13) { // contact shadow
		vec2 q = (UV - 0.5) * 2.0;
		float w = fwidth(length(q));
		c = vec4(INK, 0.42 * (1.0 - smoothstep(1.0 - w, 1.0, length(q))));
	} else if (mode == 14) { // chevron showing where the hero is aiming, points towards +x
		vec2 q = vec2(p.x - size.x * 0.32, abs(p.y));
		float dist = abs(q.x + q.y * 0.9) * 0.743 - 0.13;
		dist = max(dist, q.y - size.y * 0.42);
		c = outlined(dist, 0.06, tint.rgb, tint.a);
	} else { // pow star burst
		float spikes = 0.62 + 0.38 * abs(fract(ang / 6.28318 * 9.0 + d.w) - 0.5) * 2.0;
		float edge = R * spikes * (1.0 - pow(1.0 - t, 4.0)) * (1.0 - smoothstep(0.6, 1.0, t));
		vec3 paint = r < edge * 0.42 ? vec3(1.0, 0.97, 0.85) : (r < edge * 0.70 ? mix(tint.rgb, vec3(1.0, 0.85, 0.35), 0.65) : tint.rgb);
		c = outlined(r - edge, 0.075, paint, step(0.05, edge));
	}
	ALBEDO = c.rgb;
	ALPHA = c.a;
}
