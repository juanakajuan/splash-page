shader_type particles;
// Crumbs knocked loose by a hit. fx.gd hands each one its place, speed and colour, and the stock process
// material would paint over the colour.
const float GRAVITY = 16.0;

void start() {
	CUSTOM.x = mix(0.5, 1.0, fract(sin(float(INDEX) * 12.9898) * 43758.5));
}

void process() {
	float age = CUSTOM.y / LIFETIME;
	CUSTOM.y += DELTA;
	VELOCITY.y -= GRAVITY * DELTA;
	float size = CUSTOM.x * max(1.0 - age * age, 0.0);
	float turn = CUSTOM.y * mix(-9.0, 9.0, CUSTOM.x);
	TRANSFORM[0].xyz = vec3(cos(turn), 0.0, -sin(turn)) * size;
	TRANSFORM[1].xyz = vec3(0.0, size, 0.0);
	TRANSFORM[2].xyz = vec3(sin(turn), 0.0, cos(turn)) * size;
}
