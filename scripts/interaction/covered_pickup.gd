class_name CoveredPickup
extends Pickup
## An item behind something that moves aside when used. Only meanwhile can it be taken.
## Stands before its cover in the scene tree, so that the cover is drawn over it.

@export var cover: ReactingObject
## Frames of the "react" animation of the cover between which the item lies open.
@export var open_from := 0
@export var open_until := 0

## The sprite of the cover.
@onready var _cover_sprite: AnimatedSprite2D = cover.get_node("Sprite")


func _ready() -> void:
	super()
	input_pickable = false
	_cover_sprite.frame_changed.connect(_update)
	_cover_sprite.animation_changed.connect(_update)


## The cover keeps its whole shape while it moves, so it must let the clicks through.
func _update() -> void:
	var frame := _cover_sprite.frame
	var is_open := _cover_sprite.animation == &"react" and frame >= open_from and frame < open_until
	input_pickable = is_open and not is_item_taken()
	cover.input_pickable = not input_pickable


func _remove() -> void:
	super()
	cover.input_pickable = true
