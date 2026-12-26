extends ColorRect
## Lets the corals and plants behind it swing after the hero has puffed up nearby.
## Hidden the rest of the time, so it costs nothing. The places are listed in the material.

const DURATION := 3.5

var _seconds := DURATION

@onready var _shader := material as ShaderMaterial


func _ready() -> void:
	hide()


func _process(delta: float) -> void:
	if not visible:
		return
	_seconds += delta
	_shader.set_shader_parameter(&"seconds", _seconds)
	if _seconds >= DURATION:
		hide()


## See the group "feels_puff". How far the plants feel the wave is set in the material.
func feel_puff(center: Vector2, _radius: float) -> void:
	_seconds = 0.0
	_shader.set_shader_parameter(&"center", center - global_position)
	_shader.set_shader_parameter(&"seconds", _seconds)
	show()
