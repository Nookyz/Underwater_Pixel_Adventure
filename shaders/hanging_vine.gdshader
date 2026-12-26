shader_type canvas_item;
// Swings something that hangs, in whole art pixels. The top edge stays attached.

uniform float swing_px = 0.0; // at the tip, set by the script
uniform float idle_px = 5.0;
uniform float speed = 0.9;
uniform float phase = 0.0;
const float BLOCK = 3.0; // screen pixels per art pixel

void fragment() {
	float depth = floor(UV.y / TEXTURE_PIXEL_SIZE.y / BLOCK) * BLOCK * TEXTURE_PIXEL_SIZE.y;
	float idle = sin(TIME * speed + phase - depth * 2.4) * idle_px;
	float shift = round((idle + swing_px) * pow(depth, 1.3) / BLOCK) * BLOCK;
	COLOR = texture(TEXTURE, UV - vec2(shift * TEXTURE_PIXEL_SIZE.x, 0.0));
}
