class_name SchoolBell
extends ReactingObject
## A bell that swings without a sound until the player puts its clapper back. From then on it rings.

signal rang

## Until the clapper has flown over from its bubble.
const FLIGHT_TIME := 0.8
const FITTING_TIME := 0.6

@export var clapper_item: ItemData
## Unique flag that remembers the clapper is back.
@export var repaired_flag: StringName
## The same bell with its clapper.
@export var ringing_frames: SpriteFrames

@onready var _clapper_spot: Marker2D = $ClapperSpot
@onready var _fit_sound: AudioStreamPlayer = $FitSound
@onready var _ring_sound: AudioStreamPlayer = $RingSound


func _ready() -> void:
	super()
	if is_repaired():
		_show_clapper()


func is_repaired() -> bool:
	return GameState.has_flag(repaired_flag)


func needs_comment() -> bool:
	return not is_repaired()


func _interact() -> void:
	if not input_pickable:
		return  # a puff while the clapper is on its way
	var was_playing := _animation.animation == &"react" and _animation.is_playing()
	super()
	if is_repaired():
		if not was_playing:
			rang.emit()
	elif clapper_item.id in GameState.get_items():
		item_suggested.emit(clapper_item)


func _use_item(held_item: ItemData) -> bool:
	if is_repaired():
		return false
	if held_item.id != clapper_item.id:
		item_refused.emit()
		return false
	GameState.set_flag(repaired_flag)
	items_paid.emit(clapper_item, 1, _clapper_spot.global_position)
	_fit_clapper()
	return true


func _fit_clapper() -> void:
	disable()
	await get_tree().create_timer(FLIGHT_TIME).timeout
	_fit_sound.play()
	_show_clapper()
	await get_tree().create_timer(FITTING_TIME).timeout
	input_pickable = true
	_interact()


func _show_clapper() -> void:
	_sound = _ring_sound
	_animation.sprite_frames = ringing_frames
	_animation.play(&"idle")


func _get_text_state() -> String:
	return "REPAIRED" if is_repaired() else ""
