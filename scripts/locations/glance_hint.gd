class_name GlanceHint
extends Timer
## Helps a player who is stuck: after a while without clicks the hero looks twice at
## something in the room that was not found yet, each time at the next one.

const PATIENCE := 20.0
const FIRST_LOOK := 1.2
const PAUSE := 0.45
const SECOND_LOOK := 1.8

var _objects: Node
var _player: Player
var _hint_count := 0
var _tween: Tween = null


func _init(objects: Node, player: Player) -> void:
	_objects = objects
	_player = player
	wait_time = PATIENCE
	autostart = true


func _ready() -> void:
	timeout.connect(_give_hint)


func _input(event: InputEvent) -> void:
	var click := event as InputEventMouseButton
	if click and click.pressed:
		start()
		if _tween:
			_tween.kill()


func _give_hint() -> void:
	var hidden: Array[Interactable] = []
	for node in _objects.get_children():
		var interactable := node as Interactable
		if interactable and interactable.can_be_found():
			hidden.append(interactable)
	if hidden.is_empty():
		return
	var point := hidden[_hint_count % hidden.size()].global_position
	_hint_count += 1
	_player.glance_at(point, FIRST_LOOK)
	_tween = create_tween()
	_tween.tween_interval(FIRST_LOOK + PAUSE)
	_tween.tween_callback(_player.glance_at.bind(point, SECOND_LOOK))
