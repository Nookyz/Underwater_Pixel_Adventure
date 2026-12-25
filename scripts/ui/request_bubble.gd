class_name RequestBubble
extends Node2D
## Speech bubble with pictures instead of words: how many items somebody
## wants, bright for the ones the player already has.

const SHOW_TIME := 3.4
const RISE_PX := 18.0
const ICON_GAP := 57.0
const MISSING_TINT := Color(0.10, 0.16, 0.36, 0.85)

@export var texture: Texture2D

var _icon: Texture2D
var _owned := 0
var _total := 0
var _tween: Tween

@onready var _origin := position


func _ready() -> void:
	hide()


func _draw() -> void:
	draw_texture(texture, (-texture.get_size() / 2.0).round())
	if _icon == null:
		return
	for i in _total:
		var center := Vector2((i - (_total - 1) / 2.0) * ICON_GAP, -12.0)
		var tint := Color.WHITE if i < _owned else MISSING_TINT
		draw_texture(_icon, (center - _icon.get_size() / 2.0).round(), tint)


func popup(item: ItemData, owned: int, total: int) -> void:
	_icon = item.icon
	_owned = owned
	_total = total
	queue_redraw()
	show()
	if _tween:
		_tween.kill()
	modulate.a = 0.0
	position = _origin + Vector2.DOWN * RISE_PX
	_tween = create_tween()
	_tween.tween_property(self, "modulate:a", 1.0, 0.15)
	_tween.parallel().tween_property(self, "position", _origin, 0.3).set_trans(
		Tween.TRANS_BACK
	).set_ease(Tween.EASE_OUT)
	_tween.tween_interval(SHOW_TIME)
	_tween.tween_property(self, "modulate:a", 0.0, 0.3)
	_tween.tween_callback(hide)
