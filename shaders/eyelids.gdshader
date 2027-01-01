shader_type canvas_item;
// Two eyelids that close over the view, with a dithered edge in art pixels. Use on a ColorRect.

uniform float gap : hint_range(0.0, 1.0) = 1.0; // 1: wide open, 0: closed
uniform vec4 darkness : source_color = vec4(0.02, 0.03, 0.12, 1.0);
uniform vec2 size_px = vec2(1920.0, 1080.0);
const float BLOCK = 3.0; // screen pixels per art pixel
const float SOFTNESS = 0.08;

float bayer(ivec2 p) {
	int x = p.x ^ p.y;
	int value = ((x & 1) << 3) | ((p.y & 1) << 2) | (x & 2) | ((p.y & 2) >> 1);
	return (float(value) + 0.5) / 16.0;
}

void fragment() {
	ivec2 cell = ivec2(UV * size_px / BLOCK);
	vec2 place = (vec2(cell) + 0.5) * BLOCK / size_px * 2.0 - 1.0;
	// open, the lids are out of sight even in the corners
	float lid = gap * 1.8 * (1.0 - 0.38 * place.x * place.x);
	float covered = (abs(place.y) - lid) / SOFTNESS + 1.0;
	COLOR = vec4(darkness.rgb, step(bayer(cell), covered));
}
