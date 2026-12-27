class_name SwingingBell
extends ReactingObject
## A bell that swings like a real one: a click at any moment gives it one more push.
## "Body" and "Clapper" hold all their turns side by side, the picture at rest in the middle.

const BODY_STEP := 1.5  ## degrees between two pictures
const CLAPPER_STEP := 3.0
const BODY_STIFFNESS := 41.0
const BODY_DAMPING := 1.9
const CLAPPER_STIFFNESS := 58.0
const CLAPPER_DAMPING := 2.4
## How strongly the swing of the bell throws the clapper about.
const COUPLING := 0.45
const PUSH_SPEED := 115.0
const MAX_SPEED := 145.0
const MAX_SWING := 24.0
## The clapper hits the wall of the bell at this angle to it.
const MAX_LEAN := 24.0
const BLOCK := 3.0  ## screen pixels per art pixel

## From the point the bell hangs on down to the clapper, in pixels.
@export var clapper_depth := 135.0

var _swing := 0.0
var _speed := 0.0
var _clapper_swing := 0.0
var _clapper_speed := 0.0

@onready var _body: Sprite2D = $Body
@onready var _clapper: Sprite2D = $Clapper
@onready var _clapper_rest := _clapper.position


func _ready() -> void:
	super()
	set_physics_process(false)


func _physics_process(delta: float) -> void:
	var acceleration := -BODY_STIFFNESS * _swing - BODY_DAMPING * _speed
	_speed += acceleration * delta
	_swing = clampf(_swing + _speed * delta, -MAX_SWING, MAX_SWING)
	_clapper_speed += (
		-CLAPPER_STIFFNESS * _clapper_swing - CLAPPER_DAMPING * _clapper_speed - COUPLING * acceleration
	) * delta
	_clapper_swing += _clapper_speed * delta
	var lean := _clapper_swing - _swing
	if absf(lean) > MAX_LEAN:
		_clapper_swing = _swing + signf(lean) * MAX_LEAN
		_clapper_speed = _speed
	if absf(_swing) + absf(_clapper_swing) < 0.8 and absf(_speed) + absf(_clapper_speed) < 4.0:
		_swing = 0.0
		_speed = 0.0
		_clapper_swing = 0.0
		_clapper_speed = 0.0
		set_physics_process(false)
	_show_turn()


func _interact() -> void:
	super()
	# On the move it is pushed along, otherwise away from the cursor.
	var side := signf(_speed)
	if not is_physics_processing():
		side = 1.0 if get_global_mouse_position().x > global_position.x else -1.0
	_speed = clampf(_speed + PUSH_SPEED * side, -MAX_SPEED, MAX_SPEED)
	set_physics_process(true)


## Positive turns go to the left at the bottom, like the rotation of nodes.
func _show_turn() -> void:
	_body.frame = _get_picture(_body, _swing / BODY_STEP)
	_clapper.frame = _get_picture(_clapper, _clapper_swing / CLAPPER_STEP)
	var angle := deg_to_rad(_swing)
	var moved := Vector2(-sin(angle), cos(angle) - 1.0) * clapper_depth
	_clapper.position = _clapper_rest + (moved / BLOCK).round() * BLOCK


func _get_picture(sprite: Sprite2D, turn: float) -> int:
	return clampi(floori(sprite.hframes / 2.0) + roundi(turn), 0, sprite.hframes - 1)
