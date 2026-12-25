class_name ItemSource
extends Interactable
## Base for objects that hold one item and give it to the player once.

@export var item: ItemData
## Unique flag that remembers the item was taken.
@export var taken_flag: StringName


func is_item_taken() -> bool:
	return GameState.has_flag(taken_flag)


## Returns false when the item is gone or the inventory is full.
func give_item(from: Vector2) -> bool:
	if is_item_taken() or not GameState.can_add_item(item):
		return false
	GameState.set_flag(taken_flag)
	item_given.emit(item, from)
	return true
