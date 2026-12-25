shader_type canvas_item;
// Moving light net on the sea floor, below a given row of the texture.

uniform float floor_row = 316.0;
uniform float strength = 0.16;
uniform float speed = 0.45;

float net(vec2 uv, float time) {
	vec2 p = mod(uv * TAU, TAU) - 250.0;
	vec2 i = p;
	float c = 1.0;
	for (int n = 0; n < 4; n++) {
		float t = time * (1.0 - 3.5 / float(n + 1));
		i = p + vec2(cos(t - i.x) + sin(t + i.y), sin(t - i.y) + cos(t + i.x));
		c += 1.0 / length(vec2(p.x / (sin(i.x + t) / 0.005), p.y / (cos(i.y + t) / 0.005)));
	}
	c = 1.17 - pow(c / 4.0, 1.4);
	return pow(abs(c), 8.0);
}

void fragment() {
	vec2 pixel = floor(UV / TEXTURE_PIXEL_SIZE);
	float depth = pixel.y - floor_row;
	if (depth > 0.0) {
		float light = net(vec2(pixel.x / 130.0, pixel.y / 48.0), TIME * speed + 20.0);
		float level = step(0.28, light) * 0.6 + step(0.6, light) * 0.4;
		COLOR.rgb *= 1.0 + level * strength;
	}
}
