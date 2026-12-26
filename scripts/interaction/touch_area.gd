class_name TouchArea
extends Interactable
## Makes its parent answer a click: a fish, a jellyfish. Give it as a child and
## connect [signal touched]. Its click shapes are made from the parent's sprites,
## unless it has a shape of its own, so it moves with them. The player does not swim here.

signal touched

## Extra room around each sprite; small fish are hard to hit.
const MARGIN := 14.0

@onready var _parent := get_parent() as Node2D
@onready var _parent_color := _parent.modulate


func _ready() -> void:
	super()
	if get_child_count() == 0:
		for node in _parent.get_children():
			var sprite := node as AnimatedSprite2D
			if sprite:
				_add_shape(sprite)
	clicked.connect(func(_self: Interactable) -> void: interact())


func _interact() -> void:
	touched.emit()


func _set_hovered(hovered: bool) -> void:
	super(hovered)
	modulate = Color.WHITE
	_parent.modulate = _parent_color * (HOVER_TINT if hovered else Color.WHITE)


func _add_shape(sprite: AnimatedSprite2D) -> void:
	var rectangle := RectangleShape2D.new()
	var picture := sprite.sprite_frames.get_frame_texture(sprite.animation, 0)
	rectangle.size = picture.get_size() + Vector2.ONE * MARGIN * 2.0
	var shape := CollisionShape2D.new()
	shape.shape = rectangle
	shape.position = sprite.position
	add_child(shape)
