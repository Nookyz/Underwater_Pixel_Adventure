class_name DialogueData
extends Resource
## A whole talk. It begins with the first part; the answers lead to the others.

@export var parts: Array[DialoguePart] = []


func get_start() -> DialoguePart:
	return parts.front() as DialoguePart


## Returns null for an empty ID: the talk is over.
func get_part(id: StringName) -> DialoguePart:
	if id == &"":
		return null
	for part in parts:
		if part.id == id:
			return part
	push_error("%s has no part %s" % [resource_path, id])
	return null
