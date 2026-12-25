class_name BubbleSlot
extends Control
## One inventory bubble. Floats gently and shows at most one item.

const BOB_PX := 1.6
const BOB_SPEED := 1.8
const HOVER_TINT := Color(1.2, 1.2, 1.2)

@export var empty_texture: Texture2D
@export var full_texture: Texture2D

## Offsets the floating so neighbors do not move in step.
var phase := 0.0

@onready var _body: Control = $Body
@onready var _bubble: TextureRect = $Body/Bubble
@onready var _icon: TextureRect = $Body/Icon


func _ready() -> void:
	mouse_entered.connect(func() -> void: modulate = HOVER_TINT)
	mouse_exited.connect(func() -> void: modulate = Color.WHITE)


func _process(_delta: float) -> void:
	var time := Time.get_ticks_msec() / 1000.0
	_body.position.y = roundf(sin(time * BOB_SPEED + phase) * BOB_PX)


## Pass null to empty the bubble.
func show_item(item: ItemData) -> void:
	_icon.texture = item.icon if item else null
	_bubble.texture = full_texture if item else empty_texture
