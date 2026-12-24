shader_type spatial;
render_mode unshaded, cull_disabled, shadows_disabled;
#include "panel.gdshaderinc"
// Ink drops: a billboard drop with a hard outline. INSTANCE_CUSTOM.x = phase.
varying vec3 tint;
varying float phase;
void vertex() {
	float s = length(MODEL_MATRIX[0].xyz);
	phase = INSTANCE_CUSTOM.x;
	tint = COLOR.rgb;
	float bob = 0.12 * sin(TIME * 4.0 + phase * 6.28);
	vec3 at = MODEL_MATRIX[3].xyz + (MAIN_CAM_INV_VIEW_MATRIX[0].xyz * VERTEX.x + MAIN_CAM_INV_VIEW_MATRIX[1].xyz * (VERTEX.y + 0.5 + bob)) * s;
	VERTEX = (inverse(MODEL_MATRIX) * vec4(at, 1.0)).xyz;
}
void fragment() {
	vec2 p = (UV - 0.5) * 2.0;
	p.y += 0.12;
	float r = length(vec2(p.x * (1.0 + max(-p.y, 0.0) * 1.5), p.y - 0.25));
	float body = 0.62;
	float tip = max(r - body, -10.0);
	float w = fwidth(tip);
	if (tip > w) { discard; }
	vec3 col = tint;
	col = mix(col, vec3(1.0), 1.0 - smoothstep(0.1, 0.14, length(p - vec2(-0.18, 0.12))));
	col = mix(col, INK, smoothstep(-0.19, -0.15, tip));
	ALBEDO = col;
	ROUGHNESS = 0.0;
}
