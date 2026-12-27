class_name Drifter
extends Node2D
## Creature hovering in place: bobs slowly. The child "Glow" is optional, a halo that breathes.

const FLASH_TIME := 1.8
const BLOCK := 3.0  ## screen pixels per art pixel

@export var travel := Vector2(24, 36)
@export var period := 9.0
@export var phase := 0.0
## Strength of the halo at rest; 0 lights it only by [method flash].
@export_range(0.0, 1.0) var rest_glow := 1.0

var _time := 0.0
var _flash := 0.0

@onready var _origin := position
@onready var _glow := get_node_or_null(^"Glow") as Sprite2D


func _process(delta: float) -> void:
	_time += delta
	_flash = move_toward(_flash, 0.0, delta / FLASH_TIME)
	var angle := _time / period * TAU + phase
	var offset := Vector2(sin(angle * 0.5), sin(angle)) * travel
	position = _origin + (offset / BLOCK).round() * BLOCK
	if _glow:
		_glow.modulate.a = maxf(rest_glow, _flash) * (0.85 + 0.15 * sin(angle * 2.0))


## Lights up and fades again.
func flash() -> void:
	_flash = 1.0
