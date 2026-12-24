shader_type spatial;
render_mode ambient_light_disabled, specular_disabled, cull_disabled;
#include "panel.gdshaderinc"

uniform float glow = 0.0;
varying vec3 world;
varying vec3 face;

void vertex() {
	world = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	face = normalize(MODEL_NORMAL_MATRIX * NORMAL);
}

vec2 plane_uv() {
	vec3 a = abs(face);
	return a.y > max(a.x, a.z) ? world.xz : (a.x > a.z ? world.zy : world.xy);
}

void fragment() {
	float outside = step(0.0, panel_sd(world.xz));
	ALBEDO = COLOR.rgb * (1.0 - outside) * (1.0 - glow);
	EMISSION = PAPER * outside + COLOR.rgb * 1.5 * glow * (1.0 - outside);
	ROUGHNESS = 1.0;
}

void light() {
	float n = dot(NORMAL, LIGHT) * step(0.5, ATTENUATION);
	float d = dots(plane_uv(), 0.42, 0.34);
	float shade = n > 0.55 ? 1.0 : (n > 0.12 ? mix(0.84, 0.66, d) : mix(0.52, 0.34, d));
	DIFFUSE_LIGHT += vec3(shade) * mix(vec3(0.8, 0.8, 1.12), vec3(1.0), step(0.12, n));
}
