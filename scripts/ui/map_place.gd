class_name MapPlace
extends Node2D
## One place on the map: a drawing under its own ink stain. The ink melts once the player has been there.
## The Here marker is where the little fish shows that the player is in this place now.

## Followed by the ID of a room. Set when the ink has melted in front of the player.
const CLEARED_FLAG := "map_cleared.%s"
const MELT_TIME := 2.2

## ID of the room that is drawn here.
@export var room_id: StringName
## After a visit to this room the place shows faintly through its ink. May be empty.
@export var hinted_by: StringName

@onready var _ink: Sprite2D = $Ink
@onready var _here: Marker2D = $Here


func _ready() -> void:
	_ink.visible = not GameState.has_flag(CLEARED_FLAG % room_id)
	_set_ink(&"hint", 1.0 if hinted_by and GameState.has_visited(hinted_by) else 0.0)


func can_clear() -> bool:
	return _ink.visible and GameState.has_visited(room_id)


func clear() -> void:
	GameState.set_flag(CLEARED_FLAG % room_id)
	var tween := create_tween()
	tween.tween_method(func(amount: float) -> void: _set_ink(&"melted", amount), 0.0, 1.0, MELT_TIME)
	await tween.finished
	_ink.hide()


func get_marker_position() -> Vector2:
	return position + _here.position


func _set_ink(parameter: StringName, value: float) -> void:
	(_ink.material as ShaderMaterial).set_shader_parameter(parameter, value)
