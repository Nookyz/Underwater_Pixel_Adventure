extends Node
## What the player has set up for this computer: sound, window and language. Kept in its own file,
## apart from the progress in GameState. Also handles the key that toggles fullscreen.

signal changed

const PATH := "user://settings.cfg"
const SECTION := "settings"
const MAX_VOLUME := 10
const LANGUAGES: Array[String] = ["en", "ru"]
## Share of the usable screen a window may take, leaving room for its title bar.
const WINDOWED_SCREEN_SHARE := 0.9

## 0 is silence.
var volume := MAX_VOLUME:
	set(value):
		volume = clampi(value, 0, MAX_VOLUME)
		AudioServer.set_bus_volume_linear(0, float(volume) / MAX_VOLUME)
		_save()
var language := "en":
	set(value):
		language = value if value in LANGUAGES else LANGUAGES[0]
		TranslationServer.set_locale(language)
		_save()

var _is_loading := true


func _ready() -> void:
	process_mode = PROCESS_MODE_ALWAYS  # the keys work in the pause too
	var file := ConfigFile.new()
	file.load(PATH)  # without a file the defaults below apply
	volume = int(file.get_value(SECTION, "volume", MAX_VOLUME))
	language = str(file.get_value(SECTION, "language", OS.get_locale_language()))
	if not file.get_value(SECTION, "fullscreen", true):
		set_fullscreen(false)
	_is_loading = false


func _unhandled_input(event: InputEvent) -> void:
	if event.is_action_pressed(&"toggle_fullscreen"):
		set_fullscreen(not is_fullscreen())


func is_fullscreen() -> bool:
	return get_window().mode == Window.MODE_FULLSCREEN


func set_fullscreen(enabled: bool) -> void:
	var window := get_window()
	if enabled:
		window.mode = Window.MODE_FULLSCREEN
	else:
		window.mode = Window.MODE_WINDOWED
		_fit_window(window)
	_save()


## Uses the largest whole multiple of the base resolution, so pixels stay even.
## On screens too small for that the window shrinks to fit.
func _fit_window(window: Window) -> void:
	var base := window.content_scale_size
	var usable := DisplayServer.screen_get_usable_rect(window.current_screen)
	var available := Vector2(usable.size) * WINDOWED_SCREEN_SHARE
	var ratio := minf(available.x / base.x, available.y / base.y)
	window.size = Vector2i(Vector2(base) * (floorf(ratio) if ratio >= 1.0 else ratio))
	window.position = usable.position + (usable.size - window.size) / 2


func _save() -> void:
	if _is_loading:
		return
	changed.emit()
	var file := ConfigFile.new()
	file.set_value(SECTION, "volume", volume)
	file.set_value(SECTION, "language", language)
	file.set_value(SECTION, "fullscreen", is_fullscreen())
	var error := file.save(PATH)
	if error != OK:
		push_warning("Cannot save %s: %s" % [PATH, error_string(error)])
