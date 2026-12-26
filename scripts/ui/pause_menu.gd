class_name PauseMenu
extends CanvasLayer
## Stops the game and dims it: go on, settings, or leave for the main menu.
## The progress is saved all the time, so leaving needs no question.

const MENU_SCENE := "res://scenes/menu/main_menu.tscn"
const FADE_TIME := 0.18

var _is_busy := false

@onready var _screen: Control = $Screen
@onready var _pages: MenuPages = $Screen/Pages
@onready var _main: VBoxContainer = $Screen/Pages/Main
@onready var _resume: Button = $Screen/Pages/Main/Resume
@onready var _settings: Button = $Screen/Pages/Main/Settings
@onready var _fade: ScreenFade = $FadeLayer


func _ready() -> void:
	hide()
	_resume.pressed.connect(close)
	_settings.pressed.connect(_pages.open_settings.bind(_settings))
	($Screen/Pages/Main/Leave as Button).pressed.connect(_leave)


func _unhandled_input(event: InputEvent) -> void:
	if visible and event.is_action_pressed(&"ui_cancel"):
		get_viewport().set_input_as_handled()
		close()


func open() -> void:
	if visible:
		return
	get_tree().paused = true
	show()
	_pages.start(_main, _resume)
	_fade_screen(0.0, 1.0)


func close() -> void:
	if _is_busy:
		return
	_is_busy = true
	await _fade_screen(1.0, 0.0).finished
	_is_busy = false
	hide()
	get_tree().paused = false


func _leave() -> void:
	if _is_busy:
		return
	_is_busy = true
	await _fade.close()
	var tree := get_tree()
	tree.change_scene_to_file(MENU_SCENE)
	tree.paused = false


func _fade_screen(from: float, to: float) -> Tween:
	_screen.modulate.a = from
	var tween := create_tween()
	tween.tween_property(_screen, "modulate:a", to, FADE_TIME)
	return tween
