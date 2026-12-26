extends Node2D
## The game itself, opened from the main menu. Joins the rooms, the inventory, the item viewer and
## the pause, and saves the progress after every change.

## The item that the key "open_map" shows, once the player has it.
const MAP_ITEM := &"treasure_map"

@onready var _rooms: RoomLoader = $Rooms
@onready var _inventory: InventoryUI = $InventoryUI
@onready var _viewer: ItemViewer = $ItemViewer
@onready var _pause: PauseMenu = $PauseMenu
@onready var _save_bubble: SaveBubble = $Hud/SaveBubble


func _ready() -> void:
	_rooms.item_given.connect(_inventory.collect)
	_rooms.items_paid.connect(_inventory.hand_over)
	_rooms.item_suggested.connect(_inventory.suggest)
	_rooms.object_used.connect(_inventory.release_item)
	_inventory.held_item_changed.connect(_rooms.hold_item)
	_inventory.view_requested.connect(_viewer.open)
	_viewer.closed.connect(_inventory.resume_auto_close)
	($Hud/GearButton as BaseButton).pressed.connect(_open_pause)
	# Deferred: taking an item sets a flag and fills a bubble, and both belong in one save.
	GameState.changed.connect(_save, CONNECT_DEFERRED)
	SaveGame.save_progress()


func _unhandled_input(event: InputEvent) -> void:
	if event.is_action_pressed("open_map") and MAP_ITEM in GameState.get_items():
		_inventory.view_item(ItemData.from_id(MAP_ITEM))
	elif event.is_action_pressed(&"ui_cancel"):
		_open_pause()


## A method of this node, so that nothing is saved any more once the menu has replaced the game.
func _save() -> void:
	if SaveGame.save_progress():
		_save_bubble.popup()


func _open_pause() -> void:
	_inventory.release_item()
	_pause.open(_rooms.get_player())
