class_name HangingVine
extends ReactingObject
## A climber on a rock. A click or the hero's wave sets it swinging, the cursor only brushes it.
## Every vine has its own note.

const STIFFNESS := 22.0
const DAMPING := 1.7
const MAX_SWING := 33.0
const MAX_SPEED := 175.0
const BRUSH_SPEED := 45.0
## The wave of a puff reaches this many times its radius, getting weaker.
const PUFF_REACH := 2.0
## Empty space beside the picture, not clickable.
const SIDE_MARGIN := 69.0

@export var texture: Texture2D
@export_range(0.5, 2.0) var pitch := 1.0

var _swing := 0.0
var _speed := 0.0

@onready var _picture: Sprite2D = $Picture
@onready var _shader := _picture.material as ShaderMaterial


func _ready() -> void:
	super()
	var size := texture.get_size()
	_picture.texture = texture
	_picture.position.x = -size.x / 2.0
	var shape := RectangleShape2D.new()
	shape.size = size - Vector2(SIDE_MARGIN * 2.0, 0.0)
	var area := $Shape as CollisionShape2D
	area.shape = shape
	area.position.y = size.y / 2.0
	_bubbles.position.y = size.y * 0.6
	_sound.pitch_scale = pitch
	_shader.set_shader_parameter(&"phase", position.x)
	mouse_entered.connect(_brush)
	set_process(false)


func _process(delta: float) -> void:
	_speed += (-STIFFNESS * _swing - DAMPING * _speed) * delta
	_swing = clampf(_swing + _speed * delta, -MAX_SWING, MAX_SWING)
	if absf(_swing) < 0.5 and absf(_speed) < 2.0:
		_swing = 0.0
		_speed = 0.0
		set_process(false)
	_shader.set_shader_parameter(&"swing_px", _swing)


## See the group "feels_puff".
func feel_puff(center: Vector2, radius: float) -> void:
	var strength := 1.0 - global_position.distance_to(center) / (radius * PUFF_REACH)
	if strength > 0.0:
		_push(MAX_SPEED * sqrt(strength) * _side_of(center))


func _interact() -> void:
	super()
	_push(MAX_SPEED * _side_of(get_global_mouse_position()))


func _brush() -> void:
	if not is_processing():  # while it swings, the cursor changes nothing
		_push(BRUSH_SPEED * _side_of(get_global_mouse_position()))


## The way to swing when pushed from [param point]: 1 is right.
func _side_of(point: Vector2) -> float:
	return -1.0 if point.x > global_position.x else 1.0


func _push(speed: float) -> void:
	_speed = clampf(_speed + speed, -MAX_SPEED, MAX_SPEED)
	set_process(true)
