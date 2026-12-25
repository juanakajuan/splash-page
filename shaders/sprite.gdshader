shader_type spatial;
render_mode unshaded, cull_disabled, shadows_disabled, alpha_to_coverage;
#include "panel.gdshaderinc"

// Paper cut-outs. INSTANCE_CUSTOM = frame, row, flip (+-1), flash. COLOR = tint, alpha is dissolve.
uniform sampler2D atlas : source_color, filter_linear_mipmap, repeat_disable;
uniform vec2 grid = vec2(8.0, 2.0);
uniform float size = 3.0;
uniform float foot = 0.25;
uniform float bias = 1.2;
// The hero is never erased or drained of colour.
uniform float is_hero = 0.0;
// An afterimage: the outline alone, printed as a screen of flat dots that shrink as the tint's alpha falls.
uniform float ghost = 0.0;
varying vec2 ground;
varying float flash;
varying vec4 tint;

void vertex() {
	vec3 origin = MODEL_MATRIX[3].xyz;
	float s = length(MODEL_MATRIX[0].xyz) * size;
	float squash = length(MODEL_MATRIX[1].xyz) / max(length(MODEL_MATRIX[0].xyz), 0.0001);
	vec3 right = MAIN_CAM_INV_VIEW_MATRIX[0].xyz;
	vec3 up = MAIN_CAM_INV_VIEW_MATRIX[1].xyz;
	vec3 back = MAIN_CAM_INV_VIEW_MATRIX[2].xyz;
	if (IN_SHADOW_PASS) {
		// The sun sees the cut-out standing upright, so the shadow starts at the feet.
		up = vec3(0.0, 0.92, 0.0);
	}
	vec3 at = origin + right * VERTEX.x * s * INSTANCE_CUSTOM.z + up * ((VERTEX.y + 0.5) * s * squash - foot);
	ground = origin.xz;
	flash = INSTANCE_CUSTOM.w;
	tint = COLOR;
	UV = (UV + vec2(INSTANCE_CUSTOM.x, INSTANCE_CUSTOM.y)) / grid;
	mat4 view_projection = PROJECTION_MATRIX * VIEW_MATRIX;
	vec4 clip = view_projection * vec4(at, 1.0);
	if (!IN_SHADOW_PASS) {
		// Same place on screen, but nearer in depth, so props do not swallow the character.
		vec4 near = view_projection * vec4(at + back * bias, 1.0);
		clip.z = near.z / near.w * clip.w;
	}
	POSITION = clip;
}

void fragment() {
	vec4 t = texture(atlas, UV);
	float print_dot = 0.0;
	if (ghost > 0.5) {
		vec2 q = fract(mat2(vec2(0.7071, 0.7071), vec2(-0.7071, 0.7071)) * FRAGCOORD.xy / (VIEWPORT_SIZE.y / 110.0)) - 0.5;
		print_dot = step(length(q), tint.a * 0.7);
	}
	ALPHA = ghost > 0.5 ? t.a * print_dot : t.a * step(fract(sin(dot(floor(FRAGCOORD.xy / 3.0), vec2(12.9, 78.2))) * 4375.5), tint.a);
	ALPHA_SCISSOR_THRESHOLD = 0.1;
	ALPHA_ANTIALIASING_EDGE = 0.5;
	ALPHA_TEXTURE_COORDINATE = UV * vec2(textureSize(atlas, 0));
	vec3 col = t.rgb * tint.rgb;
	float lum = dot(t.rgb, vec3(0.3, 0.6, 0.1));
	vec3 drawn = mix(PENCIL * 0.8, PAPER, smoothstep(0.02, 0.09, lum));
	col = mix(col, drawn, step(0.0, panel_sd(ground)) * (1.0 - is_hero));
	ALBEDO = ghost > 0.5 ? tint.rgb : mix(col, vec3(1.0), flash);
	ROUGHNESS = 0.25 * is_hero;
}
