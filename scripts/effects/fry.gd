class_name Fry
extends AnimatedSprite2D
## One of the six fry out in the open. [FryShoal] tells it where to go.

const BLOCK := 3.0  ## screen pixels per art pixel
const BOB_PX := 6.0
const APPEAR_TIME := 0.15

## Where it looks while it rests.
var looks_at := Vector2.ZERO

var _place := Vector2.ZERO
var _phase := randf() * TAU
var _tween: Tween = null


func _init(color: StringName, at: Vector2) -> void:
	sprite_frames = FryGame.load_frames(color)
	_place = at
	position = at
	_rest()
	frame = randi() % sprite_frames.get_frame_count(&"idle")


func _process(_delta: float) -> void:
	var bob := sin(Time.get_ticks_msec() / 1000.0 * 1.9 + _phase) * BOB_PX
	position = (_place + Vector2(0.0, bob)).snappedf(BLOCK)


## Plays an animation on the spot. Loops go on for [param time] seconds, the others to their end.
func perform(animation_name: StringName, time := 0.0) -> void:
	play(animation_name)
	if sprite_frames.get_animation_loop(animation_name):
		await get_tree().create_timer(time).timeout
	else:
		await animation_finished
	if animation == animation_name:
		_rest()


func swim_to(point: Vector2, time: float, delay := 0.0) -> void:
	if _tween:
		_tween.kill()
	_tween = create_tween()
	_tween.tween_interval(delay)
	_tween.tween_callback(func() -> void:
		play(&"swim")
		flip_h = point.x > _place.x
	)
	_tween.tween_property(self, "_place", point, time).set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_IN_OUT)
	_tween.tween_callback(_rest)


## Comes out of a door.
func appear(delay := 0.0) -> void:
	modulate.a = 0.0
	create_tween().tween_property(self, "modulate:a", 1.0, APPEAR_TIME).set_delay(delay)


## Swims out through a door and is gone.
func leave(door: Vector2, time: float, delay := 0.0) -> void:
	swim_to(door, time, delay)
	var tween := create_tween()
	tween.tween_property(self, "modulate:a", 0.0, APPEAR_TIME).set_delay(delay + time - APPEAR_TIME)
	tween.tween_callback(queue_free)


func _rest() -> void:
	play(&"idle")
	flip_h = looks_at.x > _place.x
