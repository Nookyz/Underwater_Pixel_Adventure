shader_type canvas_item;
// Darkens the corners a little to pull the eye to the center.

uniform float strength = 0.34;
uniform vec4 tint : source_color = vec4(0.02, 0.10, 0.22, 1.0);

void fragment() {
	vec2 p = (UV - 0.5) / vec2(0.66, 0.78);
	COLOR = vec4(tint.rgb, clamp(dot(p, p) - 0.12, 0.0, 1.0) * strength);
}
