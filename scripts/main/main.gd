extends Node2D
## The game itself, opened from the main menu. Joins the rooms, the inventory, the item viewer and
## the pause, and saves the progress after every change.

## The item that the key "open_map" shows, once the player has it.
const MAP_ITEM := &"treasure_map"
## Followed by the ID of an item: the hero has already spoken about it.
const REMARKED_FLAG := "remarked.%s"

@onready var _rooms: RoomLoader = $Rooms
@onready var _inventory: InventoryUI = $InventoryUI
@onready var _viewer: ItemViewer = $ItemViewer
@onready var _pause: PauseMenu = $PauseMenu
@onready var _save_bubble: SaveBubble = $Hud/SaveBubble
@onready var _speech: SpeechBubble = $Hud/SpeechBubble


func _ready() -> void:
	_rooms.item_given.connect(_on_item_given)
	_rooms.items_paid.connect(_inventory.hand_over)
	_rooms.item_suggested.connect(_inventory.suggest)
	_rooms.object_used.connect(_inventory.release_item)
	_rooms.remark_made.connect(_say)
	_rooms.room_left.connect(_speech.stop)
	_inventory.remark_made.connect(_say)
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


## The first one of a kind is worth a remark.
func _on_item_given(item: ItemData, from: Vector2) -> void:
	_inventory.collect(item, from)
	var flag := StringName(REMARKED_FLAG % item.id)
	if not GameState.has_flag(flag):
		GameState.set_flag(flag)
		if item.get_remark():
			_say(item.get_remark())


func _say(text: String) -> void:
	_speech.say(text, _rooms.get_player())


func _open_pause() -> void:
	_inventory.release_item()
	_speech.stop(true)
	_pause.open(_rooms.get_player())
