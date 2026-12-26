class_name HoppingObject
extends ReactingObject
## A small thing on the ground that hops when clicked. Needs a child "Picture".

const HOPS: Array[float] = [18.0, 9.0]  # heights in pixels, whole art pixels
const HOP_TIME := 0.13

var _tween: Tween = null

@onready var _picture: Sprite2D = $Picture


func _interact() -> void:
	super()
	if _tween:
		_tween.kill()
	_tween = create_tween()
	for height in HOPS:
		_tween.tween_method(_set_height, 0.0, height, HOP_TIME).set_ease(Tween.EASE_OUT).set_trans(Tween.TRANS_QUAD)
		_tween.tween_method(_set_height, height, 0.0, HOP_TIME).set_ease(Tween.EASE_IN).set_trans(Tween.TRANS_QUAD)


func _set_height(height: float) -> void:
	_picture.position.y = -snappedf(height, 3.0)
