class_name InventoryUI
extends CanvasLayer
## Row of floating bubbles that mirrors the items in GameState. It grows with them: one bubble is always free,
## up to [constant GameState.CAPACITY]. A click on an item takes it
## in hand: it follows the cursor until it is used on something or put back.

## This item should be shown large.
signal view_requested(item: ItemData)
## Null when the hand is empty again.
signal held_item_changed(item: ItemData)
## The hero has something to say about an item.
signal remark_made(key: String)

const SLOT_SCENE := preload("res://scenes/ui/bubble_slot.tscn")
const SLOT_GAP := 15.0
## The row is never shorter than this.
const FEWEST_SLOTS := 3
## Far enough up to hide the largest bubble.
const HIDDEN_OFFSET := -210.0
const FLIGHT_TIME := 0.75
const FLIGHT_ARC := 210.0
const AUTO_CLOSE_DELAY := 2.2
## Longer than after a pickup: the player has to see the hint and react.
const SUGGESTION_TIME := 6.0
## From the tip of the cursor to the middle of the held item.
const HELD_OFFSET := Vector2(48, 51)
## Long enough to see every item land; the crab's animation `receive` counts on it.
const HAND_OVER_GAP := 0.42

var _is_open := false
var _slots: Array[BubbleSlot] = []
## Newest items still flying toward their bubbles; not drawn in them yet.
var _in_flight := 0
## Which stack floats in which bubble, as "id#number". Items keep their bubble when others leave.
var _places: Array[String] = []
var _held_item: ItemData = null
var _row_tween: Tween

@onready var _held_icon: Sprite2D = $HeldIcon
@onready var _toggle: TextureButton = $Toggle
@onready var _row: Control = $Row
@onready var _pop_sound: AudioStreamPlayer = $PopSound
@onready var _pickup_sound: AudioStreamPlayer = $PickupSound
@onready var _auto_close: Timer = $AutoClose


func _ready() -> void:
	_row.hide()
	_held_icon.hide()
	_toggle.pressed.connect(_on_toggle_pressed)
	_auto_close.timeout.connect(set_open.bind(false))
	GameState.items_changed.connect(_refresh)
	_refresh()


func _process(_delta: float) -> void:
	if _held_item:
		_held_icon.position = (_held_icon.get_global_mouse_position() + HELD_OFFSET).round()


func _input(event: InputEvent) -> void:
	if _held_item == null:
		return
	var click := event as InputEventMouseButton
	var is_right_click := click and click.pressed and click.button_index == MOUSE_BUTTON_RIGHT
	if is_right_click or event.is_action_pressed(&"ui_cancel"):
		release_item()
		get_viewport().set_input_as_handled()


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
		var target := _get_slot_y()
		var order := i if open else _slots.size() - 1 - i
		_row_tween.tween_property(_slots[i], "position:y", target, 0.32).set_delay(
			order * 0.035
		).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT if open else Tween.EASE_IN)
	if not open:
		_row_tween.chain().tween_callback(_put_away)


## Puts the held item back into its bubble.
func release_item() -> void:
	if _held_item:
		_hold(null)


## Asks to show [param item] large. The row waits until it is closed again.
func view_item(item: ItemData) -> void:
	release_item()
	_auto_close.paused = true
	view_requested.emit(item)


## Lets the row close by itself again, after it waited for a clicked item.
func resume_auto_close() -> void:
	_auto_close.paused = false


## Adds the item and shows it flying from [param from] into its bubble.
func collect(item: ItemData, from: Vector2) -> void:
	var opened_here := not _is_open or not _auto_close.is_stopped()
	_in_flight += 1
	if not GameState.add_item(item):
		_in_flight -= 1
		return
	set_open(true)
	_pickup_sound.play()
	var slot := _slots[_find_newest_slot(item)]
	var target := _row.position + Vector2(slot.position.x, 0.0) + slot.size / 2.0
	await _fly(item.icon, from, target)
	_in_flight -= 1
	_pop_sound.play()
	_refresh()
	slot.pop()
	if opened_here:
		_auto_close.start(AUTO_CLOSE_DELAY)


## Opens the row and lets the bubble of [param item] hop: this one could be used here.
func suggest(item: ItemData) -> void:
	var opened_here := not _is_open or not _auto_close.is_stopped()
	set_open(true)
	if _row_tween and _row_tween.is_running():
		await _row_tween.finished
	_slots[_find_newest_slot(item)].hop()
	_pop_sound.play()
	if opened_here:
		_auto_close.start(SUGGESTION_TIME)


