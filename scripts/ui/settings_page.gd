class_name SettingsPage
extends VBoxContainer
## Sound, fullscreen, language and the way to the controls. The same page for the main menu and the pause.

signal back_pressed
signal controls_pressed

@onready var first_button: Button = $Volume/Value
@onready var controls_button: Button = $Controls
@onready var _fullscreen: Button = $Fullscreen
@onready var _language: Button = $Language


func _ready() -> void:
	Settings.changed.connect(_refresh)
	($Volume/Less as Button).pressed.connect(func() -> void: Settings.volume -= 1)
	($Volume/More as Button).pressed.connect(func() -> void: Settings.volume += 1)
	first_button.pressed.connect(func() -> void: Settings.volume = 0 if Settings.volume else Settings.MAX_VOLUME)
	_fullscreen.pressed.connect(func() -> void: Settings.set_fullscreen(not Settings.is_fullscreen()))
	_language.pressed.connect(_choose_next_language)
	controls_button.pressed.connect(controls_pressed.emit)
	($Back as Button).pressed.connect(back_pressed.emit)
	_refresh()


func _refresh() -> void:
	first_button.text = tr("SETTING_VOLUME") % Settings.volume
	_fullscreen.text = "SETTING_FULLSCREEN_ON" if Settings.is_fullscreen() else "SETTING_FULLSCREEN_OFF"


func _choose_next_language() -> void:
	var next := (Settings.LANGUAGES.find(Settings.language) + 1) % Settings.LANGUAGES.size()
	Settings.language = Settings.LANGUAGES[next]
