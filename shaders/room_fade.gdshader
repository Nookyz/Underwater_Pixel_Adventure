shader_type canvas_item;
// Darkness closing in from the edges in dithered art pixels. Use on a ColorRect.

uniform float amount : hint_range(0.0, 1.0) = 0.0;
uniform vec4 darkness : source_color = vec4(0.02, 0.03, 0.12, 1.0);
uniform vec2 size_px = vec2(1920.0, 1080.0);
const float BLOCK = 3.0; // screen pixels per art pixel

float bayer(ivec2 p) {
	int x = p.x ^ p.y;
	int value = ((x & 1) << 3) | ((p.y & 1) << 2) | (x & 2) | ((p.y & 2) >> 1);
	return (float(value) + 0.5) / 16.0;
}

void fragment() {
	ivec2 cell = ivec2(UV * size_px / BLOCK);
	float edge = length((UV - 0.5) * vec2(1.6, 1.0)) / 0.95;
	float covered = amount * 2.0 - (1.0 - edge);
	COLOR = vec4(darkness.rgb, step(bayer(cell), covered));
}
