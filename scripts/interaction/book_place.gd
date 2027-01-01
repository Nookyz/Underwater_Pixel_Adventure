class_name BookPlace
extends Interactable
## An empty place on a shelf. The card in it shows who has the book; the book itself can be put back.

## The player wants to see the card large.
signal card_shown(card: ItemData)
signal filled

## Until the book has flown over from its bubble.
const FLIGHT_TIME := 0.8
const GLOW := Color(2.2, 2.2, 1.8)
const GLOW_TIME := 1.2

@export var card: ItemData
## Empty as long as the book is not in the game yet.
@export var book: ItemData
## Unique flag that remembers the book is back.
@export var filled_flag: StringName

@onready var _card_sprite: Sprite2D = $Card
@onready var _book_sprite: Sprite2D = $Book
@onready var _card_sound: AudioStreamPlayer = $CardSound
@onready var _book_sound: AudioStreamPlayer = $BookSound


func _ready() -> void:
	super()
	_card_sprite.visible = not is_filled()
	_book_sprite.visible = is_filled()


func is_filled() -> bool:
	return GameState.has_flag(filled_flag)


## The hero admires the book.
func needs_comment() -> bool:
	return is_filled()


func _interact() -> void:
	if is_filled():
		return
	_card_sound.play()
	card_shown.emit(card)
	if book and book.id in GameState.get_items():
		item_suggested.emit(book)


func _use_item(held_item: ItemData) -> bool:
	if is_filled():
		return false
	if book == null or held_item.id != book.id:
		item_refused.emit()
		return true  # the card does not pop up over the shaken head
	GameState.set_flag(filled_flag)
	items_paid.emit(book, 1, _book_sprite.global_position)
	_put_back()
	return true


func _put_back() -> void:
	disable()
	await get_tree().create_timer(FLIGHT_TIME).timeout
	_book_sound.play()
	_card_sprite.hide()
	_book_sprite.show()
	_book_sprite.modulate = GLOW
	create_tween().tween_property(_book_sprite, "modulate", Color.WHITE, GLOW_TIME)
	input_pickable = true
	filled.emit()


func _get_text_state() -> String:
	return "FILLED" if is_filled() else ""
