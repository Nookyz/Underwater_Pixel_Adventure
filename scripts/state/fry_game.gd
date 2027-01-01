class_name FryGame
extends RefCounted
## The hide-and-seek with the six fry of the school: what of it has happened. Each fry is known by its color.

const COLORS: Array[StringName] = [&"coral", &"turquoise", &"lilac", &"blue", &"mint", &"pink"]
## The bell has rung, they are hiding.
const STARTED_FLAG := &"fry.started"
## All were found, and they have shown how loud they can be.
const WOKE_TEACHER_FLAG := &"fry.woke_teacher"
## They have woken the guard of the market lane and are back at school.
const WOKE_GUARD_FLAG := &"fry.woke_guard"
const FOUND_FLAG := "fry.%s_found"
const FRAMES_PATH := "res://assets/characters/mackerel_fry/%s/%s_frames.tres"


static func is_started() -> bool:
	return GameState.has_flag(STARTED_FLAG)


static func is_found(color: StringName) -> bool:
	return GameState.has_flag(StringName(FOUND_FLAG % color))


static func set_found(color: StringName) -> void:
	GameState.set_flag(StringName(FOUND_FLAG % color))


static func get_found() -> Array[StringName]:
	return COLORS.filter(is_found)


static func are_all_found() -> bool:
	return get_found().size() == COLORS.size()


## They wait for the hero beside the guard.
static func can_wake_guard() -> bool:
	return GameState.has_flag(WOKE_TEACHER_FLAG) and not GameState.has_flag(WOKE_GUARD_FLAG)


static func load_frames(color: StringName) -> SpriteFrames:
	return load(FRAMES_PATH % [color, color]) as SpriteFrames
