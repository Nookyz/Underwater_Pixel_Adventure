class_name Dialogue
extends Control
## Plays a talk: the character's lines in a bubble, then the player's answers at the bottom of the screen.
## Covers the whole screen meanwhile, so that nothing else can be clicked. A click, or the key for
## puffing up, first completes the line and then goes on.

signal _choice_made(index: int)

@onready var _bubble: SpeechBubble = $Bubble
@onready var _choices: Control = $Choices


func _ready() -> void:
	hide()
	_choices.hide()
	for i in _choices.get_child_count():
		(_choices.get_child(i) as Button).pressed.connect(_choice_made.emit.bind(i))


func _gui_input(event: InputEvent) -> void:
	var click := event as InputEventMouseButton
	if click and click.pressed and click.button_index == MOUSE_BUTTON_LEFT:
		_bubble.go_on()


## Hears the keys before the player and the map do.
func _unhandled_input(event: InputEvent) -> void:
	if not visible:
		return
	if event.is_action_pressed(&"puff_up"):
		_bubble.go_on()
		get_viewport().set_input_as_handled()
	elif event.is_action_pressed(&"open_map"):
		get_viewport().set_input_as_handled()


func start(talk: DialogueData, talker: Talker) -> void:
	if visible:
		return
	show()
	var part := talk.get_start()
	while part:
		for line in part.lines:
			await _play_line(line, talker)
		part = null if part.choices.is_empty() else talk.get_part(await _ask(part.choices))
	_bubble.stop()
	hide()
	talker.end_talk()


func _play_line(line: DialogueLine, talker: Talker) -> void:
	talker.speak(line.mood)
	if line.gives_item:
		talker.hand_over_item()
	_bubble.say(tr(line.text), talker.get_speech_point())
	await _bubble.written
	talker.fall_silent()
	await _bubble.read


## The last line stays visible while the player picks an answer.
func _ask(choices: Array[DialogueChoice]) -> StringName:
	for i in _choices.get_child_count():
		var button := _choices.get_child(i) as Button
		button.visible = i < choices.size()
		if button.visible:
			button.text = tr(choices[i].text)
	_choices.show()
	var index: int = await _choice_made
	_choices.hide()
	return choices[index].next
