class_name PlayerMouth
extends Sprite2D
## Moves the hero's mouth while it speaks. Lies over the idle and swim animations, like the eyes:
## rows of a sheet are the half open and the open mouth, columns the frames of the animation.

const CLOSED := -1
const HALF := 0
const OPEN := 1
## What the mouth does from one syllable to the next.
const SHAPES: Array[int] = [OPEN, HALF, OPEN, CLOSED, HALF, OPEN, HALF, CLOSED]
## Closes when no syllable follows for so long.
const SYLLABLE_TIME := 0.14
const SHAPE_COUNT := 2

## Overlay for each animation in which the hero can speak.
@export var sheets: Dictionary[StringName, Texture2D]
## Where the mouth is in the frame, seen from its center and facing right.
@export var mouth_center := Vector2(60, 18)

var _syllable := 0
var _time_left := 0.0

@onready var _body: AnimatedSprite2D = $"../Sprite"


func _process(delta: float) -> void:
	_time_left -= delta
	var shape := SHAPES[_syllable % SHAPES.size()] if _time_left > 0.0 else CLOSED
	visible = shape != CLOSED and sheets.has(_body.animation)
	if not visible:
		return
	texture = sheets[_body.animation]
	hframes = _body.sprite_frames.get_frame_count(_body.animation)
	vframes = SHAPE_COUNT
	flip_h = _body.flip_h
	offset = Vector2(-mouth_center.x if flip_h else mouth_center.x, mouth_center.y)
	frame_coords = Vector2i(_body.frame, shape)


func say_syllable() -> void:
	_syllable += 1
	_time_left = SYLLABLE_TIME
