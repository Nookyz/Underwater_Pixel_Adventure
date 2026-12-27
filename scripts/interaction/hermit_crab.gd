class_name HermitCrab
extends Talker
## The hermit crab of the street. It trades its jewel for a new shell: the player hands the shell over,
## the crab moves out of its can before their eyes, and then it gives the jewel away in a talk.

## From the arrival of the shell to the moment the jewel lies on the sand.
const MOVE := &"move"
## Frames of [constant MOVE] in which something can be heard.
const LANDING_FRAME := 24
const POP_FRAME := 38
const FITTING_FRAME := 76
const JEWEL_FRAME := 117

@export var wanted_item: ItemData
## Unique flag that remembers the crab has the shell.
@export var paid_flag: StringName
## The same animations as those of the sprite, in the new home.
@export var new_home: SpriteFrames
## The talk while the player carries the shell. A line that gives the item seals the trade.
@export var trade_talk: DialogueData
## The talk right after moving, in which it gives its item.
@export var thanks_talk: DialogueData
## All talks after that.
@export var home_talk: DialogueData
## The empty can that stays in the yard.
@export var old_home: Node2D

var _is_trade_sealed := false

## Where the shell arrives.
@onready var _shell_spot: Marker2D = $ShellSpot
@onready var _pop_sound: AudioStreamPlayer = $PopSound
@onready var _shell_sound: AudioStreamPlayer = $ShellSound
@onready var _jewel_sound: AudioStreamPlayer = $JewelSound


func _ready() -> void:
	super()
	_sprite.frame_changed.connect(_make_sounds)
	_show_home()


func is_paid() -> bool:
	return GameState.has_flag(paid_flag)


## Without the shell there is nothing to get here yet.
func can_be_found() -> bool:
	return super() and (is_paid() or _can_trade())


## The shell was found before the talk: now the player knows whom it is for.
func end_talk() -> void:
	if _is_trade_sealed:
		_is_trade_sealed = false
		_move_house()  # the player stays and watches
		return
	super()
	if _can_trade():
		item_suggested.emit(wanted_item)


## The jewel is given only after the crab has moved.
func hand_over_item() -> void:
	if is_paid():
		super()
	else:
		_is_trade_sealed = _can_trade()


func _interact() -> void:
	if is_paid():
		talk_started.emit(home_talk if is_item_taken() else thanks_talk)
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
	_move_house()
	return true


## The flag is set first: whoever leaves in the middle finds the crab in its shell and gets the jewel later.
func _move_house() -> void:
	GameState.set_flag(paid_flag)
	input_pickable = false
	items_paid.emit(wanted_item, 1, _shell_spot.global_position)
	_sprite.play(MOVE)
	await _sprite.animation_finished
	_show_home()
	input_pickable = true
	talk_started.emit(thanks_talk)


func _can_trade() -> bool:
	return not is_paid() and wanted_item.id in GameState.get_items()


func _show_home() -> void:
	old_home.visible = is_paid()
	item_place.visible = is_paid() and not is_item_taken()
	if is_paid():
		_sprite.sprite_frames = new_home
		_sprite.play(&"idle")


func _make_sounds() -> void:
	if _sprite.animation != MOVE:
		return
	match _sprite.frame:
		LANDING_FRAME, FITTING_FRAME:
			_shell_sound.play()
		POP_FRAME:
			_pop_sound.play()
		JEWEL_FRAME:
			_jewel_sound.play()


func _get_text_state() -> String:
	return "MOVED" if is_paid() else ""
