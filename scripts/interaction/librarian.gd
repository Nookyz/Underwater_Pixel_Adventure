class_name Librarian
extends ReactingObject
## The librarian reads and notices nothing, until the bell rings or somebody touches him ("bell").
## Then he looks up for a while ("calm") and goes back to his book.

const LOOKS_UP_TIME := 4.0

var _tween: Tween = null


## Connected to the bell on the desk in the scene.
func look_up() -> void:
	if _animation.animation == &"bell" and _animation.is_playing():
		return
	if _tween:
		_tween.kill()
	_animation.play(&"bell")


func _interact() -> void:
	_sound.play()
	look_up()


func _rest() -> void:
	if _animation.animation != &"bell":
		super()
		return
	_animation.play(&"calm")
	_tween = create_tween()
	_tween.tween_interval(LOOKS_UP_TIME)
	_tween.tween_callback(_animation.play.bind(&"idle"))
