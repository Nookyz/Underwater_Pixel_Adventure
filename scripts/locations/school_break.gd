class_name SchoolBreak
extends Node2D
## What the fry do in the corridor. At the first ring they rush out of the classroom; while the hero counts with closed
## eyes they hide. Whoever was found waits here. Once all are found, they wake the teacher with their rhyme, so the
## player sees what they are good at, and swim ahead to the market lane.

## See [signal FryShoal.said].
signal said(key: String, speaker: Node2D)
## The bell has rung and the fry are out of the way.
signal calmed_down

## Around the middle, where they announce the game.
const MEETING_PLACE := Vector2(1010, 600)
const MEETING_SPOTS: Array[Vector2] = [
	Vector2(-60, 0), Vector2(110, -75), Vector2(-215, -60), Vector2(120, 60), Vector2(-190, 75), Vector2(270, -10)
]
const GIGGLE := preload("res://assets/audio/fry_giggle.wav")
const WORDS_TIME := 3.6
const COUNT_KEY := "SAY_COUNT_%d"
const COUNT_TO := 5
const COUNT_TIME := 0.95
const MARKET_ROOM := &"market_lane"

@export var teacher: Teacher
@export var classroom_door: Marker2D
@export var shoal: FryShoal
@export var eyelids: Eyelids

var _is_playing := false


func _ready() -> void:
	if FryGame.is_started() and not GameState.has_flag(FryGame.WOKE_TEACHER_FLAG):
		shoal.gather(FryGame.get_found())
	GameState.changed.connect(_wake_teacher_if_due)
	_wake_teacher_if_due()


## Connected to the bell in the scene.
func _on_bell_rang() -> void:
	if FryGame.is_started():
		if not _is_playing:
			await shoal.wait(Teacher.STARTLED_TIME + 0.2)
			calmed_down.emit()
		return
	GameState.set_flag(FryGame.STARTED_FLAG)
	_is_playing = true
	await _play_break()
	_is_playing = false
	calmed_down.emit()


func _play_break() -> void:
	await shoal.rush_in(classroom_door.position, MEETING_PLACE, MEETING_SPOTS)
	shoal.shout(WORDS_TIME)
	said.emit("SAY_FRY_BREAK", shoal.get_speaker())
	await shoal.wait(WORDS_TIME)
	said.emit("SAY_FRY_YOU_SEEK", shoal.get_speaker())
	await shoal.wait(WORDS_TIME)
	await _count()
	said.emit("SAY_FRY_SEEK", null)
	await shoal.wait(WORDS_TIME)


## The hero closes its eyes, so the player does not see where the fry go.
func _count() -> void:
	said.emit(COUNT_KEY % 1, null)
	await eyelids.close()
	shoal.vanish()
	for node: HiddenFry in get_tree().get_nodes_in_group(&"hidden_fry"):
		node.hide_away()
	for number in range(2, COUNT_TO + 1):
		said.emit(COUNT_KEY % number, null)
		_giggle(1.3 - number * 0.1)
		await shoal.wait(COUNT_TIME)
	await eyelids.open()


## Fainter each time: they swim away.
func _giggle(loudness: float) -> void:
	var sound := AudioStreamPlayer.new()
	sound.stream = GIGGLE
	sound.volume_linear = loudness * 0.3
	sound.pitch_scale = randf_range(0.9, 1.15)
	sound.finished.connect(sound.queue_free)
	add_child(sound)
	sound.play()


func _wake_teacher_if_due() -> void:
	if _is_playing or not FryGame.are_all_found() or GameState.has_flag(FryGame.WOKE_TEACHER_FLAG):
		return
	_is_playing = true
	await shoal.wait(6.5)  # the last one has joined the others, or the player has come in
	await _wake_teacher()
	GameState.set_flag(FryGame.WOKE_TEACHER_FLAG)
	_is_playing = false


func _wake_teacher() -> void:
	teacher.doze()
	said.emit("SAY_FRY_TEACHER_SLEEPS", shoal.get_speaker())
	await shoal.wait(WORDS_TIME)
	shoal.shout(3.4)
	said.emit("SAY_FRY_RHYME", shoal.get_speaker())
	await shoal.wait(2.2)
	teacher.startle()
	await shoal.wait(2.6)
	said.emit("SAY_TURTLE_NOT_ASLEEP", teacher)
	await shoal.wait(WORDS_TIME)
	var knows_guard := GameState.has_visited(MARKET_ROOM)
	said.emit("SAY_FRY_WAKE_GUARD" if knows_guard else "SAY_FRY_SO_LOUD", null)
	await shoal.wait(WORDS_TIME)
	said.emit("SAY_FRY_TO_GUARD" if knows_guard else "SAY_FRY_TO_MARKET", shoal.get_speaker())
	await shoal.wait(WORDS_TIME)
	shoal.leave()
