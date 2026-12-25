class_name Clam
extends Interactable
## Opens and closes when used, releasing bubbles on opening.

@export var closed_texture: Texture2D
@export var open_texture: Texture2D

var _is_open := false

@onready var _sprite: Sprite2D = $Sprite
@onready var _bubbles: GPUParticles2D = $Bubbles


func _interact() -> void:
	_is_open = not _is_open
	_sprite.texture = open_texture if _is_open else closed_texture
	if _is_open:
		_bubbles.restart()
