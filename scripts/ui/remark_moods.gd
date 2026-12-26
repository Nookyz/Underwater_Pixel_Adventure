class_name RemarkMoods
extends Resource
## In which mood the hero says each remark. Keys are those of localization/remarks.csv;
## a remark that is not listed is said with the usual face.

enum Mood { CALM, THOUGHTFUL, SURPRISED, HAPPY }

@export var thoughtful: Array[StringName] = []
@export var surprised: Array[StringName] = []
@export var happy: Array[StringName] = []


func get_mood(key: StringName) -> Mood:
	if key in thoughtful:
		return Mood.THOUGHTFUL
	if key in surprised:
		return Mood.SURPRISED
	if key in happy:
		return Mood.HAPPY
	return Mood.CALM
