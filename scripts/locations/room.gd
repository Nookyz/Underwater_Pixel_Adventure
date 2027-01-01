class_name Room
extends Node2D
## A location. The player swims in on entry, then moves only to use something.
## After taking an item it returns to its usual place. Clicks on empty water do nothing.

## Forwarded from the objects in the room.
signal item_given(item: ItemData, from: Vector2)
signal items_paid(item: ItemData, count: int, to: Vector2)
signal item_suggested(item: ItemData)
## The player has used an object, with or without a held item.
signal object_used
## The hero has something to say: a key of localization/remarks.csv.
signal remark_made(key: String)
## Someone else says something in passing: a key of localization/remarks.csv.
signal speech_made(key: String, speaker: Node2D)
signal talk_started(talk: DialogueData, talker: Talker)
## Something in the room should be shown large.
signal view_requested(item: ItemData)
signal exit_used(target_room: String, target_entry: StringName)

## How long the hero looks at what it talks about.
const REMARK_GLANCE_TIME := 2.5

## Unique and permanent: saves and the map refer to it.
@export var id: StringName

## Name of the marker where the player appears. Set before the room enters the tree.
var entry := &"Entry"

## What the player has chosen in the inventory, or null.
var held_item: ItemData = null

var _target: Interactable = null
var _should_return := false

@onready var _player: Player = $Player
@onready var _start: Marker2D = $Start
## Optional.
@onready var _curious_fish := get_node_or_null(^"CuriousFish") as CuriousFish


func _ready() -> void:
	# A click goes only to the topmost object, not to a fish behind it as well.
	get_viewport().physics_object_picking_sort = true
	get_viewport().physics_object_picking_first_only = true
	for node in $Interactables.get_children():
		var interactable := node as Interactable
		if interactable:
			interactable.clicked.connect(_on_interactable_clicked)
			interactable.items_paid.connect(items_paid.emit)
			interactable.item_suggested.connect(item_suggested.emit)
			interactable.item_refused.connect(_player.refuse)
			interactable.item_given.connect(_on_item_given.bind(interactable))
		var talker := node as Talker
		if talker:
			talker.talk_started.connect(talk_started.emit.bind(talker))
			talker.talk_ended.connect(_swim_home)
		var place := node as BookPlace
		if place:
			place.card_shown.connect(view_requested.emit)
		var scenery := node as ReactingObject
		if scenery:
			scenery.player_startled.connect(_player.startle)
	for interactable: Interactable in find_children("*", "Interactable", true, false):
		interactable.looked_at.connect(_on_looked_at)
	if _curious_fish:
		_player.fell_asleep.connect(func() -> void: _curious_fish.gather(_player.position))
		_player.woke_up.connect(_curious_fish.scatter)
	add_child(GlanceHint.new($Interactables, _player))
	_player.puffed_up.connect(_on_player_puffed_up)
	_player.destination_neared.connect(_on_player_neared)
	_player.destination_reached.connect(_on_player_arrived)
	_player.object_touched.connect(_on_object_touched)
	_player.interact_finished.connect(_on_player_interact_finished)
	var start_point := get_node_or_null(NodePath(entry)) as Marker2D
	if start_point == null:
		push_error("%s has no entry %s" % [name, entry])
		start_point = _start
	_player.appear(start_point.position, start_point.scale.x)
	_swim_home()


func get_player() -> Player:
	return _player


## Connected in the scenes to those who speak in passing. [param speaker] is null when the hero says it.
func _on_said(key: String, speaker: Node2D) -> void:
	if speaker:
		speech_made.emit(key, speaker)
	else:
		remark_made.emit(key)


func _on_interactable_clicked(interactable: Interactable) -> void:
	if not interactable.needs_approach:
		_use(interactable)
		return
	if interactable == _target:
		return
	_target = interactable
	_should_return = false
	_player.swim_to(
		to_local(interactable.get_approach_point()),
		to_local(interactable.global_position),
		interactable.get_approach_size()
	)


func _on_looked_at(interactable: Interactable) -> void:
	var remark := interactable.tell_remark()
	if remark:
		# Not the position of the object: scenery has several things in one.
		_player.glance_at(get_global_mouse_position(), REMARK_GLANCE_TIME)
		remark_made.emit(remark)


## The room starts to fade while the player is still swimming out.
func _on_player_neared() -> void:
	var exit := _target as RoomExit
	if exit:
		exit_used.emit(exit.target_room, exit.target_entry)


func _on_player_arrived() -> void:
	if _target and not _target is RoomExit:
		_player.play_interact()


func _on_object_touched() -> void:
	if _target == null:
		return
	var target := _target
	_target = null
	_use(target)
	if target.sends_player_back:
		_should_return = true


## Everything in the group "feels_puff" answers with feel_puff(center, radius).
func _on_player_puffed_up(center: Vector2, radius: float) -> void:
	get_tree().call_group(&"feels_puff", &"feel_puff", center, radius)


func _use(interactable: Interactable) -> void:
	var comment := interactable.tell_remark() if held_item == null and interactable.needs_comment() else ""
	interactable.interact(held_item)
	if comment:
		remark_made.emit(comment)
	object_used.emit()


func _on_item_given(item: ItemData, from: Vector2, source: Interactable) -> void:
	item_given.emit(item, from)
	if source.needs_approach and not source is Talker:  # there the talk goes on
		_should_return = true


func _on_player_interact_finished() -> void:
	if _should_return:
		_should_return = false
		_swim_home()


## To the usual place, facing the middle of the room.
func _swim_home() -> void:
	_player.swim_to(_start.position, _start.position + Vector2.RIGHT * 100.0)
