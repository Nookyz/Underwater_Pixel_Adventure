class_name Pickup
extends ItemSource
## An item lying in the room. Disappears once taken.

@onready var _sprite: Sprite2D = $Sprite


func _ready() -> void:
	super()
	if is_item_taken():
		_remove()


func _interact() -> void:
	if give_item(_sprite.global_position):
		_remove()


func _remove() -> void:
	_sprite.hide()
	disable()


func _get_text_id() -> String:
	return text_id if text_id else item.get_text_id()
