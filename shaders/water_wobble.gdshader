shader_type canvas_item;
// Slow horizontal wobble in whole art pixels, for distant layers.

uniform float amplitude_px = 1.0;
uniform float wave_length_px = 70.0;
uniform float speed = 0.7;
const float BLOCK = 3.0; // screen pixels per art pixel

void fragment() {
	float row = floor(UV.y / TEXTURE_PIXEL_SIZE.y / BLOCK) * BLOCK;
	float shift = round(sin(row / wave_length_px * TAU + TIME * speed) * amplitude_px / BLOCK) * BLOCK;
	COLOR = texture(TEXTURE, UV + vec2(shift * TEXTURE_PIXEL_SIZE.x, 0.0));
}
