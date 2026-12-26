class_name Remarks
extends RefCounted
## Finds what the hero says about a thing: "LOOK_REEF_CLAM" in localization/remarks.csv.
## A state can have a text of its own: "LOOK_REEF_CLAM_EMPTY".


## Returns an empty string if the hero has nothing to say.
static func find(id: String, state := "") -> String:
	if id == "":
		return ""
	var key := "LOOK_" + id
	for candidate: String in ([key + "_" + state, key] if state else [key]):
		var text := String(TranslationServer.translate(candidate))
		if text != candidate:
			return text
	return ""
