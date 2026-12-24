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

void fragment() {
	int mode = int(d.x + 0.5);
	float t = d.y;
	vec2 p = (UV - 0.5) * size;
	float r = length(p);
	float R = size.x * 0.5;
	float ang = atan(p.y, p.x);
	vec4 c = vec4(0.0);
	if (mode == 0) { // shock ring
		float at = R * (1.0 - pow(1.0 - t, 3.0));
		float thick = max(R * 0.24 * (1.0 - t), 0.02);
		float wob = (noise1(ang * 5.0 + d.w * 9.0) - 0.5) * thick * 0.7;
		c = outlined(abs(r - at + thick * 0.5 + wob) - thick * 0.5, 0.09, tint.rgb, tint.a * (1.0 - smoothstep(0.75, 0.95, t)));
	} else if (mode == 1) { // punch arc, opens towards +x, param = half angle
		float at = R * (0.35 + 0.65 * (1.0 - pow(1.0 - t, 3.0)));
		float taper = 1.0 - abs(ang) / d.z;
		float thick = R * 0.42 * (1.0 - t) * clamp(taper * 1.8, 0.0, 1.0);
		float spikes = (abs(fract(ang * 5.0 + d.w) - 0.5)) * thick * 0.5;
		float dist = abs(r - at + thick * 0.5) - thick * 0.5 + spikes;
		c = outlined(max(dist, -taper), 0.1, mix(tint.rgb, vec3(1.0), step(at - thick * 0.45, r) * 0.6), step(0.03, thick));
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
	} else if (mode == 5) { // beam
		float half_w = size.y * 0.5 * (1.0 - t * t) * (0.82 + 0.18 * noise1(p.x * 3.0 + TIME * 40.0));
		half_w *= smoothstep(0.0, 0.03, UV.x);
		float y = abs(p.y);
		c = outlined(y - half_w, 0.09, y < half_w * 0.42 ? vec3(1.0, 1.0, 0.92) : tint.rgb, step(0.03, half_w));
	} else if (mode == 6) { // lightning segment
		float s = p.x * 1.1 + d.w * 50.0;
		float zig = (abs(fract(s) - 0.5) * 2.0 - 0.5) * 0.9 + (noise1(s * 2.3 + floor(TIME * 24.0)) - 0.5) * 0.7;
		zig *= smoothstep(0.0, 0.08, UV.x) * smoothstep(1.0, 0.92, UV.x) * size.y * 0.42;
		float half_w = size.y * 0.13 * (1.0 - t);
		c = outlined(abs(p.y - zig) - half_w - 0.07, 0.07, abs(p.y - zig) < half_w * 0.5 ? vec3(1.0) : tint.rgb, 1.0 - smoothstep(0.7, 1.0, t));
	} else if (mode == 7) { // ink splat that soaks in
		float edge = R * (0.42 + 0.5 * pow(noise1(ang * 2.5 + d.w * 60.0 + 20.0), 2.0)) * min(t * 14.0, 1.0);
		float seam = smoothstep(2.6, 3.14, abs(ang));
		edge = mix(edge, R * 0.5, seam);
		float w = fwidth(r);
		c = vec4(tint.rgb, tint.a * (1.0 - smoothstep(edge - w, edge + w, r)) * (1.0 - smoothstep(0.7, 1.0, t)));
	} else if (mode == 8) { // orb shot
		float pulse = 0.88 + 0.12 * sin(TIME * 22.0 + d.w * 30.0);
		c = outlined(r - R * pulse, R * 0.24, r < R * 0.42 ? vec3(1.0, 0.98, 0.9) : tint.rgb, 1.0);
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
		c = vec4(INK, 0.55 * (1.0 - smoothstep(1.0 - w, 1.0, length(q))));
	} else { // pow star burst
		float spikes = 0.62 + 0.38 * abs(fract(ang / 6.28318 * 9.0 + d.w) - 0.5) * 2.0;
		float edge = R * spikes * (1.0 - pow(1.0 - t, 4.0)) * (1.0 - smoothstep(0.6, 1.0, t));
		c = outlined(r - edge, 0.09, r < edge * 0.5 ? vec3(1.0, 0.95, 0.75) : tint.rgb, step(0.05, edge));
	}
	ALBEDO = c.rgb;
	ALPHA = c.a;
}
