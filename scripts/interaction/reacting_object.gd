class_name ReactingObject
extends Interactable
## Scenery that answers a click with a sound, bubbles or an animation.
## The children "Sprite" (with a "react" animation) and "Bubbles" are optional.

## Something sudden happened; the player puffs up.
signal player_startled

## Frame of the "react" animation that startles the player; -1 if none does.
@export var startling_frame := -1

@onready var _animation := get_node_or_null(^"Sprite") as AnimatedSprite2D
@onready var _bubbles := get_node_or_null(^"Bubbles") as GPUParticles2D
@onready var _sound: AudioStreamPlayer = $Sound


func _ready() -> void:
	super()
	if _animation:
		_animation.frame_changed.connect(_on_frame_changed)


func _interact() -> void:
	_sound.play()
	if _bubbles:
		_bubbles.restart()
	if _animation:
		_animation.play(&"react")


func _on_frame_changed() -> void:
	if _animation.is_playing() and _animation.frame == startling_frame:
		player_startled.emit()
