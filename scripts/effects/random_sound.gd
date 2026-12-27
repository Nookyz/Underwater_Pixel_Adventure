class_name RandomSound
extends AudioStreamPlayer
## Repeats a sound after random pauses, each time a little higher or lower.

@export var pause_min := 6.0
@export var pause_max := 16.0
@export var pitch_spread := 0.2


func _ready() -> void:
	finished.connect(_wait_and_play)
	_wait_and_play()


func _wait_and_play() -> void:
	# A tween of this node stops together with it when the room is left.
	var tween := create_tween()
	tween.tween_interval(randf_range(pause_min, pause_max))
	tween.tween_callback(_play_varied)


func _play_varied() -> void:
	pitch_scale = randf_range(1.0 - pitch_spread, 1.0 + pitch_spread)
	play()
