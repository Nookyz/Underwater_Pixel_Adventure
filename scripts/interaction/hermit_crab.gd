class_name HermitCrab
extends Trader
## The hermit crab of the street. It trades its jewel for a new shell and moves out of its can into it.

## Frames of [member receive_animation] in which something can be heard.
const LANDING_FRAME := 24
const POP_FRAME := 38
const FITTING_FRAME := 76
const JEWEL_FRAME := 117

## The same animations as those of the sprite, in the new home.
@export var new_home: SpriteFrames
## The empty can that stays in the yard.
@export var old_home: Node2D

@onready var _pop_sound: AudioStreamPlayer = $PopSound
@onready var _shell_sound: AudioStreamPlayer = $ShellSound
@onready var _jewel_sound: AudioStreamPlayer = $JewelSound


func _ready() -> void:
	super()
	_sprite.frame_changed.connect(_make_sounds)


func _show_payment() -> void:
	old_home.visible = is_paid()
	item_place.visible = is_paid() and not is_item_taken()
	if is_paid():
		_sprite.sprite_frames = new_home
		_sprite.play(&"idle")


func _make_sounds() -> void:
	if _sprite.animation != receive_animation:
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
