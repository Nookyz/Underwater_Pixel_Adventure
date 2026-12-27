class_name Lantern
extends Interactable
## A lamp the hero lights and puts out again. It is not remembered: a new visit finds it unlit.

const FADE_TIME := 0.5

@export var unlit_texture: Texture2D
@export var lit_texture: Texture2D

var _is_lit := false
var _tween: Tween = null

@onready var _sprite: Sprite2D = $Sprite
@onready var _glow: CanvasItem = $Glow
@onready var _sound: AudioStreamPlayer = $Sound


func _ready() -> void:
	super()
	_glow.modulate.a = 0.0


func _interact() -> void:
	_is_lit = not _is_lit
	_sprite.texture = lit_texture if _is_lit else unlit_texture
	_sound.play()
	if _tween:
		_tween.kill()
	_tween = create_tween()
	_tween.tween_property(_glow, "modulate:a", 1.0 if _is_lit else 0.0, FADE_TIME)


func _get_text_state() -> String:
	return "LIT" if _is_lit else ""
