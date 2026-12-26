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
@onready var _main: VBoxContainer = $UI/Main
@onready var _settings: VBoxContainer = $UI/Settings
@onready var _volume: Button = $UI/Settings/Volume/Value
@onready var _fullscreen: Button = $UI/Settings/Fullscreen
@onready var _language: Button = $UI/Settings/Language
@onready var _move_sound: AudioStreamPlayer = $MoveSound
@onready var _press_sound: AudioStreamPlayer = $PressSound


func _ready() -> void:
	ResourceLoader.load_threaded_request(GAME_SCENE)
	_player.puffed_up.connect(_on_player_puffed_up)
	Settings.changed.connect(_refresh)
	_connect_buttons()
	_refresh()
	_settings.hide()
	_fade.open()
	_appear()


func _unhandled_input(event: InputEvent) -> void:
	if event.is_action_pressed(&"ui_cancel") and _settings.visible:
		_show_page(_main, $UI/Main/Settings)


func _connect_buttons() -> void:
	for button: Button in find_children("*", "Button"):
		button.pressed.connect(_press_sound.play)
		button.focus_entered.connect(_move_sound.play)
		button.mouse_entered.connect(button.grab_focus)  # so only one button is lit
	($UI/Main/Play as Button).pressed.connect(_start)
	($UI/Main/Settings as Button).pressed.connect(_show_page.bind(_settings, _volume))
	($UI/Main/Quit as Button).pressed.connect(get_tree().quit)
	($UI/Settings/Volume/Less as Button).pressed.connect(func() -> void: Settings.volume -= 1)
	($UI/Settings/Volume/More as Button).pressed.connect(func() -> void: Settings.volume += 1)
	_volume.pressed.connect(func() -> void: Settings.volume = 0 if Settings.volume else Settings.MAX_VOLUME)
	_fullscreen.pressed.connect(func() -> void: Settings.set_fullscreen(not Settings.is_fullscreen()))
	_language.pressed.connect(_choose_next_language)
	($UI/Settings/Back as Button).pressed.connect(_show_page.bind(_main, $UI/Main/Settings))


func _show_page(page: VBoxContainer, first: Button) -> void:
	_main.visible = page == _main
	_settings.visible = page == _settings
	first.grab_focus()


func _refresh() -> void:
	_volume.text = tr("SETTING_VOLUME") % Settings.volume
	_fullscreen.text = "SETTING_FULLSCREEN_ON" if Settings.is_fullscreen() else "SETTING_FULLSCREEN_OFF"


func _choose_next_language() -> void:
	var next := (Settings.LANGUAGES.find(Settings.language) + 1) % Settings.LANGUAGES.size()
	Settings.language = Settings.LANGUAGES[next]


## Title first, then one button after another.
func _appear() -> void:
	var parts: Array[CanvasItem] = [_title]
	for button: Button in _main.get_children():
		parts.append(button)
	for i in parts.size():
		parts[i].modulate.a = 0.0
		create_tween().tween_property(parts[i], "modulate:a", 1.0, APPEAR_TIME).set_delay(0.3 + i * APPEAR_DELAY)
	($UI/Main/Play as Button).grab_focus()


func _start() -> void:
	if _is_leaving:
		return
	_is_leaving = true
	for part: CanvasItem in [_main, _title]:
		create_tween().tween_property(part, "modulate:a", 0.0, HIDE_TIME)
	_player.swim_to(_way_out.position)
	await get_tree().create_timer(HIDE_TIME).timeout
	_main.hide()
	await get_tree().create_timer(LEAVE_TIME - HIDE_TIME).timeout
	await _fade.close()
	get_tree().change_scene_to_packed(ResourceLoader.load_threaded_get(GAME_SCENE))


func _on_player_puffed_up(center: Vector2, radius: float) -> void:
	get_tree().call_group(&"feels_puff", &"feel_puff", center, radius)
