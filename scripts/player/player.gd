class_name Player
extends Node2D
## The protagonist. Swims to a requested point, turning first when needed.

## Emitted when the player has reached the requested point and faces the right way.
signal destination_reached
## Emitted once per route, shortly before the end.
signal destination_neared
## Emitted at the moment the player touches an object, see [method play_interact].
signal object_touched
## Emitted when the dart at the object, or shaking the head at it, has played to the end.
signal interact_finished
## At [member position], after a while without the mouse.
signal fell_asleep
## The water moves for [param radius] pixels around [param center], in global coordinates.
signal puffed_up(center: Vector2, radius: float)
signal woke_up

## Horizontal distance below which the player does not bother to turn around.
const TURN_DEAD_ZONE := 18.0
const ARRIVAL_DISTANCE := 3.0
## Frame of the interact animation where the touch happens.
const TOUCH_FRAME := 2
## Frame of the inflate animation where the body is large and pushes the water.
const PUFF_FRAME := 2
const PUFF_RADIUS := 330.0
const NEAR_DISTANCE := 150.0
## Size in the last frame of the "swim_away" and "swim_closer" animations.
const FAR_SIZE := 1.0 / 3.0
## Distant things seem to move slower, but never slower than this share.
const FAR_SPEED_SHARE := 0.5

## Off where it only waits and looks around: no puffing up, no falling asleep.
@export var is_playful := true
@export var max_speed := 450.0
## Must stay above [member braking], or the player overshoots the destination.
@export var acceleration := 1500.0
@export var braking := 660.0
## Share of the full speed allowed while the turn animation plays.
@export_range(0.0, 1.0) var turning_speed_share := 0.35

var _destination := Vector2.ZERO
var _look_at := Vector2.ZERO
var _velocity := Vector2.ZERO
var _size := 1.0
var _start_size := 1.0
var _end_size := 1.0
var _route_length := 0.0
var _has_neared := false
var _is_swimming := false
var _is_turning := false

@onready var _sprite: AnimatedSprite2D = $Sprite
@onready var _touch: TouchArea = $Touch
@onready var _wave: PuffWave = $PuffWave
@onready var _eyes: PlayerEyes = $Eyes
@onready var _mouth: PlayerMouth = $Mouth
@onready var _sleep: PlayerSleep = $Sleep
@onready var _puff_sound: AudioStreamPlayer = $PuffSound
@onready var _refuse_sound: AudioStreamPlayer = $RefuseSound


func _ready() -> void:
	_sprite.animation_finished.connect(_on_animation_finished)
	_sprite.frame_changed.connect(_on_frame_changed)
	_touch.touched.connect(puff_up)
	_sleep.fell_asleep.connect(fell_asleep.emit)
	_sleep.woke_up.connect(woke_up.emit)
	_sprite.play(&"idle")
	if not is_playful:
		_touch.disable()
		_sleep.process_mode = PROCESS_MODE_DISABLED
		set_process_unhandled_input(false)


func _unhandled_input(event: InputEvent) -> void:
	if event.is_action_pressed(&"puff_up"):
		puff_up()


func _physics_process(delta: float) -> void:
	if not _is_swimming:
		return
	if position.distance_to(_destination) > ARRIVAL_DISTANCE:
		_turn_toward(_destination)
		_move(delta)
		return
	position = _destination
	_size = _end_size
	_velocity = Vector2.ZERO
	_turn_toward(_look_at)
	if not _is_turning:
		_arrive()


## Puts the player somewhere at once. [param size] below 1 means far away.
func appear(point: Vector2, size: float) -> void:
	position = point
	_size = size


## Puts the player exactly where [param other] is, just as large and facing the same way.
func take_place_of(other: Player) -> void:
	appear(other.global_position, other._size)
	_sprite.flip_h = other._sprite.flip_h


## Falls asleep now and sleeps until [method wake_up], whatever is clicked.
func fall_asleep() -> void:
	_sleep.fall_asleep()


## Returns false if the player was awake.
func wake_up() -> bool:
	return _sleep.wake_up()


## Starts swimming to [param point], given in the parent's coordinates, and
## faces [param look_at] on arrival. Calling it again changes the destination.
## [param end_size] below 1 means swimming away into the distance.
func swim_to(point: Vector2, look_at := point, end_size := 1.0) -> void:
	_destination = point
	_look_at = look_at
	_start_size = _size
	_end_size = end_size
	_route_length = position.distance_to(point)
	_has_neared = false
	_is_swimming = true


