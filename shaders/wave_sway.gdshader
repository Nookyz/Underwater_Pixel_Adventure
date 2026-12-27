shader_type canvas_item;
render_mode unshaded;
// Bends the corals and plants of the picture behind it, in whole art pixels: when a wave of water
// passes and, if idle_px is set, all the time. Lies over the whole view; only the listed places move, and their foot stays rooted.

const int MAX_PLANTS = 40;
uniform float block = 3.0; // screen pixels per art pixel

uniform sampler2D screen : hint_screen_texture, repeat_disable, filter_nearest;
uniform vec2 view_px = vec2(1920.0, 1080.0);
uniform vec4 plants[MAX_PLANTS]; // foot x, foot y, half width, height
uniform int plant_count = 0;
uniform vec2 center;
uniform float seconds = 100.0; // since the wave began
uniform float amplitude_px = 21.0;
uniform float reach_px = 560.0;
uniform float wave_speed = 900.0;
uniform float idle_px = 0.0;
uniform float surface_height = 0.0; // the water surface at the top of the view ripples down to here

// How much this place of a plant gives way; 0 outside it and at its foot.
float grip(vec4 plant, vec2 at) {
	float height = (plant.y - at.y) / plant.w;
	float across = abs(at.x - plant.x) / plant.z;
	float bend = pow(clamp(height, 0.0, 1.0), 1.3);
	return bend * (1.0 - smoothstep(0.8, 1.2, across)) * (1.0 - smoothstep(1.0, 1.25, height));
}

// Swing of a plant after the wave has reached it, -1 to 1.
float swing(vec4 plant) {
	vec2 way = plant.xy - vec2(0.0, plant.w * 0.5) - center;
	float distance_px = length(way);
	float late = seconds - distance_px / wave_speed;
	if (late <= 0.0) {
		return 0.0;
	}
	float side = way.x < 0.0 ? -1.0 : 1.0;
	float power = 1.0 - smoothstep(reach_px * 0.35, reach_px, distance_px);
	return side * power * sin(late * 6.5) * exp(-late * 1.5);
}

void fragment() {
	vec2 at = (floor(UV * view_px / block) + 0.5) * block;
	float strongest = 0.0;
	vec4 plant = vec4(0.0);
	for (int i = 0; i < plant_count; i++) {
		float own = grip(plants[i], at);
		if (own > strongest) {
			strongest = own;
			plant = plants[i];
		}
	}
	float shift = 0.0;
	if (strongest > 0.0) {
		float idle = sin(TIME * 0.9 + plant.x * 0.013 + at.y * 0.008) * idle_px;
		shift = strongest * (swing(plant) * amplitude_px + idle);
	} else if (at.y < surface_height) {
		shift = sin(at.y * 0.11 + TIME * 1.1) * 7.0 * (1.0 - at.y / surface_height);
	}
	float moved = round(shift / block) * block;
	COLOR = texture(screen, SCREEN_UV - vec2(moved / view_px.x, 0.0));
}
