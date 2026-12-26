class_name BubbleSlot
extends Control
## One inventory bubble. Floats gently, and grows as equal items gather inside.

signal clicked

const BOB_PX := 4.8
const BOB_SPEED := 1.8
const HOVER_TINT := Color(1.2, 1.2, 1.2)
## Distance between touching items in a stack, as a share of their width.
const PACKING := 0.95
const DRIFT_PX := 2.7
const POP_TIME := 0.12

@export var empty_texture: Texture2D
## Bubbles for 1, 2, 3... items, each a bit larger. Drawn, never scaled.
@export var full_textures: Array[Texture2D]

## Offsets the floating so neighbors do not move in step.
var phase := 0.0
var stack: ItemStack = null

var _is_popping := false


func _ready() -> void:
	mouse_entered.connect(func() -> void: modulate = HOVER_TINT)
	mouse_exited.connect(func() -> void: modulate = Color.WHITE)
	show_stack(null)


func _gui_input(event: InputEvent) -> void:
	var click := event as InputEventMouseButton
	if click and click.pressed and click.button_index == MOUSE_BUTTON_LEFT:
		clicked.emit()


func _process(_delta: float) -> void:
	queue_redraw()


func _draw() -> void:
	var time := Time.get_ticks_msec() / 1000.0
	var center := size / 2.0
	center.y += roundf(sin(time * BOB_SPEED + phase) * BOB_PX)
	_draw_centered(_get_bubble(_is_popping), center)
	if stack == null:
		return
	if stack.count == 1:
		_draw_centered(stack.item.icon, center)
		return
	var icon := stack.item.stack_icon
	var offsets := _pack(stack.count, icon.get_width() * PACKING / 2.0)
	for i in offsets.size():
		var angle := time * 1.3 + i * 2.4
		var drift := Vector2(cos(angle), sin(angle * 0.8)) * DRIFT_PX
		_draw_centered(icon, center + offsets[i] + drift)


## Pass null to empty the bubble.
func show_stack(new_stack: ItemStack) -> void:
	stack = new_stack
	size = _get_bubble().get_size()
	var opens := stack != null and stack.item.view_scene != null
	mouse_default_cursor_shape = CURSOR_POINTING_HAND if opens else CURSOR_ARROW


## Swells for a moment, when something lands inside.
func pop() -> void:
	_is_popping = true
	await get_tree().create_timer(POP_TIME).timeout
	_is_popping = false


func _get_bubble(swollen := false) -> Texture2D:
	if stack == null:
		return empty_texture
	var index := stack.count - 1 + (2 if swollen else 0)
	return full_textures[mini(index, full_textures.size() - 1)]


func _draw_centered(texture: Texture2D, center: Vector2) -> void:
	draw_texture(texture, (center - texture.get_size() / 2.0).round())


## Centers of [param count] touching circles gathered into a round cluster.
func _pack(count: int, radius: float) -> PackedVector2Array:
	var inner := 0 if count <= 5 else (1 if count <= 9 else 2)
	var outer := count - inner
	var ring := 1.0 / sin(PI / outer)
	if inner > 0:
		ring = maxf(ring, 1.0 + inner * 0.95)
	var points := PackedVector2Array()
	for i in inner:
		points.append(Vector2(i * 2 - inner + 1, 0.0) * radius)
	for i in outer:
		points.append(Vector2.from_angle(TAU * i / outer + PI / outer) * ring * radius)
	return points
