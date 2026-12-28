shader_type spatial;
render_mode unshaded, cull_disabled, shadows_disabled, depth_test_disabled, depth_draw_never;

// Where the hero is aiming: an arrow near them, then dots out to the cursor. Drawn over everything else.
// The quad runs from the hero along +x, and `size` is its size in metres.
uniform vec2 size = vec2(9.0, 2.0);
uniform vec3 colour : source_color = vec3(0.91, 0.19, 0.48);
// Metres from the hero to the middle of the arrow.
uniform float arrow_at = 3.0;
const vec3 INK = vec3(0.007, 0.006, 0.014);
const float SPACING = 0.9;
const float ARROW_SCALE = 0.45;

float arrow(vec2 p) {
	p.y = abs(p.y);
	// A solid head with a notch cut out of its back.
	return max(dot(p - vec2(0.85, 0.0), vec2(0.6, 0.8)), -0.45 - p.x + (0.6 - p.y) * 0.6);
}

void fragment() {
	vec2 p = vec2(UV.x * size.x, (UV.y - 0.5) * size.y);
	float dist = arrow((p - vec2(arrow_at, 0.0)) / ARROW_SCALE) * ARROW_SCALE;
	float w = max(fwidth(p.x) + fwidth(p.y), 0.001) * 0.5;
	float first = arrow_at + 0.9;
	float n = round((p.x - first) / SPACING);
	float dot_x = first + n * SPACING;
	// None under the cursor itself.
	float shown = step(-0.5, n) * step(dot_x, size.x - 1.0);
	float spot = length(p - vec2(dot_x, 0.0)) - 0.03;
	dist = min(dist, mix(9.0, spot, shown));
	vec3 paint = mix(vec3(1.0), INK, smoothstep(-w, w, dist - 0.07));
	ALBEDO = mix(colour, paint, smoothstep(-w, w, dist));
	ALPHA = 1.0 - smoothstep(-w, w, dist - 0.13);
}
