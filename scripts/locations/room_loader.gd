class_name RoomLoader
extends Node2D
## Holds the current room and changes it behind a short fade.

## Forwarded from the current room.
signal item_given(item: ItemData, from: Vector2)
signal items_paid(item: ItemData, count: int, to: Vector2)
signal item_suggested(item: ItemData)
signal object_used
signal remark_made(key: String)
signal speech_made(key: String, speaker: Node2D)
signal talk_started(talk: DialogueData, talker: Talker)
signal view_requested(item: ItemData)
## The player leaves the room, it starts to fade.
signal room_left

## The folder and the scene of a room have the name of its ID.
const ROOM_PATH := "res://scenes/locations/%s/%s.tscn"

@export var first_room: PackedScene

var _room: Room = null
var _held_item: ItemData = null

@onready var _fade: ScreenFade = $FadeLayer


func _ready() -> void:
	_enter(_get_saved_room(), &"Entry")
	_fade.open()


## The item chosen in the inventory goes along to the next room. Null when nothing is chosen.
func hold_item(item: ItemData) -> void:
	_held_item = item
	_room.held_item = item


func get_player() -> Player:
	return _room.get_player()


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
	_room.remark_made.connect(remark_made.emit)
	_room.speech_made.connect(speech_made.emit)
	_room.talk_started.connect(talk_started.emit)
	_room.view_requested.connect(view_requested.emit)
	_room.exit_used.connect(_on_exit_used)
	add_child(_room)
	GameState.enter_room(_room.id)


## The room where the player stopped last time, or the first one.
func _get_saved_room() -> PackedScene:
	if GameState.current_room == &"":
		return first_room
	var path := ROOM_PATH % [GameState.current_room, GameState.current_room]
	if ResourceLoader.exists(path):
		return load(path) as PackedScene
	push_error("The saved room does not exist: %s" % path)
	return first_room


func _on_exit_used(target_room: String, target_entry: StringName) -> void:
	room_left.emit()
	await _fade.close()
	var scene := load(target_room) as PackedScene
	if scene:
		_enter(scene, target_entry)
	else:
		push_error("Cannot load room: %s" % target_room)
	_fade.open()
