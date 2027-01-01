class_name Teacher
extends Talker
## The teacher waits for the bell. While the player carries its clapper he sends them to the bell,
## when it has rung he calls them and gives his item in a talk. Every ring startles him.

const STARTLED_TIME := 2.0

@export var clapper_item: ItemData
## The flag of the bell: its clapper is back.
@export var bell_flag: StringName
## The talk while the player carries the clapper.
@export var clapper_talk: DialogueData
## The talk after the first ring, in which he gives his item.
@export var ring_talk: DialogueData
## All talks after that.
@export var break_talk: DialogueData

var _is_startled := false


## The bell comes first, the item only after it.
func can_be_found() -> bool:
	if _can_bell_ring():
		return not is_item_taken()
	return not _is_first_talk_over() and not _has_clapper()


func end_talk() -> void:
	super()
	if _has_clapper():
		item_suggested.emit(clapper_item)


## Nods off, until [method startle] or a talk.
func doze() -> void:
	if _sprite.animation == &"idle":
		_change_to(&"sleepy")


## Starts up. Connected to the bell in the scene.
func startle() -> void:
	if _is_startled or _sprite.animation not in [&"idle", &"sleepy"]:
		return
	_is_startled = true
	_change_to(&"surprised")
	await get_tree().create_timer(STARTLED_TIME).timeout
	if not _is_startled:
		return  # a talk has begun
	_is_startled = false
	_change_to(&"idle")


## The player comes as if called. Connected to the break in the scene, after the fry have hidden.
func call_player() -> void:
	if not is_item_taken() and _sprite.animation == &"idle":
		clicked.emit(self)


func _interact() -> void:
	_is_startled = false
	if _can_bell_ring():
		talk_started.emit(break_talk if is_item_taken() else ring_talk)
	elif _has_clapper():
		talk_started.emit(clapper_talk)
	else:
		super()


func _can_bell_ring() -> bool:
	return GameState.has_flag(bell_flag)


func _has_clapper() -> bool:
	return clapper_item.id in GameState.get_items()
