class_name ReactingObject
extends Interactable
## Scenery that answers a click with a sound, bubbles or an animation.
## The children "Sprite" and "Bubbles" are optional. The sprite plays "react" when clicked and,
## if it has one, "idle" the rest of the time. In the group "feels_puff" it also reacts when the hero
## puffs up near it.

## Something sudden happened; the player puffs up.
signal player_startled
## It has answered a click or a puff.
signal reacted

## The wave of a puff reaches this many times its radius.
const PUFF_REACH := 2.0

## Frame of the "react" animation that startles the player; -1 if none does.
@export var startling_frame := -1
## The hero also says its remark on a left click, for things that carry a message.
@export var speaks_when_used := false

@onready var _animation := get_node_or_null(^"Sprite") as AnimatedSprite2D
@onready var _bubbles := get_node_or_null(^"Bubbles") as GPUParticles2D
@onready var _sound: AudioStreamPlayer = $Sound


func _ready() -> void:
	super()
	if _animation:
		_animation.frame_changed.connect(_on_frame_changed)
		if _animation.sprite_frames.has_animation(&"idle"):
			_animation.animation_finished.connect(_rest)
			_rest()


func needs_comment() -> bool:
	return speaks_when_used


## See the group "feels_puff".
func feel_puff(center: Vector2, radius: float) -> void:
	if global_position.distance_to(center) <= radius * PUFF_REACH:
		_interact()


func _interact() -> void:
	if _animation and _animation.animation == &"react" and _animation.is_playing():
		return  # it answers the next click once it is done
	_sound.play()
	if _bubbles:
		_bubbles.restart()
	if _animation:
		_animation.play(&"react")
	reacted.emit()


func _rest() -> void:
	_animation.play(&"idle")


func _on_frame_changed() -> void:
	if _animation.animation == &"react" and _animation.is_playing() and _animation.frame == startling_frame:
		player_startled.emit()
