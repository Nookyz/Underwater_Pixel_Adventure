shader_type canvas_item;
render_mode unshaded;
// Moves the water surface painted at the top of a background, seen from below: it heaves a little in
// whole art pixels, and faint light runs along the waves. Rocks and plants of the picture stay still.
// Use on a ColorRect at the top left of the view, right above the background; its lower edge is where the
// surface fades out. It takes the background from its file: reading the screen here would spoil wave_sway.

uniform sampler2D background : source_color, repeat_disable, filter_nearest;
uniform vec2 margin_px = vec2(48.0, 24.0); // of the background around the view
uniform vec2 size_px = vec2(1920.0, 210.0);
uniform vec2 heave_px = vec2(9.0, 4.0); // how far the picture moves, across and up
uniform float speed = 1.0;
uniform float light = 0.10;
uniform float darkest = 0.32; // brightness of the darkest water; whatever is darker stays still
uniform bool golden = false; // water with sunset light in it is told by its brightness alone
uniform float block = 3.0; // screen pixels per art pixel
const float STEPS = 4.0;

float blueness(vec2 place) {
	vec3 color = texture(background, place).rgb;
	return color.b - color.g;
}

// Not water: the dark rocks, the green plants and the threads that hang one art pixel wide.
bool is_water(vec2 place) {
	vec3 color = texture(background, place).rgb;
	vec2 next = vec2(block / float(textureSize(background, 0).x), 0.0);
	float beside = min(blueness(place - next), blueness(place + next));
	bool thread = blueness(place) + 0.028 < beside;
	bool bright = dot(color, vec3(0.3, 0.6, 0.1)) > darkest;
	return bright && (golden || (color.b > color.g * 0.95 && !thread));
}

void fragment() {
	vec2 at = floor(UV * size_px / block) * block;
	float away = at.y / size_px.y; // 0 above the viewer, 1 in the distance
	float strength = 1.0 - smoothstep(0.55, 1.0, away);
	float rows = 9.0 * log(1.0 + 3.0 * away); // waves lie closer together in the distance
	float time = TIME * speed;

	float across = sin(rows * 1.9 - time * 0.9 + at.x * 0.006) + 0.6 * sin(rows * 3.7 - time * 1.3 - at.x * 0.011);
	float up = sin(rows * 1.3 - time * 0.8 + at.x * 0.013) + 0.5 * sin(at.x * 0.027 + time * 0.6);
	vec2 shift = round(vec2(across, up) / 1.6 * heave_px * strength / block) * block;

	vec2 texel = 1.0 / vec2(textureSize(background, 0));
	vec2 place = (at + margin_px + 0.5 * block) * texel;
	vec3 still = texture(background, place).rgb;
	vec2 source = place + shift * texel;
	if (is_water(place)) {
		COLOR.rgb = is_water(source) ? texture(background, source).rgb : still;
		float crest = sin(rows * 4.6 - time * 1.1 + 1.6 * sin(at.x * 0.012 + time * 0.25)) * sin(at.x * 0.021 - rows * 1.7 + time * 0.35);
		float glint = floor(smoothstep(0.35, 1.0, crest) * STEPS + 0.5) / STEPS;
		COLOR.rgb += vec3(0.75, 1.0, 0.95) * glint * strength * light;
	} else {
		COLOR.rgb = still;
	}
	COLOR.a = 1.0;
}
