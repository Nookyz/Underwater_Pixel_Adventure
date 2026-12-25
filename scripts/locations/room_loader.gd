class_name RoomLoader
extends Node2D
## Holds the current room and changes it behind a short fade.

## Forwarded from the current room.
signal item_given(item: ItemData, from: Vector2)
signal items_paid(item: ItemData, count: int, to: Vector2)

const FADE_TIME := 0.55

@export var first_room: PackedScene

var _room: Room = null

@onready var _fade: ColorRect = $FadeLayer/Fade


func _ready() -> void:
	_fade.hide()
	_enter(first_room, &"Entry")


func _enter(scene: PackedScene, entry: StringName) -> void:
	if _room:
		remove_child(_room)
		_room.queue_free()
	_room = scene.instantiate()
	_room.entry = entry
	_room.item_given.connect(item_given.emit)
	_room.items_paid.connect(items_paid.emit)
	_room.exit_used.connect(_on_exit_used)
	add_child(_room)


func _on_exit_used(target_room: String, target_entry: StringName) -> void:
	# While visible, the fade also keeps clicks away from both rooms.
	_fade.show()
	await _fade_between(0.0, 1.0)
	var scene := load(target_room) as PackedScene
	if scene:
		_enter(scene, target_entry)
	else:
		push_error("Cannot load room: %s" % target_room)
	await _fade_between(1.0, 0.0)
	_fade.hide()


func _fade_between(from: float, to: float) -> void:
	var fade_material := _fade.material as ShaderMaterial
	var set_amount := func(amount: float) -> void:
		fade_material.set_shader_parameter(&"amount", amount)
	var tween := create_tween()
	tween.tween_method(set_amount, from, to, FADE_TIME)
	await tween.finished
