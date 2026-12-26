extends Node2D
## The game itself, opened from the main menu. Joins the rooms, the inventory and the item viewer.

## The item that the key "open_map" shows, once the player has it.
const MAP_ITEM := &"treasure_map"

@onready var _rooms: RoomLoader = $Rooms
@onready var _inventory: InventoryUI = $InventoryUI
@onready var _viewer: ItemViewer = $ItemViewer


func _ready() -> void:
	_rooms.item_given.connect(_inventory.collect)
	_rooms.items_paid.connect(_inventory.hand_over)
	_rooms.item_suggested.connect(_inventory.suggest)
	_rooms.object_used.connect(_inventory.release_item)
	_inventory.held_item_changed.connect(_rooms.hold_item)
	_inventory.view_requested.connect(_viewer.open)
	_viewer.closed.connect(_inventory.resume_auto_close)


func _unhandled_input(event: InputEvent) -> void:
	if event.is_action_pressed("open_map") and MAP_ITEM in GameState.get_items():
		_inventory.view_item(ItemData.from_id(MAP_ITEM))
