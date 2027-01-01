class_name SleepingGuard
extends ReactingObject
## A guard asleep in a bubble that blocks the way. A touch only makes the bubble wobble ("react").
## When the hero puffs up near it, the bubble bursts, and the guard falls asleep again in a new one ("burst"),
## unless [method wake_up] is called meanwhile. Then it stays "awake" for good.
## Belongs in the group "feels_puff".

## The player has touched the guard.
signal touched
signal bubble_burst
## Its bubble has burst for nothing, it sleeps on.
signal fell_asleep

## The frame of "idle" in which it begins to snore.
const SNORE_FRAME := 24
## The frame of "burst" in which it nods off again. The animation "wake" goes on from there.
const DROWSY_FRAME := 52

@onready var _snore: AudioStreamPlayer = $Snore
@onready var _burst_sound: AudioStreamPlayer = $BurstSound


func is_awake() -> bool:
	return GameState.has_flag(FryGame.WOKE_GUARD_FLAG)


func needs_comment() -> bool:
	return super() and not is_awake() and not FryGame.can_wake_guard()


## Whoever can wake it is here.
func can_be_found() -> bool:
	return FryGame.can_wake_guard()


func feel_puff(center: Vector2, radius: float) -> void:
	if is_awake() or _is_bursting() or global_position.distance_to(center) > radius * PUFF_REACH:
		return
	_sound.stop()
	_burst_sound.play()
	_animation.play(&"burst")
	bubble_burst.emit()


## Works only after the bubble has burst, as soon as the guard nods off again.
func wake_up() -> void:
	while _is_bursting() and _animation.frame < DROWSY_FRAME:
		await _animation.frame_changed
	GameState.set_flag(FryGame.WOKE_GUARD_FLAG)
	_animation.play(&"wake")
	await _animation.animation_finished


## Moves its mouth for [param time] seconds.
func speak(time: float) -> void:
	_animation.play(&"awake_talk")
	await get_tree().create_timer(time).timeout
	_rest()


func _interact() -> void:
	if _is_bursting():
		return
	if not is_awake():
		super()
	touched.emit()


func _rest() -> void:
	if not is_awake():
		super()
	elif _animation.animation != &"awake" or not _animation.is_playing():
		_animation.play(&"awake")


func _is_bursting() -> bool:
	return _animation.animation == &"burst" and _animation.is_playing()


func _on_frame_changed() -> void:
	super()
	if _animation.animation == &"idle" and _animation.frame == SNORE_FRAME:
		_snore.play()
	elif _animation.animation == &"burst" and _animation.frame == _animation.sprite_frames.get_frame_count(&"burst") - 1:
		fell_asleep.emit()


func _get_text_state() -> String:
	return "AWAKE" if is_awake() else ""
