// The comic panel. Mirrors Panel.distance_to_edge() in run/panel.gd.
global uniform vec4 panel_a;
global uniform vec4 panel_b;
global uniform vec2 panel_rot;
global uniform vec4 panel_cut;
global uniform float panel_cut_on;
global uniform vec4 panel_next_a;
global uniform vec4 panel_next_b;
global uniform vec2 panel_next_rot;
global uniform float panel_next_on;

const vec3 PAPER = vec3(0.904, 0.823, 0.644);
const vec3 INK = vec3(0.007, 0.006, 0.014);
const vec3 PENCIL = vec3(0.12, 0.27, 0.55);

float box_sd(vec2 p, vec4 r, float a) {
	vec2 d = p - r.xy;
	float c = cos(a);
	float s = sin(a);
	d = vec2(c * d.x + s * d.y, -s * d.x + c * d.y);
	vec2 q = abs(d) - r.zw;
	return length(max(q, 0.0)) + min(max(q.x, q.y), 0.0);
}

float panel_sd(vec2 p) {
	float d = min(box_sd(p, panel_a, panel_rot.x), box_sd(p, panel_b, panel_rot.y));
	return panel_cut_on > 0.5 ? max(d, dot(p - panel_cut.xy, panel_cut.zw)) : d;
}

float dots(vec2 p, float pitch, float fill) {
	mat2 r = mat2(vec2(0.7071, 0.7071), vec2(-0.7071, 0.7071));
	vec2 q = fract(r * p / pitch) - 0.5;
	float d = length(q) - fill;
	float w = max(fwidth(d), 0.001);
	return 1.0 - smoothstep(-w, w, d);
}
