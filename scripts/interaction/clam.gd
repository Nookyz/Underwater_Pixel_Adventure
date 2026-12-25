class_name Clam
extends Interactable
## Opens to show an item, gives it on the next use, then opens and closes freely.
## Hops now and then while closed until used once, to teach the player to click.

@export var closed_texture: Texture2D
@export var open_texture: Texture2D
@export var item: ItemData
## Unique flag that remembers the item was taken.
@export var taken_flag: StringName

var _is_open := false

@onready var _sprite: Sprite2D = $Sprite
@onready var _item_sprite: Sprite2D = $Item
@onready var _sparkle: AnimationPlayer = $Item/Sparkle/Animation
@onready var _bubbles: GPUParticles2D = $Bubbles
@onready var _open_sound: AudioStreamPlayer = $OpenSound
@onready var _hint_timer: Timer = $HintTimer


func _ready() -> void:
	super()
	_item_sprite.texture = item.icon
	_item_sprite.hide()
	_hint_timer.timeout.connect(_play_hint)
	if not _is_item_taken():
		_hint_timer.start()


func _interact() -> void:
	_hint_timer.stop()
	if _is_open and not _is_item_taken():
		_give_item()
	else:
		_toggle()


func _toggle() -> void:
	_is_open = not _is_open
	_sprite.texture = open_texture if _is_open else closed_texture
	_item_sprite.visible = _is_open and not _is_item_taken()
	_open_sound.play()
	if _is_open:
		_bubbles.restart()
	if _item_sprite.visible:
		_sparkle.play(&"sparkle")


func _give_item() -> void:
	if not GameState.can_add_item(item):
		return
	GameState.set_flag(taken_flag)
	_item_sprite.hide()
	item_given.emit(item, _item_sprite.global_position)


func _is_item_taken() -> bool:
	return GameState.has_flag(taken_flag)


func _play_hint() -> void:
	_bubbles.restart()
	var tween := create_tween()
	for i in 2:
		tween.tween_property(_sprite, "position:y", -3.0, 0.09)
		tween.tween_property(_sprite, "position:y", 0.0, 0.09)
