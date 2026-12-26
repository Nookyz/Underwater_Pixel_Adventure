class_name ControlsPage
extends VBoxContainer
## Shows what the mouse buttons and keys do. A list to read: the keys cannot be changed.

signal back_pressed

@onready var back_button: Button = $Back


func _ready() -> void:
	back_button.pressed.connect(back_pressed.emit)
