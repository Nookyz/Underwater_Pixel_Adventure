class_name PlayerEyes
extends Sprite2D
## Lets the resting player look around: at the cursor, or at something passing by
## (a Swimmer in the group "eye_catchers") once the cursor has not moved for a while.
## The room can also direct them with [method glance_at].
## Also shows its mood, in the swim animation as well.
## Lies over the body: rows of a sheet are moods and directions, columns the frames of the animation.

const EYE_CATCHERS := &"eye_catchers"
const DIRECTIONS := 8
## Rows of [member swim_moods].
const SWIM_ROWS := 3
## Rows of [member idle_moods]: a set of directions for each mood, then happy eyes, which are closed.
const HAPPY_ROW := DIRECTIONS * 2
## Closer than this the player just looks ahead.
const NEAR_PX := 130.0
const REST_TIME := 1.5
## Shortest time between two glances, so the eyes do not jitter.
const GLANCE_TIME := 0.12

## Where the eyes are in the frame, seen from its center and facing right.
@export var eye_center := Vector2(45, -30)
@export var idle_calm: Texture2D
@export var idle_moods: Texture2D
@export var swim_moods: Texture2D

var mood := RemarkMoods.Mood.CALM

var _cursor := Vector2.ZERO
var _rest := 0.0
var _hold := 0.0
var _glance_point := Vector2.ZERO
var _glance_left := 0.0
var _row := -1  # -1 is straight ahead, as drawn in the idle animation

@onready var _body: AnimatedSprite2D = $"../Sprite"


func _process(delta: float) -> void:
	var cursor := get_global_mouse_position()
	_rest = _rest + delta if cursor.is_equal_approx(_cursor) else 0.0
	_cursor = cursor
	_hold -= delta
	_glance_left -= delta
	if _hold <= 0.0:
		var row := _get_row(_get_target())
		if row != _row:
			_row = row
			_hold = GLANCE_TIME
	_show()


## [param point] is in global coordinates.
func glance_at(point: Vector2, duration: float) -> void:
	_glance_point = point
	_glance_left = duration


func _show() -> void:
	var is_calm := mood == RemarkMoods.Mood.CALM
	if _body.animation == &"idle":
		visible = not is_calm or _row >= 0
		if is_calm:
			_show_row(idle_calm, DIRECTIONS, _row)
		elif mood == RemarkMoods.Mood.HAPPY:
			_show_row(idle_moods, HAPPY_ROW + 1, HAPPY_ROW)
		else:
			_show_row(idle_moods, HAPPY_ROW + 1, (mood - 1) * DIRECTIONS + maxi(_row, 0))
	else:
		visible = not is_calm and _body.animation == &"swim"
		_show_row(swim_moods, SWIM_ROWS, mood - 1)


func _show_row(sheet: Texture2D, row_count: int, row: int) -> void:
	if not visible:
		return
	# First to a frame that exists in every sheet: the new one may have fewer.
	frame = 0
	texture = sheet
	hframes = _body.sprite_frames.get_frame_count(_body.animation)
	vframes = row_count
	frame_coords = Vector2i(_body.frame, row)
	flip_h = _body.flip_h
	offset = Vector2(-eye_center.x if flip_h else eye_center.x, eye_center.y)


func _get_target() -> Vector2:
	if _glance_left > 0.0:
		return _glance_point
	if _rest > REST_TIME:
		for node in get_tree().get_nodes_in_group(EYE_CATCHERS):
			var swimmer := node as Swimmer
			if swimmer and swimmer.is_crossing():
				return swimmer.global_position
	return _cursor


func _get_row(target: Vector2) -> int:
	var way := target - global_position - Vector2(0.0, eye_center.y)
	if way.length() < NEAR_PX:
		return -1
	if _body.flip_h:
		way.x = -way.x
	return posmod(roundi(way.angle() / TAU * DIRECTIONS), DIRECTIONS)
