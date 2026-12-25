class_name Openable
extends ItemSource
## A clam, a barrel: opens to show an item, gives it on the next use, then opens and closes freely.
## Hops now and then while closed until used once, to teach the player to click.

@export var closed_texture: Texture2D
@export var open_texture: Texture2D

var _is_open := false

@onready var _sprite: Sprite2D = $Sprite
@onready var _item_sprite: Sprite2D = $Item
@onready var _bubbles: GPUParticles2D = $Bubbles
@onready var _open_sound: AudioStreamPlayer = $OpenSound
@onready var _hint_timer: Timer = $HintTimer


func _ready() -> void:
	super()
	_item_sprite.texture = item.icon
	_item_sprite.hide()
	_hint_timer.timeout.connect(_play_hint)
	if not is_item_taken():
		_hint_timer.start()


func _interact() -> void:
	_hint_timer.stop()
	if _is_open and not is_item_taken():
		if give_item(_item_sprite.global_position):
			_item_sprite.hide()
	else:
		_toggle()


func _toggle() -> void:
	_is_open = not _is_open
	_sprite.texture = open_texture if _is_open else closed_texture
	_item_sprite.visible = _is_open and not is_item_taken()
	_open_sound.play()
	if _is_open:
		_bubbles.restart()


func _play_hint() -> void:
	_bubbles.restart()
	var tween := create_tween()
	for i in 2:
		tween.tween_property(_sprite, "position:y", -9.0, 0.09)
		tween.tween_property(_sprite, "position:y", 0.0, 0.09)
