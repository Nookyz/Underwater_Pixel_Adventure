class_name DialoguePart
extends Resource
## Lines said one after another, then the answers to pick from.

## Unique within its talk.
@export var id: StringName
@export var lines: Array[DialogueLine] = []
## At most as many as [Dialogue] has buttons. Empty: the talk is over.
@export var choices: Array[DialogueChoice] = []
