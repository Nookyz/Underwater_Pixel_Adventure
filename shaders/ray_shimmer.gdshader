shader_type canvas_item;
render_mode blend_add;
// Lets sun shafts painted in a background shimmer: faint light in a fan from one point.
// Use on a ColorRect.

uniform vec2 size_px = vec2(1920.0, 1080.0);
uniform vec2 source_px = vec2(1271.0, -115.0); // where the painted shafts meet
uniform vec4 ray_color : source_color = vec4(0.55, 1.0, 0.95, 1.0);
uniform float strength = 0.13;
uniform float reach_px = 860.0;
uniform float half_angle = 0.75; // radians
uniform float density = 1.0; // more shafts for a source far above the view
uniform float block = 3.0; // screen pixels per art pixel
const float STEPS = 6.0;

void fragment() {
	vec2 p = floor(UV * size_px / block) * block - source_px;
	float angle = atan(p.x, p.y);
	float rays = sin(angle * 21.0 * density + TIME * 0.23) + 0.7 * sin(angle * 37.0 * density - TIME * 0.31);
	rays += 0.4 * sin(angle * 71.0 * density + TIME * 0.42);
	float level = clamp(rays / 1.8, 0.0, 1.0);
	level *= 1.0 - smoothstep(0.35, 1.0, length(p) / reach_px);
	level *= 1.0 - smoothstep(0.6, 1.0, abs(angle) / half_angle);
	level = floor(level * STEPS + 0.5) / STEPS;
	COLOR = vec4(ray_color.rgb * level * strength, 1.0);
}