## Darts at the object in front. Swimming away cancels it.
func play_interact() -> void:
	_sprite.play(&"interact")


## Shakes the head: the chosen item does not fit. Takes the place of the rest of the interact animation.
func refuse() -> void:
	if _is_swimming:
		return
	_sprite.play(&"refuse")
	_refuse_sound.play()


## Puffs up for a moment and pushes the water around. Only at rest, so it never gets in the way of a task.
func puff_up() -> void:
	if _is_swimming or _sprite.animation != &"idle":
		return
	_sprite.play(&"inflate")
	_puff_sound.play()


## Puffs up in fear, even when it has only just woken.
func startle() -> void:
	if _sprite.animation == &"wake":
		_sprite.play(&"idle")
	puff_up()


## Looks at something in the room for a while, whatever the cursor does. Only at rest.
func glance_at(point: Vector2, duration: float) -> void:
	if not _is_swimming:
		_eyes.glance_at(point, duration)


## Makes a face until it is told to make another one.
func show_mood(mood: RemarkMoods.Mood) -> void:
	_eyes.mood = mood


## Moves the mouth once, with a sound of its voice.
func say_syllable() -> void:
	_mouth.say_syllable()


func _move(delta: float) -> void:
	var speed_limit := max_speed * (turning_speed_share if _is_turning else 1.0)
	speed_limit *= maxf(_size, FAR_SPEED_SHARE)
	var distance := position.distance_to(_destination)
	var speed := minf(speed_limit, sqrt(2.0 * braking * distance))
	var desired := position.direction_to(_destination) * speed
	_velocity = _velocity.move_toward(desired, acceleration * delta)
	position += _velocity * delta
	distance = position.distance_to(_destination)
	if _is_turning:
		_route_length = distance  # the size changes only after the turn
		return
	if _changes_size():
		var left := clampf(distance / maxf(_route_length, 1.0), 0.0, 1.0)
		_size = lerpf(_end_size, _start_size, left)
		_show_size()
	if distance < NEAR_DISTANCE and not _has_neared:
		_has_neared = true
		destination_neared.emit()


func _changes_size() -> bool:
	return not is_equal_approx(_start_size, _end_size)


## Every size is a drawn frame, so pixels stay even and the change is smooth.
func _show_size() -> void:
	_sprite.animation = &"swim_away" if _end_size < _start_size else &"swim_closer"
	_sprite.pause()
	var last := _sprite.sprite_frames.get_frame_count(_sprite.animation) - 1
	_sprite.frame = roundi((1.0 - _size) / (1.0 - FAR_SIZE) * last)


func _arrive() -> void:
	_is_swimming = false
	if _size == 1.0:
		_sprite.play(&"idle")
	destination_reached.emit()


func _turn_toward(point: Vector2) -> void:
	if _is_turning:
		return
	var offset_x := point.x - position.x
	var needs_turn := absf(offset_x) > TURN_DEAD_ZONE and (offset_x < 0.0) != _sprite.flip_h
	if _size < 1.0:  # the turn is drawn only for the full size
		if needs_turn:
			_sprite.flip_h = not _sprite.flip_h
	elif needs_turn:
		_is_turning = true
		_sprite.play(&"turn")
	elif not _changes_size() and _sprite.animation != &"swim":
		_sprite.play(&"swim")


func _on_animation_finished() -> void:
	if _sprite.animation in [&"interact", &"refuse"]:
		_sprite.play(&"idle")
		interact_finished.emit()
		return
	if _sprite.animation == &"inflate":
		_sprite.play(&"idle")
		return
	if _sprite.animation != &"turn":
		return
	# The turn is drawn from the current side to the opposite one.
	_sprite.flip_h = not _sprite.flip_h
	_is_turning = false
	_sprite.play(&"swim")


func _on_frame_changed() -> void:
	if _sprite.animation == &"interact" and _sprite.frame == TOUCH_FRAME:
		object_touched.emit()
	if _sprite.animation == &"inflate" and _sprite.frame == PUFF_FRAME:
		_wave.spread(PUFF_RADIUS)
		puffed_up.emit(global_position, PUFF_RADIUS)
