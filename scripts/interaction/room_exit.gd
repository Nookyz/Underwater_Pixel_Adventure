class_name RoomExit
extends Interactable
## Way to another room. The player swims to "Approach" and the room changes.
## The scale of "Approach" sets how small the player gets for exits in the distance.

## Where the way leads; the cursor turns into this arrow.
enum Direction { LEFT, RIGHT, UP, DOWN }

@export_file("*.tscn") var target_room: String
## Marker in the target room where the player appears.
@export var target_entry := &"Entry"
## Up also stands for a way into the distance.
@export var direction := Direction.LEFT
## The way is closed until this flag is set. Empty: always open.
@export var required_flag: StringName


func _ready() -> void:
	super()
	_update_open()
	GameState.changed.connect(_update_open)


func _get_cursor_shape() -> Input.CursorShape:
	return GameCursor.EXIT_SHAPES[direction]


func _update_open() -> void:
	input_pickable = required_flag == &"" or GameState.has_flag(required_flag)
