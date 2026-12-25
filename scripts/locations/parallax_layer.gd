class_name CursorParallaxLayer
extends Sprite2D
## Shifts slightly with the cursor to suggest depth while the camera stays fixed.

const SMOOTHING := 4.0

## Shift in pixels when the cursor is at the edge of the screen.
## Positive for layers behind the playable one, negative for layers in front.
@export var max_shift := Vector2.ZERO

var _shift := Vector2.ZERO

@onready var _origin := position


func _process(delta: float) -> void:
	var half := get_viewport_rect().size / 2.0
	var cursor := (get_viewport().get_mouse_position() - half) / half
	var target := cursor.clamp(-Vector2.ONE, Vector2.ONE) * max_shift
	_shift = _shift.lerp(target, 1.0 - exp(-SMOOTHING * delta))
	position = _origin + _shift.round()
