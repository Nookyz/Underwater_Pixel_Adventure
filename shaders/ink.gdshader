shader_type canvas_item;
// Ink stain that melts away in ragged art pixels. The drawing below can show through as a faint shape.

uniform sampler2D drawing : filter_nearest; // same size as the stain
uniform float hint : hint_range(0.0, 1.0) = 0.0;
uniform float melted : hint_range(0.0, 1.0) = 0.0;
uniform vec3 shape_color : source_color = vec3(0.40, 0.32, 0.72);
uniform vec3 rim_color : source_color = vec3(0.45, 0.36, 0.78);
const float BLOCK = 3.0; // screen pixels per art pixel
const float RIM = 0.07;

float hash(vec2 p) {
	return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453);
}

float smooth_noise(vec2 p) {
	vec2 i = floor(p);
	vec2 f = smoothstep(0.0, 1.0, fract(p));
	return mix(
		mix(hash(i), hash(i + vec2(1, 0)), f.x),
		mix(hash(i + vec2(0, 1)), hash(i + vec2(1, 1)), f.x), f.y);
}

void fragment() {
	vec2 cell = floor(UV / TEXTURE_PIXEL_SIZE / BLOCK);
	float order = smooth_noise(cell / 15.0) * 0.6 + smooth_noise(cell / 5.0) * 0.28 + hash(cell) * 0.12;
	float left = order - melted * (1.0 + RIM) + RIM;
	vec4 ink = texture(TEXTURE, UV);
	ink.rgb = mix(ink.rgb, shape_color, texture(drawing, UV).a * hint * 0.42);
	ink.rgb = mix(ink.rgb, rim_color, step(left, RIM) * step(0.001, melted));
	ink.a *= step(0.0, left);
	COLOR = ink;
}
