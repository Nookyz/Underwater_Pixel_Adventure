class_name RoomLoader
extends Node2D
## Holds the current room and changes it behind a short fade. Ambient sounds fade along.

## Forwarded from the current room.
signal item_given(item: ItemData, from: Vector2)
signal items_paid(item: ItemData, count: int, to: Vector2)
signal item_suggested(item: ItemData)
signal object_used

const FADE_TIME := 0.55
const AMBIENCE_START_TIME := 2.5
const AMBIENCE_BUS := &"Ambience"

@export var first_room: PackedScene

var _room: Room = null
var _held_item: ItemData = null

@onready var _fade: ColorRect = $FadeLayer/Fade


func _ready() -> void:
	_fade.hide()
	_enter(first_room, &"Entry")
	create_tween().tween_method(_set_ambience, 0.0, 1.0, AMBIENCE_START_TIME)


## The item chosen in the inventory goes along to the next room. Null when nothing is chosen.
func hold_item(item: ItemData) -> void:
	_held_item = item
	_room.held_item = item


func _enter(scene: PackedScene, entry: StringName) -> void:
	if _room:
		remove_child(_room)
		_room.queue_free()
	_room = scene.instantiate()
	_room.entry = entry
	_room.held_item = _held_item
	_room.item_given.connect(item_given.emit)
	_room.items_paid.connect(items_paid.emit)
	_room.item_suggested.connect(item_suggested.emit)
	_room.object_used.connect(object_used.emit)
	_room.exit_used.connect(_on_exit_used)
	add_child(_room)
	GameState.enter_room(_room.id)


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
		_set_ambience(1.0 - amount)
	var tween := create_tween()
	tween.tween_method(set_amount, from, to, FADE_TIME)
	await tween.finished


func _set_ambience(level: float) -> void:
	AudioServer.set_bus_volume_linear(AudioServer.get_bus_index(AMBIENCE_BUS), level)
