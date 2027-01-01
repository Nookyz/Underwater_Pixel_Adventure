class_name SpeechBubble
extends Control
## A short remark in a bubble over the speaker's head, written letter by letter to a quiet bubbling.
## Goes away by itself or on a left click. In a talk it stays, see [member waits].

## The voice has sounded once: time to move the mouth.
signal syllable_spoken
## Every letter is there.
signal written
## Only if it waits: the player wants to go on.
signal read

const MAX_LINE_WIDTH := 510.0
const LETTER_TIME := 0.035
## The voice bubbles once for so many letters.
const LETTERS_PER_SOUND := 3
const READING_TIME := 1.6
const READING_TIME_PER_LETTER := 0.05
const FADE_TIME := 0.2
const TAIL_OFFSET := Vector2(-12, 21)
const MORE_OFFSET := Vector2(27, 21)
const SCREEN_MARGIN := 18.0
## The sign that a click goes on blinks once in this time.
const BLINK_TIME := 0.9

## Stays until [method go_on] or [method stop] is called.
@export var waits := false
## From the middle of the speaker to the lower edge of the bubble.
@export var height := 138.0

var _speaker: Node2D = null
## Letters shown so far.
var _progress := 0:
	set(value):
		if value / LETTERS_PER_SOUND > _progress / LETTERS_PER_SOUND:
			_voice.play()
			syllable_spoken.emit()
		_progress = value
		_label.visible_characters = value
var _tween: Tween = null

@onready var _panel: PanelContainer = $Panel
@onready var _label: Label = $Panel/Text
@onready var _tail: Sprite2D = $Tail
@onready var _voice: AudioStreamPlayer = $Voice
@onready var _more: Polygon2D = $More


func _ready() -> void:
	hide()


func _process(_delta: float) -> void:
	if visible:
		_follow_speaker()
		_more.visible = waits and _is_written() and fmod(Time.get_ticks_msec() / 1000.0, BLINK_TIME) < BLINK_TIME * 0.6


func _input(event: InputEvent) -> void:
	var click := event as InputEventMouseButton
	if visible and not waits and click and click.pressed and click.button_index == MOUSE_BUTTON_LEFT:
		stop()


func say(text: String, speaker: Node2D) -> void:
	_speaker = speaker
	_set_text(text)
	_follow_speaker()
	show()
	modulate.a = 1.0
	_progress = 0
	if _tween:
		_tween.kill()
	_tween = create_tween()
	_tween.tween_property(self, "_progress", text.length(), text.length() * LETTER_TIME)
	_tween.tween_callback(written.emit)
	if waits:
		return
	_tween.tween_interval(READING_TIME + text.length() * READING_TIME_PER_LETTER)
	_tween.tween_property(self, "modulate:a", 0.0, FADE_TIME)
	_tween.tween_callback(hide)


func is_spoken_by(speaker: Node2D) -> bool:
	return speaker == _speaker


## Completes the text, or tells that it was read.
func go_on() -> void:
	if not visible:
		return
	if _is_written():
		read.emit()
		return
	_tween.kill()
	_progress = _label.text.length()
	written.emit()


## Fades out, or is gone at once.
func stop(at_once := false) -> void:
	if _tween:
		_tween.kill()
	if at_once:
		hide()
		return
	_tween = create_tween()
	_tween.tween_property(self, "modulate:a", 0.0, FADE_TIME)
	_tween.tween_callback(hide)


func _is_written() -> bool:
	return _progress >= _label.text.length()


func _set_text(text: String) -> void:
	_label.text = _break_lines(text)
	_panel.reset_size()


## Splits a long remark into lines of about the same length, so no word is left alone.
func _break_lines(text: String) -> String:
	var line_count := ceili(_measure(text) / MAX_LINE_WIDTH)
	var line_width := _measure(text) / line_count
	var result := ""
	var so_far := ""
	var line := 1
	for word in text.split(" "):
		var middle := _measure(so_far) + _measure(word) / 2.0
		if result and middle > line_width * line:
			result += "\n"
			line += 1
		elif result:
			result += " "
		result += word
		so_far += word + " "
	return result


func _measure(text: String) -> float:
	var font_size := _label.get_theme_font_size(&"font_size")
	return _label.get_theme_font(&"font").get_string_size(text, HORIZONTAL_ALIGNMENT_LEFT, -1, font_size).x


func _follow_speaker() -> void:
	if not is_instance_valid(_speaker):
		hide()
		return
	var above := _speaker.global_position + Vector2.UP * height
	var place := above - Vector2(_panel.size.x / 2.0, _panel.size.y)
	var limit := get_viewport_rect().size - _panel.size - Vector2.ONE * SCREEN_MARGIN
	_panel.position = place.clamp(Vector2.ONE * SCREEN_MARGIN, limit.max(Vector2.ONE * SCREEN_MARGIN)).round()
	_tail.position = (above + TAIL_OFFSET).round()
	_more.position = _panel.position + _panel.size - MORE_OFFSET
