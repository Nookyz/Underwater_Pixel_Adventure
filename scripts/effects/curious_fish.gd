class_name CuriousFish
extends Node2D
## A school of small fish that gathers around the sleeping hero and rushes off when it wakes.
## Each child is a fish drawn facing right; its position is its place around the hero.

const BLOCK := 3.0  ## screen pixels per art pixel
const ROOM_WIDTH := 1920.0
## How far outside the view the fish wait.
const MARGIN := 90.0
const FIRST_DELAY := 2.5
const NEXT_DELAY := 0.45
const SWIM_SPEED := 190.0
const FLEE_SPEED := 1150.0
const BOB_PX := 7.0
## They come a little closer now and then, as if to sniff.
const SNIFF_PX := 27.0

var _spots: Array[Vector2] = []
var _tween: Tween = null
var _is_gathering := false

@onready var _swish: AudioStreamPlayer = $Swish


func _ready() -> void:
	for fish in _get_fish():
		_spots.append(fish.position)
		fish.hide()


func _process(_delta: float) -> void:
	if not _is_gathering:
		return
	var time := Time.get_ticks_msec() / 1000.0
	var fishes := _get_fish()
	for i in fishes.size():
		var sniff := maxf(sin(time * 0.8 + i * 2.3), 0.0) ** 4.0 * SNIFF_PX
		var bob := sin(time * 1.7 + i * 1.9) * BOB_PX
		fishes[i].offset = (Vector2(-signf(_spots[i].x) * sniff, bob) / BLOCK).round() * BLOCK


## [param center] is where the hero sleeps, in the coordinates of the room.
func gather(center: Vector2) -> void:
	_restart()
	_is_gathering = true
	position = center.snappedf(BLOCK)
	var fishes := _get_fish()
	for i in fishes.size():
		var fish := fishes[i]
		if not fish.visible:
			fish.position = Vector2(_get_outside(_spots[i]), _spots[i].y)
		fish.flip_h = fish.position.x > _spots[i].x
		fish.show()
		var time := fish.position.distance_to(_spots[i]) / SWIM_SPEED
		_tween.tween_method(_move.bind(fish), fish.position, _spots[i], time).set_trans(
			Tween.TRANS_SINE
		).set_ease(Tween.EASE_OUT).set_delay(FIRST_DELAY + i * NEXT_DELAY)
		_tween.tween_callback(func() -> void: fish.flip_h = _spots[i].x > 0.0).set_delay(
			FIRST_DELAY + i * NEXT_DELAY + time
		)


func scatter() -> void:
	if not _is_gathering:
		return
	_restart()
	_is_gathering = false
	var fishes := _get_fish()
	for i in fishes.size():
		var fish := fishes[i]
		var target := Vector2(_get_outside(_spots[i]), fish.position.y + _spots[i].y * 0.8)
		fish.flip_h = _spots[i].x < 0.0
		var time := fish.position.distance_to(target) / FLEE_SPEED
		_tween.tween_method(_move.bind(fish), fish.position, target, time)
		_tween.tween_callback(fish.hide).set_delay(time)
		if _is_in_view(fish):
			_swish.play()


func _restart() -> void:
	if _tween:
		_tween.kill()
	_tween = create_tween().set_parallel()


func _move(point: Vector2, fish: AnimatedSprite2D) -> void:
	fish.position = point.snappedf(BLOCK)


## Beyond the edge on the side of [param spot], seen from this node.
func _get_outside(spot: Vector2) -> float:
	return (-MARGIN if spot.x < 0.0 else ROOM_WIDTH + MARGIN) - position.x


func _is_in_view(fish: AnimatedSprite2D) -> bool:
	var x := position.x + fish.position.x
	return x > 0.0 and x < ROOM_WIDTH


func _get_fish() -> Array[AnimatedSprite2D]:
	var fishes: Array[AnimatedSprite2D] = []
	for child in get_children():
		if child is AnimatedSprite2D:
			fishes.append(child)
	return fishes
