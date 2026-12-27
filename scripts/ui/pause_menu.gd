class_name PauseMenu
extends CanvasLayer
## Stops the game and dims it: go on, settings, leave for the main menu or quit.
## The progress is saved all the time, so leaving needs no question.
## The hero swims over from the room and sleeps beside the buttons until the game goes on.

const MENU_SCENE := "res://scenes/menu/main_menu.tscn"
const FADE_TIME := 0.18
const PLAYER_SCENE := preload("res://scenes/player/player.tscn")
## The hero opens its eyes for this long before the game goes on.
const WAKE_TIME := 0.45

var _is_busy := false
var _room_hero: Player = null
## Exists only while the pause is open, or it would answer to clicks and keys of the game.
var _hero: Player = null

@onready var _dim: ColorRect = $Screen/Dim
@onready var _pages: MenuPages = $Screen/Pages
@onready var _main: VBoxContainer = $Screen/Pages/Main
@onready var _resume: Button = $Screen/Pages/Main/Resume
@onready var _settings: Button = $Screen/Pages/Main/Settings
@onready var _fade: ScreenFade = $FadeLayer
@onready var _hero_place: Marker2D = $HeroPlace


func _ready() -> void:
	hide()
	_resume.pressed.connect(close)
	_settings.pressed.connect(_pages.open_settings.bind(_settings))
	($Screen/Pages/Main/Leave as Button).pressed.connect(_leave)
	($Screen/Pages/Main/Quit as Button).pressed.connect(_quit)


func _unhandled_input(event: InputEvent) -> void:
	if visible and event.is_action_pressed(&"ui_cancel"):
		get_viewport().set_input_as_handled()
		close()


## [param room_hero] is hidden meanwhile: the one beside the buttons stands for it.
func open(room_hero: Player) -> void:
	if visible:
		return
	get_tree().paused = true
	show()
	_pages.start(_main, _resume)
	_fade_screen(0.0, 1.0)
	_bring_hero(room_hero)


func close() -> void:
	if _is_busy:
		return
	_is_busy = true
	if _hero.wake_up():
		await get_tree().create_timer(WAKE_TIME).timeout
	_room_hero.show()
	var tween := _fade_screen(1.0, 0.0)
	tween.tween_property(_hero, "modulate:a", 0.0, FADE_TIME)
	await tween.finished
	_hero.queue_free()
	_is_busy = false
	hide()
	get_tree().paused = false


func _bring_hero(room_hero: Player) -> void:
	_room_hero = room_hero
	_room_hero.hide()
	_hero = PLAYER_SCENE.instantiate()
	_dim.add_sibling(_hero)  # it swims behind the buttons
	_hero.take_place_of(room_hero)
	_hero.destination_reached.connect(_hero.fall_asleep)
	_hero.swim_to(_hero_place.position, _hero_place.position + Vector2.RIGHT * 100.0)


func _leave() -> void:
	if _is_busy:
		return
	_is_busy = true
	await _fade.close()
	var tree := get_tree()
	tree.change_scene_to_file(MENU_SCENE)
	tree.paused = false


func _quit() -> void:
	if _is_busy:
		return
	_is_busy = true
	await _fade.close()
	get_tree().quit()


func _fade_screen(from: float, to: float) -> Tween:
	var tween := create_tween().set_parallel()
	for part: CanvasItem in [_dim, _pages]:
		part.modulate.a = from
		tween.tween_property(part, "modulate:a", to, FADE_TIME)
	return tween
