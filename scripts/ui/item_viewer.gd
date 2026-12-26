class_name ItemViewer
extends CanvasLayer
## Shows one item large over the game. Closes on a click outside the item or on Esc.

signal closed

const FADE_TIME := 0.22

var _view: ItemView = null
var _is_closing := false

@onready var _screen: Control = $Screen
@onready var _dim: ColorRect = $Screen/Dim


func _ready() -> void:
	hide()
	_dim.gui_input.connect(_on_dim_input)


func _unhandled_input(event: InputEvent) -> void:
	if visible and event.is_action_pressed("ui_cancel"):
		get_viewport().set_input_as_handled()
		close()


func open(item: ItemData) -> void:
	if visible:
		return
	_show_view(item)
	show()
	_screen.modulate.a = 0.0
	create_tween().tween_property(_screen, "modulate:a", 1.0, FADE_TIME)


func close() -> void:
	if _is_closing:
		return
	_is_closing = true
	var tween := create_tween()
	tween.tween_property(_screen, "modulate:a", 0.0, FADE_TIME)
	await tween.finished
	_view.queue_free()
	_view = null
	_is_closing = false
	hide()
	closed.emit()


func _show_view(item: ItemData) -> void:
	if _view:
		_view.queue_free()
	_view = item.view_scene.instantiate()
	_view.item = item
	_view.replaced.connect(_on_view_replaced)
	_screen.add_child(_view)


func _on_view_replaced(new_item: ItemData) -> void:
	if not _is_closing:
		_show_view(new_item)


func _on_dim_input(event: InputEvent) -> void:
	var click := event as InputEventMouseButton
	if click and click.pressed and click.button_index == MOUSE_BUTTON_LEFT:
		close()