## Removes [param count] copies and shows them flying to [param to]. If nothing is
## left, their bubble bursts.
func hand_over(item: ItemData, count: int, to: Vector2) -> void:
	var slot := _slots[_find_newest_slot(item)]
	var from := _row.position + slot.position + slot.size / 2.0
	release_item()
	for i in count:
		GameState.remove_item(item.id)
	_pop_sound.play()
	if slot.stack:
		slot.pop()
	else:
		slot.burst()
	if not _auto_close.is_stopped():
		_auto_close.start(AUTO_CLOSE_DELAY)
	for i in count:
		_fly(item.icon, from, to)
		await get_tree().create_timer(HAND_OVER_GAP).timeout


func _fly(texture: Texture2D, from: Vector2, to: Vector2) -> void:
	var flying := Sprite2D.new()
	flying.texture = texture
	flying.position = from
	add_child(flying)
	var path := func(t: float) -> void:
		var arc := Vector2.UP * FLIGHT_ARC * 4.0 * t * (1.0 - t)
		flying.position = (from.lerp(to, t) + arc).round()
	var tween := create_tween()
	tween.tween_method(path, 0.0, 1.0, FLIGHT_TIME).set_trans(Tween.TRANS_SINE)
	await tween.finished
	flying.queue_free()


func _refresh() -> void:
	_assign_places()
	var stacks := _get_stacks_by_place(_in_flight)
	for i in _slots.size():
		_slots[i].show_stack(stacks.get(_places[i]))
	_place_slots()


## New stacks go where one has just left (the bottle turns into the map), else into the first free bubble.
func _assign_places() -> void:
	var stacks := _get_stacks_by_place()
	var free: Array[int] = []
	for i in _places.size():
		if _places[i] != "" and not stacks.has(_places[i]):
			_places[i] = ""
			free.append(i)
	for place in stacks:
		if place in _places:
			continue
		if free.is_empty():
			if "" not in _places:
				_add_slot()
			free.append(_places.find(""))
		_places[free.pop_front()] = place
	while _slots.size() < _count_needed_slots():
		_add_slot()


## Everything up to the last item, and a free one after it.
func _count_needed_slots() -> int:
	var used := _places.size()
	while used > 0 and _places[used - 1] == "":
		used -= 1
	return maxi(used, clampi(used + 1, FEWEST_SLOTS, GameState.CAPACITY))


func _add_slot() -> void:
	var slot: BubbleSlot = SLOT_SCENE.instantiate()
	slot.phase = _slots.size() * 0.9
	slot.position.y = _get_slot_y()
	slot.clicked.connect(_on_slot_clicked.bind(slot))
	slot.looked_at.connect(_on_slot_looked_at.bind(slot))
	_row.add_child(slot)
	_slots.append(slot)
	_places.append("")
	if _is_open:
		slot.grow()


## Out of sight the row loses the bubbles it does not need any more.
func _put_away() -> void:
	_row.hide()
	while _slots.size() > _count_needed_slots() and not _slots.back().is_changing():
		_places.pop_back()
		(_slots.pop_back() as BubbleSlot).queue_free()


func _get_stacks_by_place(skip_newest := 0) -> Dictionary[String, ItemStack]:
	var stacks: Dictionary[String, ItemStack] = {}
	var counts: Dictionary[StringName, int] = {}
	for stack in GameState.get_stacks(skip_newest):
		var number: int = counts.get(stack.item.id, 0)
		counts[stack.item.id] = number + 1
		stacks["%s#%d" % [stack.item.id, number]] = stack
	return stacks


## Bubbles hang from one line and make room for the ones that have grown.
func _place_slots() -> void:
	var is_moving := _row_tween != null and _row_tween.is_running()
	var x := 0.0
	for slot in _slots:
		slot.position.x = x
		if not is_moving:
			slot.position.y = _get_slot_y()
		x += slot.size.x + SLOT_GAP


func _get_slot_y() -> float:
	return 0.0 if _is_open else HIDDEN_OFFSET


func _find_newest_slot(item: ItemData) -> int:
	var newest := 0
	var number := 0
	while _places.has("%s#%d" % [item.id, number]):
		newest = _places.find("%s#%d" % [item.id, number])
		number += 1
	return newest


## Pass null to empty the hand. The row stays open while something is held.
func _hold(item: ItemData) -> void:
	_held_item = item
	_auto_close.paused = item != null
	for slot in _slots:
		slot.is_held = item != null and slot.stack != null and slot.stack.item.id == item.id
	_held_icon.visible = item != null
	if item:
		_held_icon.texture = item.icon
	held_item_changed.emit(item)


func _on_slot_looked_at(slot: BubbleSlot) -> void:
	if slot.stack == null:
		return
	var remark := slot.stack.item.tell_remark()
	if remark:
		remark_made.emit(remark)


func _on_slot_clicked(slot: BubbleSlot) -> void:
	if slot.stack == null:
		release_item()
		return
	var item := slot.stack.item
	_pop_sound.play()
	if item.view_scene:
		view_item(item)
	else:
		_hold(null if slot.is_held else item)


func _on_toggle_pressed() -> void:
	_pop_sound.play()
	release_item()
	set_open(not _is_open)
