extends ItemView
## The treasure map. Unrolls, then the ink melts over places visited since the last look.
## A new place is one more MapPlace under Places, a new way between places one more MapPassage
## under Passages; no code knows any of them by name.

const UNROLL_TIME := 0.8
const PAUSE_BEFORE_MELTING := 0.35
const PIXEL := 3.0
const BOB_PX := 4.0
const BOB_SPEED := 2.4

var _fish_position := Vector2.ZERO

@onready var _paper: Control = $Paper
@onready var _content: Node2D = $Paper/Content
@onready var _places: Node2D = $Paper/Content/Places
@onready var _passages: Node2D = $Paper/Content/Passages
@onready var _fish: AnimatedSprite2D = $Paper/Content/Fish
@onready var _left_roll: Sprite2D = $LeftRoll
@onready var _right_roll: Sprite2D = $RightRoll
@onready var _clear_sound: AudioStreamPlayer = $ClearSound
@onready var _full := Rect2(_paper.position, _paper.size)


func _ready() -> void:
	var visited_now: Array[MapPlace] = []
	_fish.hide()
	for place: MapPlace in _places.get_children():
		if place.can_clear():
			visited_now.append(place)
		if place.room_id == GameState.current_room:
			_show_fish(place.get_marker_position())
	for passage: MapPassage in _passages.get_children():
		if passage.room_id == GameState.current_room:
			_show_fish(passage.position)
	_unroll(0.0)
	var tween := create_tween()
	tween.tween_method(_unroll, 0.0, 1.0, UNROLL_TIME).set_trans(Tween.TRANS_CUBIC).set_ease(
		Tween.EASE_OUT
	)
	if visited_now.is_empty():
		return
	await tween.finished
	await get_tree().create_timer(PAUSE_BEFORE_MELTING).timeout
	for place in visited_now:
		_clear_sound.play()
		await place.clear()


func _process(_delta: float) -> void:
	var bob := roundf(sin(Time.get_ticks_msec() / 1000.0 * BOB_SPEED) * BOB_PX / PIXEL) * PIXEL
	_fish.position = _fish_position + Vector2(0.0, bob)


func _show_fish(at: Vector2) -> void:
	_fish_position = at
	_fish.show()


## Opens the paper from its middle; the rolls travel with its edges.
func _unroll(amount: float) -> void:
	var half := roundf(_full.size.x / 2.0 * amount / PIXEL) * PIXEL
	var middle := _full.get_center().x
	_paper.position.x = middle - half
	_paper.size.x = half * 2.0
	_content.position.x = half - _full.size.x / 2.0
	_left_roll.position.x = middle - half
	_right_roll.position.x = middle + half
