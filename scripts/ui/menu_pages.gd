class_name MenuPages
extends Control
## Pages of buttons, one visible at a time, with the settings among them. The scene that uses it
## adds its own pages as children; the first one is the start. Esc leads back.

## Where "back" leads: the button that opened each page.
var _opened_by: Array[Button] = []

@onready var _settings: SettingsPage = $Settings
@onready var _controls: ControlsPage = $Controls
@onready var _move_sound: AudioStreamPlayer = $MoveSound
@onready var _press_sound: AudioStreamPlayer = $PressSound


func _ready() -> void:
	for button: Button in find_children("*", "Button", true, false):
		button.pressed.connect(_press_sound.play)
		button.focus_entered.connect(_move_sound.play)
		button.mouse_entered.connect(button.grab_focus)  # so only one button is lit
	_settings.back_pressed.connect(go_back)
	_settings.controls_pressed.connect(open.bind(_controls, _controls.back_button, _settings.controls_button))
	_controls.back_pressed.connect(go_back)


func _unhandled_input(event: InputEvent) -> void:
	if is_visible_in_tree() and event.is_action_pressed(&"ui_cancel") and go_back():
		get_viewport().set_input_as_handled()


## Shows [param page] as the first one and forgets the way that led here.
func start(page: Control, focused: Button) -> void:
	_opened_by.clear()
	_show(page, focused)


## Shows a page from which [method go_back] returns to [param opened_by].
func open(page: Control, focused: Button, opened_by: Button) -> void:
	_opened_by.append(opened_by)
	_show(page, focused)


func open_settings(opened_by: Button) -> void:
	open(_settings, _settings.first_button, opened_by)


## Returns false on the first page.
func go_back() -> bool:
	if _opened_by.is_empty():
		return false
	var button: Button = _opened_by.pop_back()
	_show(button.get_parent() as Control, button)
	return true


func _show(page: Control, focused: Button) -> void:
	for child in get_children():
		if child is Control:
			(child as Control).visible = child == page
	focused.grab_focus()
