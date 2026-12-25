class_name ShyFish
extends ItemSource
## A small fish behind a coral. Peeks out when clicked and gives its item
## the first time.

const RISE_PX := 23.0
const RISE_TIME := 0.28
const LOOK_TIME := 0.45

@export var open_eyes: Texture2D
@export var closed_eyes: Texture2D

var _is_peeking := false

@onready var _fish: Sprite2D = $Fish
@onready var _item_sprite: Sprite2D = $Fish/Item
@onready var _sound: AudioStreamPlayer = $Sound
@onready var _hidden_y := _fish.position.y


func _ready() -> void:
	super()
	_item_sprite.texture = item.stack_icon
	_item_sprite.visible = not is_item_taken()


func _interact() -> void:
	if _is_peeking:
		return
	_is_peeking = true
	_sound.play()
	var tween := create_tween()
	tween.tween_property(_fish, "position:y", _hidden_y - RISE_PX, RISE_TIME).set_trans(
		Tween.TRANS_BACK
	).set_ease(Tween.EASE_OUT)
	tween.tween_interval(LOOK_TIME)
	tween.tween_callback(_give)
	tween.tween_callback(_fish.set_texture.bind(closed_eyes))
	tween.tween_interval(0.14)
	tween.tween_callback(_fish.set_texture.bind(open_eyes))
	tween.tween_interval(LOOK_TIME)
	tween.tween_property(_fish, "position:y", _hidden_y, RISE_TIME).set_trans(Tween.TRANS_SINE)
	tween.tween_callback(func() -> void: _is_peeking = false)


func _give() -> void:
	if give_item(_item_sprite.global_position):
		_item_sprite.hide()
