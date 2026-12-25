class_name Sparkle
extends Sprite2D
## Twinkles at each of the given points in turn, to draw attention to an item.

const FRAME_TIME := 0.08

@export var frames: Array[Texture2D]
@export var points: PackedVector2Array = [Vector2.ZERO]
@export var interval := 1.2

var _time := 0.0


func _process(delta: float) -> void:
	_time += delta
	var frame := int(fmod(_time, interval) / FRAME_TIME)
	texture = frames[frame] if frame < frames.size() else null
	position = points[int(_time / interval) % points.size()]
