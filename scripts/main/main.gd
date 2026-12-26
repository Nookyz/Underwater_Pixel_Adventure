extends Node2D
## Entry scene. Joins the rooms, the inventory and the item viewer, and holds the display controls.

## Share of the usable screen a window may take, leaving room for its title bar.
const WINDOWED_SCREEN_SHARE := 0.9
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
	if event.is_action_pressed("toggle_fullscreen"):
		_toggle_fullscreen()
	elif event.is_action_pressed("open_map") and MAP_ITEM in GameState.get_items():
		_inventory.view_item(ItemData.from_id(MAP_ITEM))


func _toggle_fullscreen() -> void:
	var window := get_window()
	if window.mode == Window.MODE_FULLSCREEN:
		window.mode = Window.MODE_WINDOWED
		_fit_window(window)
	else:
		window.mode = Window.MODE_FULLSCREEN


## Uses the largest whole multiple of the base resolution, so pixels stay even.
## On screens too small for that the window shrinks to fit.
func _fit_window(window: Window) -> void:
	var base := window.content_scale_size
	var usable := DisplayServer.screen_get_usable_rect(window.current_screen)
	var available := Vector2(usable.size) * WINDOWED_SCREEN_SHARE
	var ratio := minf(available.x / base.x, available.y / base.y)
	window.size = Vector2i(Vector2(base) * (floorf(ratio) if ratio >= 1.0 else ratio))
	window.position = usable.position + (usable.size - window.size) / 2
