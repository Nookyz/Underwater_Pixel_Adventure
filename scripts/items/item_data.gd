class_name ItemData
extends Resource
## An item the player can carry. One .tres per item in resources/items/.

## Folder and file name pattern of every item resource.
const PATH := "res://resources/items/%s.tres"

## Unique and permanent: saves refer to it. Must match the file name.
@export var id: StringName
@export var icon: Texture2D
## How many share one bubble. 1 means unique: it can never be collected twice.
@export var max_stack := 1
## Smaller picture for items that share a bubble.
@export var stack_icon: Texture2D
## An ItemView that shows the item large. Empty: a click in the inventory does nothing.
@export var view_scene: PackedScene


static func exists(item_id: StringName) -> bool:
	return ResourceLoader.exists(PATH % item_id)


static func from_id(item_id: StringName) -> ItemData:
	var item := load(PATH % item_id) as ItemData
	if item == null:
		push_error("Unknown item: %s" % item_id)
	return item


## Names what the hero says about it, see [Remarks].
func get_text_id() -> String:
	return "ITEM_" + String(id).to_upper()


## See [method Remarks.tell].
func tell_remark() -> String:
	return Remarks.tell(get_text_id())
