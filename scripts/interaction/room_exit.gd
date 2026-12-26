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


func _get_cursor_shape() -> Input.CursorShape:
	return GameCursor.EXIT_SHAPES[direction]
