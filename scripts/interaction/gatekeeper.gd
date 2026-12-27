class_name Gatekeeper
extends Interactable
## Blocks the way until the player chooses the wanted item and hands over enough of it, then steps
## aside to the "Aside" marker for good. Shows what it wants without words.

const WALK_SPEED := 130.0

@export var wanted_item: ItemData
@export var wanted_count := 3
## Unique flag that remembers the way is open.
@export var paid_flag: StringName

@onready var _sprite: AnimatedSprite2D = $Sprite
## Where the handed over items land. The animation `receive` shows them piling up there.
@onready var _bowl: Marker2D = $Bowl
@onready var _request: RequestBubble = $Request
@onready var _sound: AudioStreamPlayer = $Sound
@onready var _greeting: Timer = $Greeting
@onready var _aside: Vector2 = position + ($Aside as Marker2D).position


func _ready() -> void:
	super()
	_sprite.animation_finished.connect(_rest)
	_greeting.timeout.connect(_ask)
	_rest()
	if is_paid():
		position = _aside
		needs_approach = false
	else:
		_greeting.start()


func is_paid() -> bool:
	return GameState.has_flag(paid_flag)


func _interact() -> void:
	_greeting.stop()
	if is_paid():
		_be_happy()
	else:
		_ask()
		if GameState.get_items().count(wanted_item.id) >= wanted_count:
			item_suggested.emit(wanted_item)


func _use_item(held_item: ItemData) -> bool:
	if is_paid():
		return false
	if held_item.id != wanted_item.id:
		item_refused.emit()
		return false
	if GameState.get_items().count(wanted_item.id) < wanted_count:
		return false
	_greeting.stop()
	_accept()
	return true


func _ask() -> void:
	_sound.play()
	_sprite.play(&"ask")
	_request.popup(wanted_item, GameState.get_items().count(wanted_item.id), wanted_count)


func _accept() -> void:
	GameState.set_flag(paid_flag)
	needs_approach = false
	_request.hide()
	input_pickable = false
	_sprite.play(&"receive")
	items_paid.emit(wanted_item, wanted_count, _bowl.global_position)
	# `_rest` hears the same signal first; the next animation replaces it before it is drawn.
	await _sprite.animation_finished
	_be_happy()
	await _sprite.animation_finished
	_sprite.play(&"walk")
	var tween := create_tween()
	tween.tween_property(self, "position", _aside, position.distance_to(_aside) / WALK_SPEED)
	tween.tween_callback(_rest)
	tween.tween_callback(set_pickable.bind(true))


func _be_happy() -> void:
	_sound.play()
	_sprite.play(&"happy")


func _rest() -> void:
	_sprite.play(&"calm" if is_paid() else &"idle")


func _get_text_state() -> String:
	return "PAID" if is_paid() else ""
