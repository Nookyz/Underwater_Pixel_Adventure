class_name BubbleSlot
extends Control
## One inventory bubble. Floats gently, and grows as equal items gather inside.

signal clicked
## A right click.
signal looked_at

const BOB_PX := 4.8
const BOB_SPEED := 1.8
const HOVER_TINT := Color(1.2, 1.2, 1.2)
## Distance between touching items in a stack, as a share of their width.
const PACKING := 0.95
const DRIFT_PX := 2.7
const POP_TIME := 0.12
const FRAME_TIME := 0.06
## Between a burst and the new bubble.
const EMPTY_TIME := 0.22
const HOPS: Array[float] = [24.0, 15.0, 9.0]
const HOP_TIME := 0.14
const HELD_TINT := Color(1.35, 1.35, 1.2)
## The item itself is at the cursor; its bubble keeps a shadow of it.
const HELD_ICON_TINT := Color(1, 1, 1, 0.3)

@export var empty_texture: Texture2D
## Bubbles for 1, 2, 3... items, each a bit larger. Drawn, never scaled.
@export var full_textures: Array[Texture2D]
@export var burst_textures: Array[Texture2D]
## An empty bubble growing from tiny to a bit too large.
@export var grow_textures: Array[Texture2D]

## Offsets the floating so neighbors do not move in step.
var phase := 0.0
var stack: ItemStack = null
## The player has chosen this item and carries it at the cursor.
var is_held := false

var _is_popping := false
var _is_bursting := false
var _burst_frame: Texture2D = null
var _hop_height := 0.0

@onready var _grow_sound: AudioStreamPlayer = $GrowSound


func _ready() -> void:
	mouse_entered.connect(func() -> void: modulate = HOVER_TINT)
	mouse_exited.connect(func() -> void: modulate = Color.WHITE)
	show_stack(null)


func _gui_input(event: InputEvent) -> void:
	var click := event as InputEventMouseButton
	if click == null or not click.pressed:
		return
	if click.button_index == MOUSE_BUTTON_LEFT:
		clicked.emit()
	elif click.button_index == MOUSE_BUTTON_RIGHT:
		looked_at.emit()


func _process(_delta: float) -> void:
	queue_redraw()


func _draw() -> void:
	var time := Time.get_ticks_msec() / 1000.0
	var center := size / 2.0
	center.y += roundf(sin(time * BOB_SPEED + phase) * BOB_PX)
	center.y += roundf(_hop_height / 3.0) * 3.0
	if _is_bursting:
		if _burst_frame:
			_draw_centered(_burst_frame, center)
		return
	_draw_centered(_get_bubble(_is_popping), center, HELD_TINT if is_held else Color.WHITE)
	var tint := HELD_ICON_TINT if is_held else Color.WHITE
	if stack == null:
		return
	if stack.count == 1:
		_draw_centered(stack.item.icon, center, tint)
		return
	var icon := stack.item.stack_icon
	var offsets := _pack(stack.count, icon.get_width() * PACKING / 2.0)
	for i in offsets.size():
		var angle := time * 1.3 + i * 2.4
		var drift := Vector2(cos(angle), sin(angle * 0.8)) * DRIFT_PX
		_draw_centered(icon, center + offsets[i] + drift, tint)


## Pass null to empty the bubble.
func show_stack(new_stack: ItemStack) -> void:
	stack = new_stack
	size = _get_bubble().get_size()
	mouse_default_cursor_shape = CURSOR_POINTING_HAND if stack else CURSOR_ARROW


## Swells for a moment, when something lands inside.
func pop() -> void:
	_is_popping = true
	await get_tree().create_timer(POP_TIME).timeout
	_is_popping = false


## Draws attention to the item. Downward: the row hangs near the top of the screen.
func hop() -> void:
	var tween := create_tween()
	for height in HOPS:
		tween.tween_property(self, "_hop_height", height, HOP_TIME).set_trans(
			Tween.TRANS_QUAD
		).set_ease(Tween.EASE_OUT)
		tween.tween_property(self, "_hop_height", 0.0, HOP_TIME).set_trans(
			Tween.TRANS_QUAD
		).set_ease(Tween.EASE_IN)


## The last item has left: the bubble bursts, and a new empty one grows in its place.
func burst() -> void:
	_is_bursting = true
	for texture in burst_textures:
		_burst_frame = texture
		await get_tree().create_timer(FRAME_TIME).timeout
	_burst_frame = null
	await get_tree().create_timer(EMPTY_TIME).timeout
	await grow()


## A new bubble appears.
func grow() -> void:
	_is_bursting = true
	_grow_sound.play()
	for texture in grow_textures:
		_burst_frame = texture
		await get_tree().create_timer(FRAME_TIME).timeout
	_is_bursting = false


## Whether an animation is running that must come to its end.
func is_changing() -> bool:
	return _is_bursting or _is_popping


func _get_bubble(swollen := false) -> Texture2D:
	if stack == null:
		return empty_texture
	var index := stack.count - 1 + (2 if swollen else 0)
	return full_textures[mini(index, full_textures.size() - 1)]


func _draw_centered(texture: Texture2D, center: Vector2, tint := Color.WHITE) -> void:
	draw_texture(texture, (center - texture.get_size() / 2.0).round(), tint)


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
