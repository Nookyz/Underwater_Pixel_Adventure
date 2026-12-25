class_name InventoryUI
extends CanvasLayer
## Row of floating bubbles that mirrors the items in GameState.

const SLOT_SCENE := preload("res://scenes/ui/bubble_slot.tscn")
const SLOT_STEP := 38.0
const HIDDEN_OFFSET := 64.0
const FLIGHT_TIME := 0.75
const FLIGHT_ARC := 70.0
const AUTO_CLOSE_DELAY := 2.2

var _is_open := false
var _slots: Array[BubbleSlot] = []
## Newest items still flying toward their bubbles; not drawn in them yet.
var _in_flight := 0
var _row_tween: Tween

@onready var _toggle: TextureButton = $Toggle
@onready var _row: Control = $Row
@onready var _pop_sound: AudioStreamPlayer = $PopSound
@onready var _pickup_sound: AudioStreamPlayer = $PickupSound
@onready var _auto_close: Timer = $AutoClose


func _ready() -> void:
	for i in GameState.CAPACITY:
		var slot: BubbleSlot = SLOT_SCENE.instantiate()
		slot.phase = i * 0.9
		slot.position = Vector2(i * SLOT_STEP, HIDDEN_OFFSET)
		_row.add_child(slot)
		_slots.append(slot)
	_row.hide()
	_toggle.pressed.connect(_on_toggle_pressed)
	_auto_close.timeout.connect(set_open.bind(false))
	GameState.items_changed.connect(_refresh)
	_refresh()


func set_open(open: bool) -> void:
	_auto_close.stop()
	if open == _is_open:
		return
	_is_open = open
	_row.show()
	if _row_tween:
		_row_tween.kill()
	_row_tween = create_tween().set_parallel()
	for i in _slots.size():
		var target := 0.0 if open else HIDDEN_OFFSET
		var order := i if open else _slots.size() - 1 - i
		_row_tween.tween_property(_slots[i], "position:y", target, 0.32).set_delay(
			order * 0.035
		).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT if open else Tween.EASE_IN)
	if not open:
		_row_tween.chain().tween_callback(_row.hide)


## Adds the item and shows it flying from [param from] into its bubble.
func collect(item: ItemData, from: Vector2) -> void:
	var opened_here := not _is_open or not _auto_close.is_stopped()
	_in_flight += 1
	if not GameState.add_item(item):
		_in_flight -= 1
		return
	set_open(true)
	_pickup_sound.play()
	var slot := GameState.get_items().size() - 1
	var target := _row.position + Vector2(slot * SLOT_STEP, 0.0) + _slots[slot].size / 2.0
	var flying := Sprite2D.new()
	flying.texture = item.icon
	flying.position = from
	add_child(flying)
	var path := func(t: float) -> void:
		var arc := Vector2.UP * FLIGHT_ARC * 4.0 * t * (1.0 - t)
		flying.position = (from.lerp(target, t) + arc).round()
	var tween := create_tween()
	tween.tween_method(path, 0.0, 1.0, FLIGHT_TIME).set_trans(Tween.TRANS_SINE)
	await tween.finished
	flying.queue_free()
	_in_flight -= 1
	_pop_sound.play()
	_refresh()
	if opened_here:
		_auto_close.start(AUTO_CLOSE_DELAY)


func _refresh() -> void:
	var items := GameState.get_items()
	var landed := items.size() - _in_flight
	for i in _slots.size():
		_slots[i].show_item(ItemData.from_id(items[i]) if i < landed else null)


func _on_toggle_pressed() -> void:
	_pop_sound.play()
	set_open(not _is_open)
