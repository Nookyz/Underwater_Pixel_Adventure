extends ColorRect
## Lets the corals and plants behind it swing after the hero has puffed up nearby.
## Hidden the rest of the time, so it costs nothing, unless [member always_on] is set.
## The places are listed in the material.

const DURATION := 3.5

## For a material that also moves the plants without a wave (idle_px).
@export var always_on := false

var _seconds := DURATION

@onready var _shader := material as ShaderMaterial


func _ready() -> void:
	visible = always_on


func _process(delta: float) -> void:
	if _seconds >= DURATION:
		return
	_seconds += delta
	_shader.set_shader_parameter(&"seconds", _seconds)
	if _seconds >= DURATION and not always_on:
		hide()


## See the group "feels_puff". How far the plants feel the wave is set in the material.
func feel_puff(center: Vector2, _radius: float) -> void:
	_seconds = 0.0
	_shader.set_shader_parameter(&"center", center - global_position)
	_shader.set_shader_parameter(&"seconds", _seconds)
	show()
