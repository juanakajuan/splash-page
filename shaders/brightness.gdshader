shader_type canvas_item;

// Redraws whatever is already on screen, lighter or darker. Black and white stay put.
uniform sampler2D screen : hint_screen_texture, filter_nearest, repeat_disable;
uniform float brightness = 1.0;

void fragment() {
	COLOR = vec4(pow(texture(screen, SCREEN_UV).rgb, vec3(1.0 / brightness)), 1.0);
}
