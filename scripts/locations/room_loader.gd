class_name RoomLoader
extends Node2D
## Holds the current room and changes it behind a short fade.

## Forwarded from the current room.
signal item_given(item: ItemData, from: Vector2)
signal items_paid(item: ItemData, count: int, to: Vector2)
signal item_suggested(item: ItemData)
signal object_used

@export var first_room: PackedScene

var _room: Room = null
var _held_item: ItemData = null

@onready var _fade: ScreenFade = $FadeLayer


func _ready() -> void:
	_enter(first_room, &"Entry")
	_fade.open()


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
	await _fade.close()
	var scene := load(target_room) as PackedScene
	if scene:
		_enter(scene, target_entry)
	else:
		push_error("Cannot load room: %s" % target_room)
	_fade.open()
