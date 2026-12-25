class_name RoomExit
extends Interactable
## Way to another room. The player swims to "Approach" and the room changes.
## The scale of "Approach" sets how small the player gets for exits in the distance.

@export_file("*.tscn") var target_room: String
## Marker in the target room where the player appears.
@export var target_entry := &"Entry"
