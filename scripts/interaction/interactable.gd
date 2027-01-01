class_name Interactable
extends Area2D
## Something in a room the player can swim to and use.
##
## Needs a collision shape for the mouse, and a Marker2D child named "Approach"
## where the player stops unless [member needs_approach] is off. Override [method _interact] for the result,
## and [method _use_item] if an item from the inventory works here.

signal clicked(interactable: Interactable)
## A right click.
signal looked_at(interactable: Interactable)
## The player receives [param item]; [param from] is where it was, in global coordinates.
signal item_given(item: ItemData, from: Vector2)
## The player hands over [param count] copies of [param item], flying to [param to].
signal items_paid(item: ItemData, count: int, to: Vector2)
## The player owns [param item], which works here, but has not chosen it.
signal item_suggested(item: ItemData)
## An item is wanted here, but not the one the player has chosen.
signal item_refused

const HOVER_TINT := Color(1.18, 1.18, 1.18)

## Names what the hero says about this object, see [Remarks]. Empty: nothing.
@export var text_id := ""
## Off for scenery that reacts at once while the player stays where it is.
@export var needs_approach := true
## On when there is nothing left to do here after one use, so the player
## returns to its usual place. Taking an item always sends it back.
@export var sends_player_back := false

## The object the cursor stands for now.
static var _hovered_object: Interactable = null


func _ready() -> void:
	mouse_entered.connect(_set_hovered.bind(true))
	mouse_exited.connect(_set_hovered.bind(false))


func _exit_tree() -> void:
	_update_cursor(false)


func _input_event(_viewport: Viewport, event: InputEvent, _shape_idx: int) -> void:
	var click := event as InputEventMouseButton
	if click == null or not click.pressed:
		return
	if click.button_index == MOUSE_BUTTON_LEFT:
		clicked.emit(self)
	elif click.button_index == MOUSE_BUTTON_RIGHT:
		looked_at.emit(self)


## Key of what the hero says about it now, or an empty string; see [method Remarks.tell].
func tell_remark() -> String:
	return Remarks.tell(_get_text_id(), _get_text_state())


## Whether the hero says it by itself when used with an empty hand: the player is stuck here.
func needs_comment() -> bool:
	return false


## Whether a hint may point here because something was not found yet.
func can_be_found() -> bool:
	return false


## Where the player stops, in global coordinates.
func get_approach_point() -> Vector2:
	return ($Approach as Marker2D).global_position


## How large the player is there; smaller for places in the distance.
func get_approach_size() -> float:
	return ($Approach as Marker2D).scale.x


## Called by the room once the player has arrived. [param held_item] is what the
## player has chosen in the inventory; an object that has no use for it reacts as usual.
func interact(held_item: ItemData = null) -> void:
	if held_item == null or not _use_item(held_item):
		_interact()


## Stops reacting to the mouse for good.
func disable() -> void:
	input_pickable = false
	_set_hovered(false)


func _interact() -> void:
	push_warning("%s has no interaction" % get_path())


## Override to accept an item. Returns false when it is of no use here.
func _use_item(_held_item: ItemData) -> bool:
	return false


func _get_text_id() -> String:
	return text_id


## Override for objects that change: a state may have its own texts.
func _get_text_state() -> String:
	return ""


## What the cursor turns into over this object.
func _get_cursor_shape() -> Input.CursorShape:
	return Input.CURSOR_POINTING_HAND


func _set_hovered(hovered: bool) -> void:
	modulate = HOVER_TINT if hovered else Color.WHITE
	_update_cursor(hovered)


## Godot reports the new object before the old one is left, so the old one must not
## take the cursor away from it.
func _update_cursor(hovered: bool) -> void:
	if hovered:
		_hovered_object = self
		Input.set_default_cursor_shape(_get_cursor_shape())
	elif _hovered_object == self:
		_hovered_object = null
		Input.set_default_cursor_shape(Input.CURSOR_ARROW)
