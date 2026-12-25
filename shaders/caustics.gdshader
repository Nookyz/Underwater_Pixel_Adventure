shader_type canvas_item;
// Moving net of light on the sea floor, weaker on objects above it.

uniform float floor_row = 948.0;
uniform float strength = 0.30;
uniform float speed = 0.5;
const float PATTERN = 1.5; // the net is tuned for a 1280 px wide view

void fragment() {
	vec2 p = floor(UV / TEXTURE_PIXEL_SIZE) / PATTERN;
	float t = TIME * speed;
	float wx = p.x / 27.0 + 1.4 * sin(p.y / 17.0 + t * 0.7) + sin(p.x / 61.0 - t * 0.5);
	float wy = p.y / 11.0 + 1.3 * sin(p.x / 23.0 + t * 0.6);
	float net = abs(sin(wx + t * 0.3) + sin(wy * 0.9 + sin(wx * 0.6) + t));
	float light = (1.0 - step(0.13, net)) * 0.6 + (1.0 - step(0.32, net)) * 0.4;
	float place = clamp((p.y - floor_row / PATTERN + 40.0) / 60.0, 0.22, 1.0);
	COLOR.rgb *= 1.0 + light * strength * place;
}
