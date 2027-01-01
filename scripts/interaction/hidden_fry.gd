class_name HiddenFry
extends Interactable
## A fry in its hiding place. Now and then it peeks out for a moment; when the hero puffs up near it, it does so at once.
## The node stands where the fry is while it peeks. A click finds it, seen or not.
## Belongs in the group "feels_puff". Needs a collision shape.

signal found(color: StringName, from: Vector2)

const BLOCK := 3.0  ## screen pixels per art pixel
const PEEK_SPEED := 260.0
const GIGGLE := preload("res://assets/audio/fry_giggle.wav")
const PITCH_SPREAD := 0.12

## One of [constant FryGame.COLORS].
@export var color: StringName
## The fry is seen only in here. Empty: everywhere, something in front of it hides it.
@export var window: PackedVector2Array
## How far it is from here while it hides. Zero: a part of it always shows.
@export var rest_offset := Vector2.ZERO
@export var pause_min := 5.0
@export var pause_max := 10.0
@export var peek_time := 1.5
@export var faces_right := false
## Head up, tail down.
@export var is_upright := false
## Darker inside something.
@export var shade := Color.WHITE

var _fry := AnimatedSprite2D.new()
var _giggle := AudioStreamPlayer2D.new()
var _tween: Tween = null


func _ready() -> void:
	super()
	needs_approach = false
	add_to_group(&"hidden_fry")
	_add_fry()
	if FryGame.is_started() and not FryGame.is_found(color):
		hide_away()
	else:
		hide()
		input_pickable = false


## Takes its place; from now on it can be found.
func hide_away() -> void:
	show()
	input_pickable = true
	_fry.position = rest_offset
	_wait()


## Whether a hint may point here.
func can_be_found() -> bool:
	return visible


## See the group "feels_puff".
func feel_puff(center: Vector2, radius: float) -> void:
	if visible and global_position.distance_to(center) <= radius * ReactingObject.PUFF_REACH:
		_peek()


func _interact() -> void:
	disable()
	hide()
	remove_from_group(&"hidden_fry")
	_tween.kill()
	FryGame.set_found(color)
	found.emit(color, global_position)


## The cursor gives nothing away while the fry is out of sight.
func _get_cursor_shape() -> Input.CursorShape:
	return super() if _fry.position.is_zero_approx() else Input.CURSOR_ARROW


func _add_fry() -> void:
	_fry.sprite_frames = FryGame.load_frames(color)
	_fry.flip_h = faces_right
	_fry.rotation = PI / 2.0 if is_upright else 0.0
	_fry.modulate = shade
	_fry.play(&"idle")
	_giggle.stream = GIGGLE
	_giggle.volume_db = -12.0
	_giggle.max_distance = 4000.0
	add_child(_giggle)
	if window.is_empty():
		add_child(_fry)
		return
	var opening := Polygon2D.new()
	opening.polygon = window
	opening.clip_children = CanvasItem.CLIP_CHILDREN_ONLY
	add_child(opening)
	opening.add_child(_fry)


func _wait() -> void:
	_tween = create_tween()
	_tween.tween_interval(randf_range(pause_min, pause_max))
	_tween.tween_callback(_peek)


func _peek() -> void:
	_giggle.pitch_scale = randf_range(1.0 - PITCH_SPREAD, 1.0 + PITCH_SPREAD)
	_giggle.play()
	_fry.frame = 0  # it does not blink just now
	_tween.kill()
	_tween = create_tween()
	var time := rest_offset.length() / PEEK_SPEED
	if time > 0.0:
		_tween.tween_method(_move, _fry.position, Vector2.ZERO, time)
		_tween.tween_callback(_refresh_cursor)
		_tween.tween_interval(peek_time)
		_tween.tween_method(_move, Vector2.ZERO, rest_offset, time * 0.6)
		_tween.tween_callback(_refresh_cursor)
	_tween.tween_callback(_wait)


func _move(point: Vector2) -> void:
	_fry.position = point.snappedf(BLOCK)


func _refresh_cursor() -> void:
	if _hovered_object == self:
		_update_cursor(true)
