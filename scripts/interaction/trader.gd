class_name Trader
extends Talker
## A character who gives its item for another one: the player hands that over, by an answer in a talk or from
## the inventory, the character does something with it before their eyes, and then gives its own in a talk.

@export var wanted_item: ItemData
## Unique flag that remembers the character has the wanted item.
@export var paid_flag: StringName
## What the character does with the wanted item, from its arrival on. Not a loop.
@export var receive_animation: StringName
## The talk while the player carries the wanted item. A line that gives the item seals the trade.
@export var trade_talk: DialogueData
## The talk right after receiving, in which it gives its item.
@export var thanks_talk: DialogueData
## All talks after that.
@export var paid_talk: DialogueData

var _is_trade_sealed := false

## Where the wanted item arrives.
@onready var _item_spot: Marker2D = $ItemSpot


func _ready() -> void:
	super()
	_show_payment()


func is_paid() -> bool:
	return GameState.has_flag(paid_flag)


## Without the wanted item there is nothing to get here yet.
func can_be_found() -> bool:
	return super() and (is_paid() or _can_trade())


## The wanted item was found before the talk: now the player knows whom it is for.
func end_talk() -> void:
	if _is_trade_sealed:
		_is_trade_sealed = false
		_receive()  # the player stays and watches
		return
	super()
	if _can_trade():
		item_suggested.emit(wanted_item)


## The item is given only after the character has received the wanted one.
func hand_over_item() -> void:
	if is_paid():
		super()
	else:
		_is_trade_sealed = _can_trade()


func _interact() -> void:
	if is_paid():
		talk_started.emit(paid_talk if is_item_taken() else thanks_talk)
	elif _can_trade() and _is_first_talk_over():
		talk_started.emit(trade_talk)
	else:
		super()


func _use_item(held_item: ItemData) -> bool:
	if is_paid():
		return false
	if held_item.id != wanted_item.id:
		item_refused.emit()
		return false
	_receive()
	return true


## The flag is set first: whoever leaves in the middle finds the trade done and gets the item later.
func _receive() -> void:
	GameState.set_flag(paid_flag)
	input_pickable = false
	items_paid.emit(wanted_item, 1, _item_spot.global_position)
	_sprite.play(receive_animation)
	await _sprite.animation_finished
	_show_payment()
	_sprite.play(&"idle")
	input_pickable = true
	talk_started.emit(thanks_talk)


func _can_trade() -> bool:
	return not is_paid() and wanted_item.id in GameState.get_items()


## Override to show whether the character already has the wanted item.
func _show_payment() -> void:
	pass
