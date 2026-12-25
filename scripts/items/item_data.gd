class_name ItemData
extends Resource
## An item the player can carry. One .tres per item in resources/items/.

## Folder and file name pattern of every item resource.
const PATH := "res://resources/items/%s.tres"

## Unique and permanent: saves refer to it. Must match the file name.
@export var id: StringName
@export var icon: Texture2D
## Off for story items, so they can never be collected twice.
@export var allow_duplicates := false


static func from_id(item_id: StringName) -> ItemData:
	var item := load(PATH % item_id) as ItemData
	if item == null:
		push_error("Unknown item: %s" % item_id)
	return item
