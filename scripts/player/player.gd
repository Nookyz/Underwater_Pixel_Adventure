class_name Player
extends Node2D
## The protagonist. Swims to a requested point, turning first when needed.

## Emitted when the player reaches the requested point.
signal destination_reached

## Horizontal distance below which the player does not bother to turn around.
const TURN_DEAD_ZONE := 6.0
const ARRIVAL_DISTANCE := 1.0

@export var max_speed := 150.0
## Must stay above [member braking], or the player overshoots the destination.
@export var acceleration := 500.0
@export var braking := 220.0
## Share of the full speed allowed while the turn animation plays.
@export_range(0.0, 1.0) var turning_speed_share := 0.35

var _destination := Vector2.ZERO
var _velocity := Vector2.ZERO
var _is_swimming := false
var _is_turning := false

@onready var _sprite: AnimatedSprite2D = $Sprite


func _ready() -> void:
	_sprite.animation_finished.connect(_on_animation_finished)
	_sprite.play(&"idle")


func _physics_process(delta: float) -> void:
	if not _is_swimming:
		return
	_update_facing()
	_move(delta)


## Starts swimming to [param point], given in the parent's coordinates.
## Calling it again while swimming changes the destination.
func swim_to(point: Vector2) -> void:
	_destination = point
	_is_swimming = true


func _move(delta: float) -> void:
	var distance := position.distance_to(_destination)
	if distance <= ARRIVAL_DISTANCE:
		_arrive()
		return
	var speed_limit := max_speed * (turning_speed_share if _is_turning else 1.0)
	var speed := minf(speed_limit, sqrt(2.0 * braking * distance))
	var desired := position.direction_to(_destination) * speed
	_velocity = _velocity.move_toward(desired, acceleration * delta)
	position += _velocity * delta


func _arrive() -> void:
	position = _destination
	_velocity = Vector2.ZERO
	_is_swimming = false
	if not _is_turning:
		_sprite.play(&"idle")
	destination_reached.emit()


func _update_facing() -> void:
	if _is_turning:
		return
	var offset_x := _destination.x - position.x
	var faces_left := _sprite.flip_h
	if absf(offset_x) > TURN_DEAD_ZONE and (offset_x < 0.0) != faces_left:
		_is_turning = true
		_sprite.play(&"turn")
	elif _sprite.animation != &"swim":
		_sprite.play(&"swim")


func _on_animation_finished() -> void:
	if _sprite.animation != &"turn":
		return
	# The turn is drawn from the current side to the opposite one.
	_sprite.flip_h = not _sprite.flip_h
	_is_turning = false
	_sprite.play(&"swim" if _is_swimming else &"idle")
