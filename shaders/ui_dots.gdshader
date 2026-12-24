shader_type canvas_item;
// Ben-Day dots that swell towards one corner, for panels and menu backgrounds.
uniform vec4 base : source_color = vec4(0.95, 0.91, 0.82, 1.0);
uniform vec4 ink : source_color = vec4(0.9, 0.2, 0.18, 1.0);
uniform float pitch = 14.0;
uniform vec2 heavy = vec2(1.0, 1.0);
uniform float amount = 1.0;
uniform float rays = 0.0;
varying vec2 at;
void vertex() { at = VERTEX; }
void fragment() {
	mat2 r = mat2(vec2(0.7071, 0.7071), vec2(-0.7071, 0.7071));
	vec2 q = r * (at + vec2(TIME * 3.0, 0.0)) / pitch;
	float k = clamp(1.0 - distance(UV, heavy) * 0.95, 0.0, 1.0) * amount;
	float d = length(fract(q) - 0.5) - k * 0.72;
	float w = fwidth(d);
	vec3 c = mix(ink.rgb, base.rgb, smoothstep(-w, w, d));
	if (rays > 0.0) {
		vec2 p = UV - heavy;
		float a = atan(p.y, p.x) / 6.28318 * 28.0 + TIME * 0.25;
		c = mix(c, base.rgb * 1.08, step(0.5, fract(a)) * rays);
	}
	COLOR = vec4(c, base.a);
}
