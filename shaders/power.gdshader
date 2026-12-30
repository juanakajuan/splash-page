shader_type spatial;
render_mode unshaded, shadows_disabled, depth_draw_always;

// The hero's own shots and shields: see-through and without ink lines, so villains and the aim stand out over them.
uniform float alpha = 0.28;

void fragment() {
	ALBEDO = COLOR.rgb;
	ALPHA = alpha;
}
