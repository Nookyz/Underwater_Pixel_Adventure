class_name Remarks
extends RefCounted
## Finds what the hero says about a thing: "LOOK_REEF_CLAM" in localization/remarks.csv.
## A state can have texts of its own: "LOOK_REEF_CLAM_EMPTY". More remarks about the same thing
## end in _2, _3 and take turns.

## How often each remark was asked for since the game was started.
static var _asked: Dictionary[String, int] = {}


## Returns an empty string if the hero has nothing to say. Asked again, it says the next remark.
static func tell(id: String, state := "") -> String:
	if id == "":
		return ""
	var key := "LOOK_" + id
	if state and _has_text(key + "_" + state):
		key += "_" + state
	if not _has_text(key):
		return ""
	var count := 1
	while _has_text("%s_%d" % [key, count + 1]):
		count += 1
	var turn: int = _asked.get(key, 0)
	_asked[key] = turn + 1
	var number := turn % count + 1
	return TranslationServer.translate(key if number == 1 else "%s_%d" % [key, number])


static func _has_text(key: String) -> bool:
	return TranslationServer.translate(key) != StringName(key)
