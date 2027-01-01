class_name GuardAwakening
extends Node2D
## The fry wait beside the guard of the market lane. Through the bubble he does not hear them; once the hero has burst
## it, their rhyme wakes him for good, and they swim home.

## See [signal FryShoal.said].
signal said(key: String, speaker: Node2D)

const WORDS_TIME := 3.6
const GREETING_DELAY := 2.5
const SHOUT_TIME := 3.4
const GUARD_WORDS: Array[String] = ["SAY_GUARD_WHY", "SAY_GUARD_ORDER"]

@export var guard: SleepingGuard
@export var shoal: FryShoal

## One scene after the other.
var _is_playing := false
var _is_waking := false
var _words_count := 0


func _ready() -> void:
	guard.touched.connect(_on_guard_touched)
	guard.bubble_burst.connect(_on_bubble_burst)
	guard.fell_asleep.connect(_on_guard_fell_asleep)
	if not FryGame.can_wake_guard():
		return
	shoal.gather(FryGame.COLORS)
	await shoal.wait(GREETING_DELAY)
	if not _is_playing:
		said.emit("SAY_FRY_HERE_HE_IS", shoal.get_speaker())


func _on_guard_touched() -> void:
	if _is_playing:
		return
	_is_playing = true
	if guard.is_awake():
		await _let_guard_say(GUARD_WORDS[_words_count % GUARD_WORDS.size()])
		_words_count += 1
	elif FryGame.can_wake_guard():
		await _shout_in_vain()
	_is_playing = _is_waking


func _shout_in_vain() -> void:
	shoal.shout(SHOUT_TIME)
	said.emit("SAY_FRY_RHYME", shoal.get_speaker())
	await shoal.wait(SHOUT_TIME)
	if _is_waking:
		return
	said.emit("SAY_FRY_CANNOT_HEAR", shoal.get_speaker())
	await shoal.wait(WORDS_TIME)
	if not _is_waking:
		said.emit("SAY_FRY_POP_IT", null)


func _on_bubble_burst() -> void:
	if not FryGame.can_wake_guard():
		return
	_is_playing = true
	_is_waking = true
	shoal.shout(SHOUT_TIME)
	said.emit("SAY_FRY_RHYME", shoal.get_speaker())
	await guard.wake_up()
	await _let_guard_say("SAY_GUARD_NOT_ASLEEP")
	await _let_guard_say("SAY_GUARD_WHY")
	shoal.giggle(WORDS_TIME)
	said.emit("SAY_FRY_GO_HOME", shoal.get_speaker())
	await shoal.wait(WORDS_TIME)
	shoal.leave()
	_is_waking = false
	_is_playing = false


func _on_guard_fell_asleep() -> void:
	said.emit("SAY_GUARD_ALMOST", null)


func _let_guard_say(key: String) -> void:
	said.emit(key, guard)
	await guard.speak(tr(key).length() * SpeechBubble.LETTER_TIME)
	await shoal.wait(WORDS_TIME - 1.4)
