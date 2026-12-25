extends Node2D
## Entry scene. For now an empty test area for swimming.

## Share of the usable screen a window may take, leaving room for its title bar.
const WINDOWED_SCREEN_SHARE := 0.9

## Area the player's center may occupy, so the sprite stays on screen.
@export var swim_area := Rect2(56, 48, 528, 264)

@onready var _player: Player = $Player


func _unhandled_input(event: InputEvent) -> void:
	if event.is_action_pressed("toggle_fullscreen"):
		_toggle_fullscreen()
		return
	var click := event as InputEventMouseButton
	if click and click.pressed and click.button_index == MOUSE_BUTTON_LEFT:
		var point: Vector2 = make_input_local(click).position
		_player.swim_to(point.clamp(swim_area.position, swim_area.end))


func _toggle_fullscreen() -> void:
	var window := get_window()
	if window.mode == Window.MODE_FULLSCREEN:
		window.mode = Window.MODE_WINDOWED
		_fit_window(window)
	else:
		window.mode = Window.MODE_FULLSCREEN


## Uses the largest whole multiple of the base resolution, so pixels stay even.
func _fit_window(window: Window) -> void:
	var base := window.content_scale_size
	var usable := DisplayServer.screen_get_usable_rect(window.current_screen)
	var available := Vector2(usable.size) * WINDOWED_SCREEN_SHARE
	var factor := maxi(1, floori(minf(available.x / base.x, available.y / base.y)))
	window.size = base * factor
	window.position = usable.position + (usable.size - window.size) / 2
