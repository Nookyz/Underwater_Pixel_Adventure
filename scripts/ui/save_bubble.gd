class_name SaveBubble
extends Node2D
## A small shell in a bubble that rises for a moment: the game has just saved itself.

const APPEAR_TIME := 0.25
const STAY_TIME := 1.0
const LEAVE_TIME := 0.35
const RISE_PX := 36.0

var _tween: Tween

@onready var _bubble: Sprite2D = $Bubble


func _ready() -> void:
	hide()


## Several saves in a row keep one bubble up instead of starting it anew.
func popup() -> void:
	if not visible:
		show()
		modulate.a = 0.0
		_bubble.position.y = RISE_PX
	if _tween:
		_tween.kill()
	_tween = create_tween()
	_tween.tween_property(self, "modulate:a", 1.0, APPEAR_TIME)
	_tween.parallel().tween_property(_bubble, "position:y", 0.0, APPEAR_TIME).set_ease(Tween.EASE_OUT)
	_tween.tween_interval(STAY_TIME)
	_tween.tween_property(self, "modulate:a", 0.0, LEAVE_TIME)
	_tween.parallel().tween_property(_bubble, "position:y", -RISE_PX, LEAVE_TIME).set_ease(Tween.EASE_IN)
	_tween.tween_callback(hide)
