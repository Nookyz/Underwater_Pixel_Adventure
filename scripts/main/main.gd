extends Node2D
## The game itself, opened from the main menu. Joins the rooms, the inventory, the item viewer and
## the pause, and saves the progress after every change.

## The item that the key "open_map" shows, once the player has it.
const MAP_ITEM := &"treasure_map"
## Followed by the ID of an item: the hero has already spoken about it.
const REMARKED_FLAG := "remarked.%s"

## The face the hero makes for each remark.
@export var moods: RemarkMoods

var _is_new_game := false

@onready var _rooms: RoomLoader = $Rooms
@onready var _inventory: InventoryUI = $InventoryUI
@onready var _viewer: ItemViewer = $ItemViewer
@onready var _pause: PauseMenu = $PauseMenu
@onready var _save_bubble: SaveBubble = $Hud/SaveBubble
@onready var _speech: SpeechBubble = $Hud/SpeechBubble
@onready var _dialogue: Dialogue = $Hud/Dialogue


## Before the first room is entered and the game stops being new.
func _enter_tree() -> void:
	_is_new_game = GameState.current_room == &""


func _ready() -> void:
	_rooms.item_given.connect(_on_item_given)
	_rooms.items_paid.connect(_inventory.hand_over)
	_rooms.item_suggested.connect(_inventory.suggest)
	_rooms.object_used.connect(_inventory.release_item)
	_rooms.remark_made.connect(_say)
	_rooms.speech_made.connect(_say_as)
	_rooms.room_left.connect(_speech.stop)
	_rooms.talk_started.connect(_on_talk_started)
	_rooms.view_requested.connect(_viewer.open)
	_inventory.remark_made.connect(_say)
	_speech.syllable_spoken.connect(_move_mouth)
	_speech.hidden.connect(func() -> void: _rooms.get_player().show_mood(RemarkMoods.Mood.CALM))
	_inventory.held_item_changed.connect(_rooms.hold_item)
	_inventory.view_requested.connect(_viewer.open)
	_viewer.closed.connect(_inventory.resume_auto_close)
	($Hud/GearButton as BaseButton).pressed.connect(_open_pause)
	# Deferred: taking an item sets a flag and fills a bubble, and both belong in one save.
	GameState.changed.connect(_save, CONNECT_DEFERRED)
	SaveGame.save_progress()
	if _is_new_game:  # the first words, once the hero has swum in
		_rooms.get_player().destination_reached.connect(func() -> void: _say("SAY_NEW_GAME"), CONNECT_ONE_SHOT)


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
		if _dialogue.visible:  # the hero does not interrupt
			await _dialogue.hidden
		var remark := item.tell_remark()
		if remark:
			_say(remark)


func _on_talk_started(talk: DialogueData, talker: Talker) -> void:
	_speech.stop(true)
	_dialogue.start(talk, talker)


## [param key] is one of localization/remarks.csv. Nobody talks into a talk.
func _say(key: String) -> void:
	if _dialogue.visible:
		return
	var player := _rooms.get_player()
	_speech.say(tr(key), player)
	player.show_mood(moods.get_mood(key))


func _say_as(key: String, speaker: Node2D) -> void:
	if not _dialogue.visible:
		_rooms.get_player().show_mood(RemarkMoods.Mood.CALM)
		_speech.say(tr(key), speaker)


func _move_mouth() -> void:
	if _speech.is_spoken_by(_rooms.get_player()):
		_rooms.get_player().say_syllable()


func _open_pause() -> void:
	_inventory.release_item()
	_speech.stop(true)
	_pause.open(_rooms.get_player())
