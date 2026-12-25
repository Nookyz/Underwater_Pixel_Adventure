class_name Drifter
extends Node2D
## Glowing creature hovering in place: bobs slowly, its halo breathes.

const BLOCK := 3.0  ## screen pixels per art pixel

@export var travel := Vector2(24, 36)
@export var period := 9.0
@export var phase := 0.0

var _time := 0.0

@onready var _origin := position
@onready var _glow: Sprite2D = $Glow


func _process(delta: float) -> void:
	_time += delta
	var angle := _time / period * TAU + phase
	var offset := Vector2(sin(angle * 0.5), sin(angle)) * travel
	position = _origin + (offset / BLOCK).round() * BLOCK
	_glow.modulate.a = 0.85 + 0.15 * sin(angle * 2.0)
