class_name Eyelids
extends ColorRect
## The hero closes its eyes: darkness from above and below over the whole room. What people say stays readable.
## Clicks do not reach the room meanwhile.

const TIME := 0.7


func _ready() -> void:
	hide()


func close() -> void:
	show()
	await _change(1.0, 0.0)


func open() -> void:
	await _change(0.0, 1.0)
	hide()


func _change(from: float, to: float) -> void:
	_set_gap(from)
	var tween := create_tween().set_trans(Tween.TRANS_SINE)
	tween.tween_method(_set_gap, from, to, TIME)
	await tween.finished


func _set_gap(gap: float) -> void:
	(material as ShaderMaterial).set_shader_parameter(&"gap", gap)
