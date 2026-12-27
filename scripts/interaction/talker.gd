class_name Talker
extends ItemSource
## A character to talk with. In the first talk it gives its item; after that it has another one.
## The sprite needs the loop "idle" and for every mood in the lines a loop "<mood>" and "<mood>_talk".
## All of them move alike for [constant LOOP_FRAMES] frames, so one takes over from another without a jump.

## The player has come to talk.
signal talk_started(talk: DialogueData)
signal talk_ended

const LOOP_FRAMES := 24
const FETCH_TIME := 0.6

@export var first_talk: DialogueData
@export var later_talk: DialogueData
## Where the item is until it is given: the character fetches it from there.
@export var item_place: Node2D

var _mood := &"idle"

@onready var _sprite: AnimatedSprite2D = $Sprite
@onready var _hand: Marker2D = $Hand
@onready var _speech_point: Marker2D = $SpeechPoint


func _ready() -> void:
	super()
	_sprite.play(&"idle")
	if item_place:
		item_place.visible = not is_item_taken()


## The tail of the speech bubble points here.
func get_speech_point() -> Node2D:
	return _speech_point


func speak(mood: StringName) -> void:
	_mood = mood
	_change_to(mood + "_talk")


## Closes the mouth and keeps the face.
func fall_silent() -> void:
	_change_to(_mood)


func end_talk() -> void:
	_change_to(&"idle")
	talk_ended.emit()


## Does nothing if the item was given before or does not fit into the inventory.
func hand_over_item() -> void:
	if is_item_taken() or not GameState.can_add_item(item):
		return
	if item_place:
		var tween := create_tween().set_trans(Tween.TRANS_SINE)
		tween.tween_property(item_place, "global_position", _hand.global_position, FETCH_TIME)
		await tween.finished
		item_place.hide()
	give_item(_hand.global_position)


func _interact() -> void:
	talk_started.emit(later_talk if is_item_taken() else first_talk)


func _get_text_state() -> String:
	return ""


func _change_to(animation: StringName) -> void:
	var frame := _sprite.frame % LOOP_FRAMES
	var progress := _sprite.frame_progress
	_sprite.play(animation)
	_sprite.set_frame_and_progress(frame, progress)
