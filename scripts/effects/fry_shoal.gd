class_name FryShoal
extends Node2D
## The fry that are out in the open in this room. A fry that was found joins them at its place,
## or swims off to the others where they do not gather.

## [param speaker] says the text; null stands for the hero.
signal said(key: String, speaker: Node2D)

const FOUND_SOUND := preload("res://assets/audio/fry_found.wav")
const SHOUT_SOUND := preload("res://assets/audio/fry_shout.wav")
const FOUND_KEY := "SAY_FRY_FOUND_%s"
const FOUND_WORDS_TIME := 4.5
const LAST_WORDS_TIME := 3.0
const SWIM_TIME := 0.9
const SWIM_GAP := 0.16

## Where each of them waits, in the order of [constant FryGame.COLORS]. Empty: they do not gather in this room.
@export var places: PackedVector2Array
## Where they come from and leave to.
@export var door: Marker2D
## What they look at while they wait.
@export var looks_at := Vector2.ZERO

var _fry: Dictionary[StringName, Fry] = {}
var _sound := AudioStreamPlayer.new()


func _ready() -> void:
	add_child(_sound)


## They wait here already.
func gather(colors: Array[StringName]) -> void:
	for color in colors:
		_add(color, places[FryGame.COLORS.find(color)])


## All rush in through [param from], one after another, to spots around [param center].
func rush_in(from: Vector2, center: Vector2, spots: Array[Vector2]) -> void:
	for i in FryGame.COLORS.size():
		var fry := _add(FryGame.COLORS[i], from)
		fry.appear(i * SWIM_GAP)
		fry.swim_to(center + spots[i], SWIM_TIME, i * SWIM_GAP)
	await wait(SWIM_TIME + SWIM_GAP * _fry.size())


## The fry jumps out of its hiding place. Connected to the hidden fry in the scene.
func join(color: StringName, from: Vector2) -> void:
	var fry := _add(color, from)
	_play(FOUND_SOUND)
	fry.perform(&"found")
	said.emit(FOUND_KEY % String(color).to_upper(), fry)
	await wait(FOUND_WORDS_TIME)
	if not places.is_empty():
		fry.swim_to(places[FryGame.COLORS.find(color)], SWIM_TIME)
	elif FryGame.are_all_found():
		said.emit("SAY_FRY_ALL_FOUND", fry)
		await wait(LAST_WORDS_TIME)
		_send_off(color)
	else:
		_send_off(color)
	if not FryGame.are_all_found() and get_tree().get_nodes_in_group(&"hidden_fry").is_empty():
		said.emit("SAY_FRY_NONE_HERE", null)


## All at once, as loud as they can.
func shout(time: float) -> void:
	_play(SHOUT_SOUND)
	for fry: Fry in _fry.values():
		fry.perform(&"shout", time)


func giggle(time: float) -> void:
	for fry: Fry in _fry.values():
		fry.perform(&"giggle", time)


## The one who stands for all of them.
func get_speaker() -> Fry:
	return _fry.values()[0]


## They swim off, one after another.
func leave() -> void:
	var delay := 0.0
	for color: StringName in _fry.keys():
		_send_off(color, delay)
		delay += SWIM_GAP


## They are gone at once: nobody was looking.
func vanish() -> void:
	for fry: Fry in _fry.values():
		fry.queue_free()
	_fry.clear()


## Stops together with this node when the room is left.
func wait(seconds: float) -> void:
	var tween := create_tween()
	tween.tween_interval(seconds)
	await tween.finished


func _send_off(color: StringName, delay := 0.0) -> void:
	_fry[color].leave(door.position, SWIM_TIME, delay)
	_fry.erase(color)


func _add(color: StringName, at: Vector2) -> Fry:
	var fry := Fry.new(color, at)
	fry.looks_at = looks_at
	fry.flip_h = looks_at.x > at.x
	add_child(fry)
	_fry[color] = fry
	return fry


func _play(sound: AudioStream) -> void:
	_sound.stream = sound
	_sound.play()
