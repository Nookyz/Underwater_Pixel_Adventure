class_name Swimmer
extends Node2D
## Animals crossing the room in the background, again and again with a pause between.
## Moves all its children together; each of them also bobs a little on its own.
## The art faces right and is turned around when the way leads left.

## A new crossing begins after a pause.
signal crossing_started

const BLOCK := 3.0  ## screen pixels per art pixel
const DART_SPEED_UP := 9.0
const DART_TIME := 1.1

@export var from_x := -100.0
@export var to_x := 2020.0
## Pixels per second.
@export var speed := 30.0
@export var pause_min := 1.0
@export var pause_max := 6.0
## How far up or down each crossing may differ from the first one.
@export var height_spread := 30.0
@export var bob := 6.0
@export var bob_period := 5.0
## Share of the way already done when the room opens.
@export_range(0.0, 1.0) var start_at := 0.0
## Seconds before the very first crossing.
@export var first_pause := 0.0

var _x := 0.0
var _time := 0.0
var _pause := 0.0
var _dart := 0.0  # 1 right after a scare, then fades to 0
var _child_origins: Array[Vector2] = []

@onready var _origin_y := position.y


## Turned here, before the children are ready: click areas read the final positions.
## Mirroring with a negative scale would break those areas.
func _enter_tree() -> void:
	if to_x > from_x:
		return
	for child: Node2D in get_children():
		child.position.x = -child.position.x
		var sprite := child as AnimatedSprite2D
		if sprite:
			sprite.flip_h = true


func _ready() -> void:
	_x = lerpf(from_x, to_x, start_at)
	_pause = first_pause
	position.x = _snap(_x)
	for child: Node2D in get_children():
		_child_origins.append(child.position)
		var sprite := child as AnimatedSprite2D
		if sprite:
			sprite.set_frame_and_progress(randi() % sprite.sprite_frames.get_frame_count(sprite.animation), 0.0)


func _process(delta: float) -> void:
	if _pause > 0.0:
		_pause -= delta
		if _pause <= 0.0:
			crossing_started.emit()
		return
	_time += delta
	_dart = move_toward(_dart, 0.0, delta / DART_TIME)
	_x = move_toward(_x, to_x, speed * (1.0 + DART_SPEED_UP * _dart * _dart) * delta)
	position.x = _snap(_x)
	for i in _child_origins.size():
		var child := get_child(i) as Node2D
		child.position.y = _child_origins[i].y + _snap(sin(_time / bob_period * TAU + i * 1.9) * bob)
	if is_equal_approx(_x, to_x):
		_start_over()


## Scared: rushes ahead for a moment.
func dart() -> void:
	_dart = 1.0


## The hero has puffed up: fish that are near rush away.
func feel_puff(center: Vector2, radius: float) -> void:
	for child: Node2D in get_children():
		if is_crossing() and child.global_position.distance_to(center) <= radius:
			dart()
			return


func is_crossing() -> bool:
	return _pause <= 0.0


func _start_over() -> void:
	_x = from_x
	_pause = randf_range(pause_min, pause_max)
	position = Vector2(_snap(_x), _snap(_origin_y + randf_range(-height_spread, height_spread)))


func _snap(value: float) -> float:
	return roundf(value / BLOCK) * BLOCK
