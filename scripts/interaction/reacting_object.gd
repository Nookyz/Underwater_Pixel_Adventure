class_name ReactingObject
extends Interactable
## Scenery that answers a click with a sound, bubbles or an animation.
## The children "Sprite" (with a "react" animation) and "Bubbles" are optional.

@onready var _animation := get_node_or_null(^"Sprite") as AnimatedSprite2D
@onready var _bubbles := get_node_or_null(^"Bubbles") as GPUParticles2D
@onready var _sound: AudioStreamPlayer = $Sound


func _interact() -> void:
	_sound.play()
	if _bubbles:
		_bubbles.restart()
	if _animation:
		_animation.play(&"react")
