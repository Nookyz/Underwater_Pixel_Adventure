class_name BuriedItem
extends ItemSource
## An item under a heap of sand. Touching the heap only stirs it; the hero has to puff up nearby.

const FRAME_TIME := 0.05

## Unique flag that remembers the sand is gone.
@export var uncovered_flag: StringName
## From the whole heap to the hollow that stays.
@export var heap_textures: Array[Texture2D]

@onready var _heap: Sprite2D = $Heap
@onready var _item_sprite: Sprite2D = $Item
@onready var _grains: GPUParticles2D = $Grains
@onready var _trickle: GPUParticles2D = $Trickle
@onready var _air: GPUParticles2D = $Air
@onready var _sand_sound: AudioStreamPlayer = $SandSound
@onready var _trickle_sound: AudioStreamPlayer = $TrickleSound


func _ready() -> void:
	super()
	_item_sprite.visible = is_uncovered() and not is_item_taken()
	_air.emitting = not is_uncovered()
	if is_uncovered():
		_heap.texture = heap_textures.back()
	if is_item_taken():
		disable()


func is_uncovered() -> bool:
	return GameState.has_flag(uncovered_flag)


func needs_comment() -> bool:
	return not is_uncovered()


## The room calls this when the hero has puffed up. [param center] is in global coordinates.
func feel_puff(center: Vector2, radius: float) -> void:
	if is_uncovered():
		return
	if global_position.distance_to(center) <= radius:
		_uncover()
	else:
		_stir()


func _interact() -> void:
	if not is_uncovered():
		_stir()
	elif give_item(_item_sprite.global_position):
		_item_sprite.hide()
		disable()


## A few grains run down: the sand is loose.
func _stir() -> void:
	_trickle.restart()
	_trickle_sound.play()


func _uncover() -> void:
	GameState.set_flag(uncovered_flag)
	_air.emitting = false
	_grains.restart()
	_sand_sound.play()
	for texture in heap_textures:
		_heap.texture = texture
		await get_tree().create_timer(FRAME_TIME).timeout
	_item_sprite.show()


## The hero speaks of the heap first, then of what came out of it.
func _get_text_id() -> String:
	return item.get_text_id() if is_uncovered() else text_id
