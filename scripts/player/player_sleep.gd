class_name PlayerSleep
extends Node2D
## Lets the hero fall asleep when nobody has touched the mouse for a while. Any click or key wakes it;
## a click on an object sends it swimming at once. A bubble at its mouth grows with every breath.

signal fell_asleep
signal woke_up

const PATIENCE := 50.0

var _quiet := 0.0
var _is_asleep := false
## Where the bubble is when the hero faces right.
var _mouth := Vector2.ZERO

@onready var _body: AnimatedSprite2D = $"../Sprite"
@onready var _bubble: Sprite2D = $Bubble
@onready var _burst: GPUParticles2D = $Burst
@onready var _pop_sound: AudioStreamPlayer = $PopSound


func _ready() -> void:
	_mouth = _bubble.position
	_bubble.hide()
	_body.animation_finished.connect(_on_animation_finished)
	_body.animation_changed.connect(_on_animation_changed)
	_body.frame_changed.connect(_update_bubble)


func _process(delta: float) -> void:
	_quiet += delta
	if _quiet > PATIENCE and _body.animation == &"idle":
		_body.play(&"doze")


func _input(event: InputEvent) -> void:
	var motion := event as InputEventMouseMotion
	if motion and not motion.relative.is_zero_approx():  # the system also reports moves by nothing
		_quiet = 0.0
	if (event is InputEventMouseButton or event is InputEventKey) and event.is_pressed():
		_quiet = 0.0
		if _body.animation in [&"doze", &"sleep"]:
			_body.play(&"wake")


func _on_animation_finished() -> void:
	if _body.animation == &"doze":
		_body.play(&"sleep")
		_is_asleep = true
		fell_asleep.emit()
	elif _body.animation == &"wake":
		_body.play(&"idle")


func _on_animation_changed() -> void:
	if _is_asleep and _body.animation != &"sleep":
		_is_asleep = false
		woke_up.emit()
		_bubble.hide()
		_burst.position = _bubble.position
		_burst.restart()
		_pop_sound.play()
	_update_bubble()


func _update_bubble() -> void:
	if _body.animation != &"sleep":
		return
	_bubble.show()
	_bubble.flip_h = _body.flip_h
	_bubble.position = Vector2(-_mouth.x if _body.flip_h else _mouth.x, _mouth.y)
	_bubble.frame = _body.frame
