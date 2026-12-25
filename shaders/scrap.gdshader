shader_type spatial;
render_mode unshaded, cull_disabled, shadows_disabled;
#include "panel.gdshaderinc"
// Torn comic scraps: billboards that flutter down, rock on the street, then tumble to the hero.
// INSTANCE_CUSTOM = phase, cell of the sheet, seconds since dropped, seconds in flight.
uniform sampler2D sheet : source_color, filter_linear_mipmap, repeat_disable;

const vec2 GRID = vec2(4.0, 2.0);
const float FIRST_COVER = 6.0;
const float FALL = 0.7;

varying vec2 cell_uv;
varying flat float foil;
varying flat float shine;

void vertex() {
	float s = length(MODEL_MATRIX[0].xyz);
	float phase = INSTANCE_CUSTOM.x;
	float cell = INSTANCE_CUSTOM.y;
	float age = INSTANCE_CUSTOM.z;
	float flight = INSTANCE_CUSTOM.w;
	float air = max(1.0 - age / FALL, 0.0);
	float turn = phase * TAU;

	float tilt = (fract(phase * 7.0) - 0.5) * 0.7 + 0.1 * sin(age * 2.6 + turn) + air * 0.9 * sin(age * 13.0 + turn) + flight * 9.0;
	// Paper turning over: never quite edge on, or it would vanish.
	float flip = cos(air * 7.0 + flight * 11.0);
	flip = (flip < 0.0 ? -1.0 : 1.0) * max(abs(flip), 0.3);
	vec2 p = vec2(VERTEX.x * flip, VERTEX.y);
	p = vec2(cos(tilt) * p.x - sin(tilt) * p.y, sin(tilt) * p.x + cos(tilt) * p.y);
	p.x += air * 0.5 * sin(age * 9.0 + turn);
	p.y += 0.55 + 0.06 * sin(age * 3.0 + turn) + 1.5 * air * air;

	vec3 at = MODEL_MATRIX[3].xyz + (MAIN_CAM_INV_VIEW_MATRIX[0].xyz * p.x + MAIN_CAM_INV_VIEW_MATRIX[1].xyz * p.y) * s;
	VERTEX = (inverse(MODEL_MATRIX) * vec4(at, 1.0)).xyz;
	cell_uv = UV;
	UV = (UV + vec2(mod(cell, GRID.x), floor(cell / GRID.x))) / GRID;
	foil = step(FIRST_COVER - 0.5, cell);
	shine = fract(age * 0.7 + phase);
}

void fragment() {
	vec4 print = texture(sheet, UV);
	if (print.a < 0.5) { discard; }
	vec3 col = print.rgb;
	if (foil > 0.5) {
		// Holographic bands on the bright inks, and a hard glint that sweeps across.
		float slant = cell_uv.x + cell_uv.y * 0.6;
		float bright = smoothstep(0.25, 0.6, max(col.r, max(col.g, col.b)));
		vec3 rainbow = 0.5 + 0.5 * cos(TAU * (slant * 1.3 - shine + vec3(0.0, 0.33, 0.67)));
		col = mix(col, col * 0.6 + rainbow * 0.55, 0.4 * bright);
		float glint = abs(slant - mix(-0.4, 2.6, shine));
		col = mix(col, vec3(1.0), step(glint, 0.13) * 0.85 * bright);
	}
	ALBEDO = col;
	ROUGHNESS = 0.0;
}
