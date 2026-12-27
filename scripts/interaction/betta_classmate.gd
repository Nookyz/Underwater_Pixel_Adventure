class_name BettaClassmate
extends Trader
## The betta girl of the classroom. She trades her shell for a pearl and wears it in her clip from then on.

## The frame of [member receive_animation] in which the pearl clicks into the clip.
const CLICK_FRAME := 13

## The pearl in the clip: a layer with the same animations as the sprite, except [member receive_animation].
@onready var _pearl: AnimatedSprite2D = $Sprite/Pearl
## The shell on the desk belongs to her: a click on it starts the talk.
@onready var _shell_shape: CollisionShape2D = $ShellShape
@onready var _pearl_sound: AudioStreamPlayer = $PearlSound


func _ready() -> void:
	super()
	_sprite.animation_changed.connect(_update_pearl)
	_sprite.frame_changed.connect(_update_pearl)
	_sprite.frame_changed.connect(_make_sounds)
	_shell_shape.disabled = is_item_taken()
	_update_pearl()


## What she has to say about the missing classmate comes before any trade.
func _use_item(held_item: ItemData) -> bool:
	if _is_first_talk_over():
		return super(held_item)
	_interact()
	return true


func give_item(from: Vector2) -> bool:
	var is_given := super(from)
	_shell_shape.disabled = is_item_taken()
	return is_given


func _update_pearl() -> void:
	_pearl.visible = is_paid() and _pearl.sprite_frames.has_animation(_sprite.animation)
	if _pearl.visible:
		_pearl.animation = _sprite.animation
		_pearl.frame = _sprite.frame


func _make_sounds() -> void:
	if _sprite.animation == receive_animation and _sprite.frame == CLICK_FRAME:
		_pearl_sound.play()


func _get_text_state() -> String:
	return "PAID" if is_paid() else ""
