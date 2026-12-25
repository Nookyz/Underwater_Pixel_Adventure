shader_type canvas_item;
render_mode blend_add;
// Slanted sun shafts in a few flat brightness steps. Use on a ColorRect.

uniform vec2 size_px = vec2(640.0, 360.0);
uniform vec4 ray_color : source_color = vec4(0.72, 1.0, 0.88, 1.0);
uniform float strength = 0.14;
uniform float reach = 0.85;
const float STEPS = 4.0;

void fragment() {
	vec2 p = floor(UV * size_px);
	float x = p.x + p.y * 0.42;
	float rays = sin(x * 0.021 + TIME * 0.17) + sin(x * 0.047 - TIME * 0.23) * 0.7 + sin(x * 0.093 + TIME * 0.31) * 0.35;
	float fade = clamp(1.0 - p.y / (size_px.y * reach), 0.0, 1.0);
	float level = floor(smoothstep(0.25, 1.9, rays) * fade * STEPS + 0.5) / STEPS;
	COLOR = vec4(ray_color.rgb * level * strength, 1.0);
}
