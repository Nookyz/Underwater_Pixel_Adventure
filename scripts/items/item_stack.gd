class_name ItemStack
extends RefCounted
## Several equal items sharing one inventory bubble.

var item: ItemData
var count := 1


func _init(stack_item: ItemData) -> void:
	item = stack_item
