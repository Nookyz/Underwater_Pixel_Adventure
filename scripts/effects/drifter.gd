class_name Drifter
extends Node2D
## Creature hovering in place: bobs slowly. The child "Glow" is optional, a halo that breathes.

const BLOCK := 3.0  ## screen pixels per art pixel

@export var travel := Vector2(24, 36)
@export var period := 9.0
@export var phase := 0.0

var _time := 0.0

@onready var _origin := position
@onready var _glow := get_node_or_null(^"Glow") as Sprite2D


func _process(delta: float) -> void:
	_time += delta
	var angle := _time / period * TAU + phase
	var offset := Vector2(sin(angle * 0.5), sin(angle)) * travel
	position = _origin + (offset / BLOCK).round() * BLOCK
	if _glow:
		_glow.modulate.a = 0.85 + 0.15 * sin(angle * 2.0)
