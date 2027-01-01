class_name Librarian
extends Talker
## The librarian reads and notices nothing, until the bell rings or somebody touches him ("bell").
## Then he looks up for a while ("calm"); who comes to him now can talk with him. After that he goes back to his book.
## Until the first talk the bell brings the player to him.

## Connected in the scene to the room, see [method Room._on_said].
signal said(key: String, speaker: Node2D)

const LOOKS_UP_TIME := 4.0
const JOY_TIME := 3.0

## The talk once at least one book is back.
@export var returned_talk: DialogueData
## The flags of the books that are back on their shelves.
@export var book_flags: Array[StringName]

var _tween: Tween = null
var _calls_player := false

@onready var _sound: AudioStreamPlayer = $Sound
## Remarks in passing float higher above their speaker than a talk.
@onready var _remark_point: Marker2D = $RemarkPoint


func _ready() -> void:
	super()
	_sprite.animation_finished.connect(_look_at_visitor)


## Connected to the bell on the desk in the scene.
func look_up() -> void:
	if not _is_first_talk_over():
		_calls_player = true
	if _sprite.animation in [&"idle", &"calm"]:
		_play(&"bell")


## Connected in the scene to the places on the shelves: a book is back.
func rejoice() -> void:
	_play(&"happy_talk")
	said.emit("SAY_LIB_BOOK_BACK", _remark_point)
	_tween = create_tween()
	_tween.tween_interval(JOY_TIME)
	_tween.tween_callback(_play.bind(&"idle"))


func speak(mood: StringName) -> void:
	_stop_waiting()
	super(mood)


func _interact() -> void:
	if _sprite.animation == &"calm" or _sprite.animation == &"happy_talk":
		_stop_waiting()
		talk_started.emit(_choose_talk())
		return
	_sound.play()
	_calls_player = true  # once he has looked up
	look_up()


func _choose_talk() -> DialogueData:
	if not _is_first_talk_over():
		return first_talk
	return returned_talk if book_flags.any(GameState.has_flag) else later_talk


## Only "bell" ends by itself.
func _look_at_visitor() -> void:
	_play(&"calm")
	_tween = create_tween()
	_tween.tween_interval(LOOKS_UP_TIME)
	_tween.tween_callback(_play.bind(&"idle"))
	if _calls_player:
		_calls_player = false
		clicked.emit(self)


func _play(animation: StringName) -> void:
	_stop_waiting()
	_sprite.play(animation)


func _stop_waiting() -> void:
	if _tween:
		_tween.kill()
