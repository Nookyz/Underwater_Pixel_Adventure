extends Node2D
## The first screen: title, start, settings and quit over a living sea. The hero waits here too
## and swims off into the game.

const GAME_SCENE := "res://scenes/main/main.tscn"
const APPEAR_TIME := 0.45
const APPEAR_DELAY := 0.12
const HIDE_TIME := 0.3
## The hero is on its way for this long before the screen darkens.
const LEAVE_TIME := 1.9

var _is_leaving := false

@onready var _player: Player = $Player
@onready var _way_out: Marker2D = $WayOut
@onready var _fade: ScreenFade = $FadeLayer
@onready var _title: Sprite2D = $UI/Title/Picture
@onready var _pages: MenuPages = $UI/Pages
@onready var _main: VBoxContainer = $UI/Pages/Main
@onready var _continue: Button = $UI/Pages/Main/Continue
@onready var _play: Button = $UI/Pages/Main/Play
@onready var _settings: Button = $UI/Pages/Main/Settings
@onready var _new_game: VBoxContainer = $UI/Pages/NewGame
@onready var _cancel: Button = $UI/Pages/NewGame/Cancel


func _ready() -> void:
	ResourceLoader.load_threaded_request(GAME_SCENE)
	_player.puffed_up.connect(_on_player_puffed_up)
	_continue.visible = SaveGame.load_progress()
	if _continue.visible:
		_play.text = "MENU_NEW_GAME"
		_play.pressed.connect(_pages.open.bind(_new_game, _cancel, _play))
	else:
		_play.pressed.connect(_start)
	_continue.pressed.connect(_start)
	_settings.pressed.connect(_pages.open_settings.bind(_settings))
	($UI/Pages/Main/Quit as Button).pressed.connect(get_tree().quit)
	_cancel.pressed.connect(_pages.go_back)
	($UI/Pages/NewGame/Confirm as Button).pressed.connect(_start_over)
	_pages.start(_main, _continue if _continue.visible else _play)
	_fade.open()
	_appear()


## Title first, then one button after another.
func _appear() -> void:
	var parts: Array[CanvasItem] = [_title]
	for button: Button in _main.get_children():
		if button.visible:
			parts.append(button)
	for i in parts.size():
		parts[i].modulate.a = 0.0
		create_tween().tween_property(parts[i], "modulate:a", 1.0, APPEAR_TIME).set_delay(0.3 + i * APPEAR_DELAY)


## The old progress is overwritten only when the new game begins.
func _start_over() -> void:
	if not _is_leaving:
		GameState.reset()
		_start()


func _start() -> void:
	if _is_leaving:
		return
	_is_leaving = true
	for part: CanvasItem in [_pages, _title]:
		create_tween().tween_property(part, "modulate:a", 0.0, HIDE_TIME)
	_player.swim_to(_way_out.position)
	await get_tree().create_timer(HIDE_TIME).timeout
	_pages.hide()
	await get_tree().create_timer(LEAVE_TIME - HIDE_TIME).timeout
	await _fade.close()
	get_tree().change_scene_to_packed(ResourceLoader.load_threaded_get(GAME_SCENE))


func _on_player_puffed_up(center: Vector2, radius: float) -> void:
	get_tree().call_group(&"feels_puff", &"feel_puff", center, radius)
