shader_type canvas_item;
// Bends a plant in whole art pixels. The bottom edge stays rooted.

uniform float amplitude_px = 5.0;
uniform float speed = 1.1;
uniform float phase = 0.0;
const float BLOCK = 3.0; // screen pixels per art pixel

void fragment() {
	float row = floor(UV.y / TEXTURE_PIXEL_SIZE.y / BLOCK) * BLOCK * TEXTURE_PIXEL_SIZE.y;
	float height = 1.0 - row;
	float shift = round(sin(TIME * speed + phase - height * 2.2) * amplitude_px / BLOCK * pow(height, 1.4)) * BLOCK;
	COLOR = texture(TEXTURE, UV + vec2(shift * TEXTURE_PIXEL_SIZE.x, 0.0));
}
