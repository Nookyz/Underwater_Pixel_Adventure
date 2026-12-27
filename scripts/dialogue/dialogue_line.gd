class_name DialogueLine
extends Resource
## Something a character says in a talk.

## A key of localization/dialogues.csv.
@export var text: String
## The character has an animation of this name, and one ending in "_talk".
@export var mood := &"calm"
## The character hands over its item with these words.
@export var gives_item := false
