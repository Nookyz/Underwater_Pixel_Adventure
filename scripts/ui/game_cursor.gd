class_name GameCursor
extends Node2D
## Pixel-art system cursor, enlarged to match the game's pixels, with a small
## puff of bubbles on every click.

## Pixel of the picture that points at things.
const HOT_SPOT := Vector2(3, 3)

@export var default_texture: Texture2D
@export var active_texture: Texture2D

var _factor := 0.0

@onready var _bubbles: GPUParticles2D = $Bubbles


func _ready() -> void:
	get_window().size_changed.connect(_update_scale)
	_update_scale()


func _input(event: InputEvent) -> void:
	var click := event as InputEventMouseButton
	if click and click.pressed and click.button_index == MOUSE_BUTTON_LEFT:
		_bubbles.position = make_input_local(click).position
		_bubbles.restart()


func _update_scale() -> void:
	var window := get_window()
	var base := window.content_scale_size
	var ratio := Vector2(window.size) / Vector2(base)
	var factor := maxf(minf(ratio.x, ratio.y), 0.5)
	if is_equal_approx(factor, _factor):
		return
	_factor = factor
	_set_shape(default_texture, Input.CURSOR_ARROW)
	_set_shape(active_texture, Input.CURSOR_POINTING_HAND)


func _set_shape(texture: Texture2D, shape: Input.CursorShape) -> void:
	var image := texture.get_image()
	var side := Vector2i(Vector2(image.get_size()) * _factor)
	var is_whole := is_equal_approx(_factor, roundf(_factor))
	var filter := Image.INTERPOLATE_NEAREST if is_whole else Image.INTERPOLATE_BILINEAR
	image.resize(side.x, side.y, filter)
	Input.set_custom_mouse_cursor(
		ImageTexture.create_from_image(image), shape, HOT_SPOT * _factor
	)
