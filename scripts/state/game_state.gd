extends Node
## Everything that must survive leaving a room or saving the game.
## Holds plain data only, keyed by stable IDs.

signal items_changed
## Anything at all has changed, items too.
signal changed

## Followed by the ID of a room.
const VISITED_FLAG := "visited.%s"
const VERSION := 1
## The most bubbles there can be; [InventoryUI] shows only as many as are needed. Stacked items share one.
## The final number is not decided yet; 15 small ones fit beside each other on the screen.
const CAPACITY := 12

## ID of the room the player is in.
var current_room := &""

var _items: Array[StringName] = []
var _flags: Dictionary[StringName, bool] = {}


func _ready() -> void:
	items_changed.connect(changed.emit)


func get_items() -> Array[StringName]:
	return _items.duplicate()


## Items grouped by bubble, in the order they were found.
## [param skip_newest] leaves out that many of the latest items.
func get_stacks(skip_newest := 0) -> Array[ItemStack]:
	var stacks: Array[ItemStack] = []
	for id in _items.slice(0, _items.size() - skip_newest):
		var open_stack: ItemStack = null
		for stack in stacks:
			if stack.item.id == id and stack.count < stack.item.max_stack:
				open_stack = stack
		if open_stack:
			open_stack.count += 1
		else:
			stacks.append(ItemStack.new(ItemData.from_id(id)))
	return stacks


func can_add_item(item: ItemData) -> bool:
	var owned := _items.count(item.id)
	if item.max_stack == 1 and owned > 0:
		return false
	var fits_in_stack := owned % item.max_stack != 0
	return fits_in_stack or get_stacks().size() < CAPACITY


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


## Puts another item in the same place, when one thing turns into another.
func replace_item(old_id: StringName, new_item: ItemData) -> bool:
	var index := _items.find(old_id)
	if index < 0:
		return false
	_items[index] = new_item.id
	items_changed.emit()
	return true


func enter_room(room_id: StringName) -> void:
	current_room = room_id
	set_flag(VISITED_FLAG % room_id)
	changed.emit()


func has_visited(room_id: StringName) -> bool:
	return has_flag(VISITED_FLAG % room_id)


func has_flag(flag: StringName) -> bool:
	return _flags.get(flag, false)


func set_flag(flag: StringName) -> void:
	if has_flag(flag):
		return
	_flags[flag] = true
	changed.emit()


## Back to the very beginning.
func reset() -> void:
	current_room = &""
	_items.clear()
	_flags.clear()
	items_changed.emit()


func to_dict() -> Dictionary:
	return {
		"version": VERSION,
		"room": String(current_room),
		"items": _items.map(func(id: StringName) -> String: return String(id)),
		"flags": _flags.keys().map(func(id: StringName) -> String: return String(id)),
	}


## Returns false and changes nothing if the data cannot be used.
func from_dict(data: Dictionary) -> bool:
	if not (data.get("items") is Array and data.get("flags") is Array):
		return false
	if data.get("version") != VERSION:
		push_warning("Unsupported save version: %s" % data.get("version"))
		return false
	current_room = StringName(str(data.get("room", "")))
	_items.clear()
	for id in data["items"]:
		if ItemData.exists(str(id)):
			_items.append(StringName(str(id)))
		else:
			push_warning("The saved item %s is not in the game any more" % id)
	_flags.clear()
	for flag in data["flags"]:
		_flags[StringName(str(flag))] = true
	items_changed.emit()
	return true
