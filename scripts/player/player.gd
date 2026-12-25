class_name Player
extends Node2D
## The protagonist. Swims to a requested point, turning first when needed.

## Emitted when the player has reached the requested point and faces the right way.
signal destination_reached
## Emitted at the moment the player touches an object, see [method play_interact].
signal object_touched
## Emitted when the dart at the object has played to the end.
signal interact_finished

## Horizontal distance below which the player does not bother to turn around.
const TURN_DEAD_ZONE := 18.0
const ARRIVAL_DISTANCE := 3.0
## Frame of the interact animation where the touch happens.
const TOUCH_FRAME := 2

@export var max_speed := 450.0
## Must stay above [member braking], or the player overshoots the destination.
@export var acceleration := 1500.0
@export var braking := 660.0
## Share of the full speed allowed while the turn animation plays.
@export_range(0.0, 1.0) var turning_speed_share := 0.35

var _destination := Vector2.ZERO
var _look_at := Vector2.ZERO
var _velocity := Vector2.ZERO
var _is_swimming := false
var _is_turning := false

@onready var _sprite: AnimatedSprite2D = $Sprite


func _ready() -> void:
	_sprite.animation_finished.connect(_on_animation_finished)
	_sprite.frame_changed.connect(_on_frame_changed)
	_sprite.play(&"idle")


func _physics_process(delta: float) -> void:
	if not _is_swimming:
		return
	if position.distance_to(_destination) > ARRIVAL_DISTANCE:
		_turn_toward(_destination)
		_move(delta)
		return
	position = _destination
	_velocity = Vector2.ZERO
	_turn_toward(_look_at)
	if not _is_turning:
		_arrive()


## Starts swimming to [param point], given in the parent's coordinates, and
## faces [param look_at] on arrival. Calling it again changes the destination.
func swim_to(point: Vector2, look_at := point) -> void:
	_destination = point
	_look_at = look_at
	_is_swimming = true


## Darts at the object in front. Swimming away cancels it.
func play_interact() -> void:
	_sprite.play(&"interact")


func _move(delta: float) -> void:
	var speed_limit := max_speed * (turning_speed_share if _is_turning else 1.0)
	var distance := position.distance_to(_destination)
	var speed := minf(speed_limit, sqrt(2.0 * braking * distance))
	var desired := position.direction_to(_destination) * speed
	_velocity = _velocity.move_toward(desired, acceleration * delta)
	position += _velocity * delta


func _arrive() -> void:
	_is_swimming = false
	_sprite.play(&"idle")
	destination_reached.emit()


func _turn_toward(point: Vector2) -> void:
	if _is_turning:
		return
	var offset_x := point.x - position.x
	var faces_left := _sprite.flip_h
	if absf(offset_x) > TURN_DEAD_ZONE and (offset_x < 0.0) != faces_left:
		_is_turning = true
		_sprite.play(&"turn")
	elif _sprite.animation != &"swim":
		_sprite.play(&"swim")


func _on_animation_finished() -> void:
	if _sprite.animation == &"interact":
		_sprite.play(&"idle")
		interact_finished.emit()
		return
	if _sprite.animation != &"turn":
		return
	# The turn is drawn from the current side to the opposite one.
	_sprite.flip_h = not _sprite.flip_h
	_is_turning = false
	_sprite.play(&"swim")


func _on_frame_changed() -> void:
	if _sprite.animation == &"interact" and _sprite.frame == TOUCH_FRAME:
		object_touched.emit()
