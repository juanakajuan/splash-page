shader_type spatial;
render_mode ambient_light_disabled, specular_disabled;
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
	// Things sit in their own shade where they meet the street.
	float foot = mix(0.74, 1.0, smoothstep(0.0, 0.45, world.y));
	ALBEDO = COLOR.rgb * foot * (1.0 - outside) * (1.0 - glow);
	EMISSION = PAPER * outside + COLOR.rgb * 1.5 * glow * (1.0 - outside);
	ROUGHNESS = 1.0;
}

void light() {
	float n = dot(NORMAL, LIGHT) * smoothstep(0.4, 0.6, ATTENUATION);
	float d = dots(plane_uv(), 0.3, 0.34);
	float lit = smoothstep(0.10, 0.13, n);
	float full = smoothstep(0.50, 0.53, n);
	float shade = mix(mix(0.56, 0.42, d), mix(0.88, 0.74, d), lit);
	shade = mix(shade, 1.0, full);
	// A hard white glint where a curved, painted surface turns through the light. Leaves stay matt.
	float paint = step(ALBEDO.g, max(ALBEDO.r, ALBEDO.b) * 1.5);
	shade += 0.45 * paint * smoothstep(0.975, 0.985, dot(NORMAL, normalize(LIGHT + VIEW))) * full * step(0.002, length(fwidth(face)));
	DIFFUSE_LIGHT += vec3(shade) * mix(vec3(0.8, 0.8, 1.12), vec3(1.0), lit);
}
