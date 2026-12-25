class_name Room
extends Node2D
## A location. The player swims in on entry, then moves only to use something.
## After taking an item it returns to its usual place. Clicks on empty water do nothing.

## Forwarded from the objects in the room.
signal item_given(item: ItemData, from: Vector2)

var _target: Interactable = null
var _should_return := false

@onready var _player: Player = $Player
@onready var _entry: Marker2D = $Entry
@onready var _start: Marker2D = $Start


func _ready() -> void:
	for node in $Interactables.get_children():
		var interactable := node as Interactable
		if interactable:
			interactable.clicked.connect(_on_interactable_clicked)
			interactable.item_given.connect(_on_item_given.bind(interactable))
	_player.destination_reached.connect(_on_player_arrived)
	_player.object_touched.connect(_on_object_touched)
	_player.interact_finished.connect(_on_player_interact_finished)
	_player.position = _entry.position
	_swim_home()


func _on_interactable_clicked(interactable: Interactable) -> void:
	if not interactable.needs_approach:
		interactable.interact()
		return
	if interactable == _target:
		return
	_target = interactable
	_should_return = false
	_player.swim_to(
		to_local(interactable.get_approach_point()), to_local(interactable.global_position)
	)


func _on_player_arrived() -> void:
	if _target:
		_player.play_interact()


func _on_object_touched() -> void:
	if _target == null:
		return
	var target := _target
	_target = null
	target.interact()


func _on_item_given(item: ItemData, from: Vector2, source: Interactable) -> void:
	item_given.emit(item, from)
	if source.needs_approach:
		_should_return = true


func _on_player_interact_finished() -> void:
	if _should_return:
		_should_return = false
		_swim_home()


## To the usual place, facing the middle of the room.
func _swim_home() -> void:
	_player.swim_to(_start.position, _start.position + Vector2.RIGHT * 100.0)
