shader_type canvas_item;
render_mode unshaded;
// Bends the corals and plants of the picture behind it when a wave of water passes, in whole
// art pixels. Lies over the whole view; only the listed places move, and their foot stays rooted.

const int MAX_PLANTS = 24;
const float BLOCK = 3.0; // screen pixels per art pixel

uniform sampler2D screen : hint_screen_texture, repeat_disable, filter_nearest;
uniform vec2 view_px = vec2(1920.0, 1080.0);
uniform vec4 plants[MAX_PLANTS]; // foot x, foot y, half width, height
uniform int plant_count = 0;
uniform vec2 center;
uniform float seconds = 100.0; // since the wave began
uniform float amplitude_px = 21.0;
uniform float reach_px = 560.0;
uniform float wave_speed = 900.0;

float sway(vec4 plant, vec2 at) {
	float height = (plant.y - at.y) / plant.w;
	float across = abs(at.x - plant.x) / plant.z;
	float grip = pow(clamp(height, 0.0, 1.0), 1.3);
	grip *= (1.0 - smoothstep(0.8, 1.2, across)) * (1.0 - smoothstep(1.0, 1.25, height));
	vec2 way = plant.xy - vec2(0.0, plant.w * 0.5) - center;
	float distance_px = length(way);
	float late = seconds - distance_px / wave_speed;
	if (grip <= 0.0 || late <= 0.0) {
		return 0.0;
	}
	float side = way.x < 0.0 ? -1.0 : 1.0;
	float power = 1.0 - smoothstep(reach_px * 0.35, reach_px, distance_px);
	return side * power * grip * sin(late * 6.5) * exp(-late * 1.5);
}

void fragment() {
	vec2 at = (floor(UV * view_px / BLOCK) + 0.5) * BLOCK;
	float shift = 0.0;
	for (int i = 0; i < plant_count; i++) {
		float own = sway(plants[i], at);
		shift = abs(own) > abs(shift) ? own : shift;
	}
	float moved = round(shift * amplitude_px / BLOCK) * BLOCK;
	COLOR = texture(screen, SCREEN_UV - vec2(moved / view_px.x, 0.0));
}
