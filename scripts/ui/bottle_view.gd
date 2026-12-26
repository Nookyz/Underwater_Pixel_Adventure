extends ItemView
## The corked bottle. A click pulls the cork, and the bottle turns into what is inside.

const BOB_PX := 6.0
const BOB_SPEED := 1.6
## Direction of the neck in the drawing.
const NECK := Vector2(0.935, -0.354)
const TUG_PX := 9.0
const CORK_FLIGHT := Vector2(330, -240)
const SCROLL_WAY := 510.0

@export var contents: ItemData
@export var empty_texture: Texture2D

var _is_opened := false

@onready var _float: Node2D = $Float
@onready var _bottle: Sprite2D = $Float/Bottle
@onready var _cork: Sprite2D = $Float/Cork
@onready var _scroll: Sprite2D = $Float/Scroll
@onready var _bubbles: GPUParticles2D = $Float/Bubbles
@onready var _cork_sound: AudioStreamPlayer = $CorkSound


func _process(_delta: float) -> void:
	_float.position.y = roundf(sin(Time.get_ticks_msec() / 1000.0 * BOB_SPEED) * BOB_PX)


func _gui_input(event: InputEvent) -> void:
	var click := event as InputEventMouseButton
	if click and click.pressed and click.button_index == MOUSE_BUTTON_LEFT and not _is_opened:
		_open()


func _open() -> void:
	_is_opened = true
	mouse_default_cursor_shape = CURSOR_ARROW
	# At once: closing the view during the animation must not lose the contents.
	GameState.replace_item(item.id, contents)
	var tug := create_tween()
	for i in 2:
		tug.tween_property(_cork, "position", NECK * TUG_PX, 0.09).as_relative()
		tug.tween_property(_cork, "position", -NECK * TUG_PX * 0.6, 0.07).as_relative()
	await tug.finished
	_cork_sound.play()
	_bubbles.restart()
	_bottle.texture = empty_texture
	_scroll.show()
	var flight := create_tween().set_parallel()
	flight.tween_property(_cork, "position:x", CORK_FLIGHT.x, 0.7).as_relative()
	flight.tween_property(_cork, "position:y", CORK_FLIGHT.y, 0.7).as_relative().set_trans(
		Tween.TRANS_QUAD
	).set_ease(Tween.EASE_OUT)
	flight.tween_property(_cork, "modulate:a", 0.0, 0.25).set_delay(0.45)
	flight.tween_property(_scroll, "position", NECK * SCROLL_WAY, 0.6).as_relative().set_trans(
		Tween.TRANS_CUBIC
	).set_ease(Tween.EASE_OUT).set_delay(0.15)
	await flight.finished
	var center := create_tween().set_parallel()
	center.tween_property(_bottle, "modulate:a", 0.0, 0.3)
	center.tween_property(_scroll, "position", size / 2.0, 0.4).set_trans(Tween.TRANS_SINE)
	await center.finished
	replaced.emit(contents)
