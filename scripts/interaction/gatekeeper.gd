class_name Gatekeeper
extends Interactable
## Blocks the way until the player has handed over enough of the wanted item, all at once or bit by
## bit, then steps aside to the "Aside" marker for good. Shows without words what it still wants.

const WALK_SPEED := 130.0
## Remembers a part of the payment: the paid flag and how many items were received.
const PART_FLAG := "%s_%d"

@export var wanted_item: ItemData
@export var wanted_count := 3
## Unique flag that remembers the way is open.
@export var paid_flag: StringName

@onready var _sprite: AnimatedSprite2D = $Sprite
@onready var _pile: AnimatedSprite2D = $Sprite/Pile
## Where the handed over items land. The animation `receive` shows them piling up there.
@onready var _bowl: Marker2D = $Bowl
@onready var _request: RequestBubble = $Request
@onready var _sound: AudioStreamPlayer = $Sound
@onready var _greeting: Timer = $Greeting
@onready var _aside: Vector2 = position + ($Aside as Marker2D).position


func _ready() -> void:
	super()
	_sprite.animation_finished.connect(_rest)
	_sprite.animation_changed.connect(_update_pile)
	_sprite.frame_changed.connect(_update_pile)
	_greeting.timeout.connect(_ask)
	_rest()
	_update_pile()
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
		if wanted_item.id in GameState.get_items():
			item_suggested.emit(wanted_item)


func _use_item(held_item: ItemData) -> bool:
	if is_paid():
		return false
	if held_item.id != wanted_item.id:
		item_refused.emit()
		return false
	_greeting.stop()
	_accept(mini(GameState.get_items().count(wanted_item.id), wanted_count - _count_received()))
	return true


func _ask() -> void:
	_sound.play()
	_sprite.play(&"ask")
	_request.popup(wanted_item, GameState.get_items().count(wanted_item.id), wanted_count - _count_received())


func _accept(count: int) -> void:
	var before := _count_received()
	var after := before + count
	GameState.set_flag(paid_flag if after == wanted_count else StringName(PART_FLAG % [paid_flag, after]))
	_request.hide()
	input_pickable = false
	_sprite.play(&"receive_%d_%d" % [before, after])
	items_paid.emit(wanted_item, count, _bowl.global_position)
	# `_rest` hears the same signal first; the next animation replaces it before it is drawn.
	await _sprite.animation_finished
	if is_paid():
		_step_aside()
	else:
		input_pickable = true
		_ask()


func _step_aside() -> void:
	needs_approach = false
	_be_happy()
	await _sprite.animation_finished
	_sprite.play(&"walk")
	var tween := create_tween()
	tween.tween_property(self, "position", _aside, position.distance_to(_aside) / WALK_SPEED)
	tween.tween_callback(_rest)
	tween.tween_callback(set_pickable.bind(true))


## How many of the wanted items it already holds.
func _count_received() -> int:
	if is_paid():
		return wanted_count
	for count in range(wanted_count - 1, 0, -1):
		if GameState.has_flag(PART_FLAG % [paid_flag, count]):
			return count
	return 0


## Keeps the items in the bowl in step with the body. Other animations have them drawn in.
func _update_pile() -> void:
	var animation := StringName("%s_%d" % [_sprite.animation, _count_received()])
	_pile.visible = _pile.sprite_frames.has_animation(animation)
	if _pile.visible:
		_pile.animation = animation
		_pile.frame = _sprite.frame


func _be_happy() -> void:
	_sound.play()
	_sprite.play(&"happy")


func _rest() -> void:
	_sprite.play(&"calm" if is_paid() else &"idle")


func _get_text_state() -> String:
	if is_paid():
		return "PAID"
	return "PART" if _count_received() > 0 else ""
