class_name ScreenFade
extends CanvasLayer
## Darkness that closes over the whole view and opens again; ambient sounds fade along.
## While it is visible, it also keeps clicks away from what is under it.

const TIME := 0.55
const AMBIENCE_BUS := &"Ambience"

@onready var _darkness: ColorRect = $Fade


func close() -> void:
	_darkness.show()
	await _change(0.0, 1.0)


func open() -> void:
	_darkness.show()
	await _change(1.0, 0.0)
	_darkness.hide()


func _change(from: float, to: float) -> void:
	_set_amount(from)
	var tween := create_tween()
	tween.tween_method(_set_amount, from, to, TIME)
	await tween.finished


func _set_amount(amount: float) -> void:
	(_darkness.material as ShaderMaterial).set_shader_parameter(&"amount", amount)
	AudioServer.set_bus_volume_linear(AudioServer.get_bus_index(AMBIENCE_BUS), 1.0 - amount)
