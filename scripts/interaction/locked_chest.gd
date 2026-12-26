class_name LockedChest
extends Openable
## An Openable that only rattles until the player uses the right key on it.
## The key leaves the inventory and the chest stays unlocked for good.

const FRAME_TIME := 0.07
## Until the key has flown over from its bubble.
const KEY_FLIGHT_TIME := 0.8
const UNLOCK_TIME := 0.45

@export var key_item: ItemData
## Unique flag that remembers the lock is open.
@export var unlocked_flag: StringName
## The lid on its way up, between the closed and the open picture.
@export var lid_textures: Array[Texture2D]

@onready var _lock: Marker2D = $Lock
@onready var _locked_sound: AudioStreamPlayer = $LockedSound
@onready var _unlock_sound: AudioStreamPlayer = $UnlockSound


func _ready() -> void:
	super()
	if not is_unlocked():
		_hint_timer.stop()
		sends_player_back = true


func is_unlocked() -> bool:
	return GameState.has_flag(unlocked_flag)


func needs_comment() -> bool:
	return not is_unlocked()


func can_be_found() -> bool:
	return super() and (is_unlocked() or key_item.id in GameState.get_items())


func _interact() -> void:
	if is_unlocked():
		super()
	else:
		_rattle()


func _use_item(held_item: ItemData) -> bool:
	if is_unlocked():
		return false
	if held_item.id != key_item.id:
		item_refused.emit()
		return false
	GameState.set_flag(unlocked_flag)
	sends_player_back = false
	items_paid.emit(key_item, 1, _lock.global_position)
	_unlock()
	return true


func _unlock() -> void:
	disable()
	await get_tree().create_timer(KEY_FLIGHT_TIME).timeout
	_unlock_sound.play()
	await get_tree().create_timer(UNLOCK_TIME).timeout
	_toggle()
	input_pickable = true


func _toggle() -> void:
	super()
	var opens := _is_open
	var last := _sprite.texture
	var frames := lid_textures.duplicate()
	if not opens:
		frames.reverse()
	_item_sprite.hide()
	for texture in frames:
		_sprite.texture = texture
		await get_tree().create_timer(FRAME_TIME).timeout
		if _is_open != opens:
			return
	_sprite.texture = last
	_item_sprite.visible = opens and not is_item_taken()


func _rattle() -> void:
	_locked_sound.play()
	var tween := create_tween()
	for x: float in [-3.0, 3.0, -3.0, 3.0, 0.0]:
		tween.tween_property(_sprite, "position:x", x, 0.0)
		tween.tween_interval(0.07)


func _get_text_state() -> String:
	return super() if is_unlocked() else "LOCKED"
