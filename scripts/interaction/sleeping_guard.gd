class_name SleepingGuard
extends ReactingObject
## A guard asleep in a bubble that blocks the way. A touch only makes the bubble wobble ("react").
## When the hero puffs up near it, the bubble bursts, and the guard falls asleep again in a new one ("burst").
## Belongs in the group "feels_puff".

## The frame of "idle" in which it begins to snore.
const SNORE_FRAME := 24

@onready var _snore: AudioStreamPlayer = $Snore
@onready var _burst_sound: AudioStreamPlayer = $BurstSound


func feel_puff(center: Vector2, radius: float) -> void:
	if _is_bursting() or global_position.distance_to(center) > radius * PUFF_REACH:
		return
	_sound.stop()
	_burst_sound.play()
	_animation.play(&"burst")


func _interact() -> void:
	if not _is_bursting():
		super()


func _is_bursting() -> bool:
	return _animation.animation == &"burst" and _animation.is_playing()


func _on_frame_changed() -> void:
	super()
	if _animation.animation == &"idle" and _animation.frame == SNORE_FRAME:
		_snore.play()
