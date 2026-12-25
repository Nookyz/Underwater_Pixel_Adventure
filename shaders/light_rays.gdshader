shader_type canvas_item;
render_mode blend_add;
// Slanted sun shafts of mixed width with a soft glow under the surface.
// Use on a ColorRect.

uniform vec2 size_px = vec2(1920.0, 1080.0);
uniform vec4 ray_color : source_color = vec4(0.70, 1.0, 0.92, 1.0);
uniform float strength = 0.20;
uniform float glow = 0.0;
uniform float reach = 0.85;
uniform float center_x = 0.66; // where daylight enters, share of the width
uniform float half_width = 0.30;
const float BLOCK = 3.0; // screen pixels per art pixel
const float STEPS = 7.0;
const float PATTERN = 1.5; // the shafts are tuned for a 1280 px wide view

void fragment() {
	vec2 p = floor(UV * size_px / BLOCK) * BLOCK / PATTERN;
	float x = p.x + p.y * 0.42;
	float rays = sin(x * 0.0105 + 1.2 + TIME * 0.11);
	rays += 0.70 * sin(x * 0.0235 - 2.4 - TIME * 0.16);
	rays += 0.45 * sin(x * 0.052 + 3.6 + TIME * 0.21);
	rays += 0.20 * sin(x * 0.13 - TIME * 0.33);
	float depth = UV.y;
	float fade = pow(clamp(1.0 - depth / reach, 0.0, 1.0), 0.8);
	float level = clamp((rays - 0.15) / 1.7, 0.0, 1.0) * fade;
	float axis = center_x - UV.y * 0.20;
	level *= 1.0 - smoothstep(0.4, 1.0, abs(UV.x - axis) / half_width);
	level = floor(level * STEPS + 0.5) / STEPS;
	float haze = glow * pow(1.0 - depth, 3.0);
	COLOR = vec4(ray_color.rgb * (level * strength + haze), 1.0);
}
