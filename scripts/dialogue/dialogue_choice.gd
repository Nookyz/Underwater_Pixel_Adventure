class_name DialogueChoice
extends Resource
## An answer the player can pick.

## A key of localization/dialogues.csv.
@export var text: String
## ID of the part that follows. Empty: the talk is over.
@export var next: StringName
