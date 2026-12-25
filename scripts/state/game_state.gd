extends Node
## Everything that must survive leaving a room or saving the game.
## Holds plain data only, keyed by stable IDs.

signal items_changed

const VERSION := 1
const CAPACITY := 6

var _items: Array[StringName] = []
var _flags: Dictionary[StringName, bool] = {}


func get_items() -> Array[StringName]:
	return _items.duplicate()


func can_add_item(item: ItemData) -> bool:
	return _items.size() < CAPACITY and (item.allow_duplicates or item.id not in _items)


func add_item(item: ItemData) -> bool:
	if not can_add_item(item):
		return false
	_items.append(item.id)
	items_changed.emit()
	return true


## Removes one copy.
func remove_item(item_id: StringName) -> bool:
	if item_id not in _items:
		return false
	_items.erase(item_id)
	items_changed.emit()
	return true


func has_flag(flag: StringName) -> bool:
	return _flags.get(flag, false)


func set_flag(flag: StringName) -> void:
	_flags[flag] = true


func to_dict() -> Dictionary:
	return {
		"version": VERSION,
		"items": _items.map(func(id: StringName) -> String: return String(id)),
		"flags": _flags.keys().map(func(id: StringName) -> String: return String(id)),
	}


func from_dict(data: Dictionary) -> void:
	if data.get("version") != VERSION:
		push_error("Unsupported save version: %s" % data.get("version"))
		return
	_items.clear()
	for id: String in data.get("items", []):
		_items.append(StringName(id))
	_flags.clear()
	for flag: String in data.get("flags", []):
		_flags[StringName(flag)] = true
	items_changed.emit()
