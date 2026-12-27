class_name SaveGame
extends RefCounted
## The one file with the progress of the player. It is written by itself after every change,
## so there is nothing to press and nothing to lose.

const BROKEN_SUFFIX := ".broken"
const TEMPORARY_SUFFIX := ".tmp"

## Tests point it elsewhere to leave the real progress alone.
static var path := "user://progress.json"


## Fills GameState from the file. Without a usable file GameState is empty and this returns false.
static func load_progress() -> bool:
	GameState.reset()
	if not FileAccess.file_exists(path):
		return false
	var data: Variant = JSON.parse_string(FileAccess.get_file_as_string(path))
	if data is Dictionary and GameState.from_dict(data):
		return true
	push_warning("Cannot read the progress in %s, it is kept as %s" % [path, path + BROKEN_SUFFIX])
	DirAccess.rename_absolute(path, path + BROKEN_SUFFIX)
	return false


## Writes a second file first: if the computer goes off meanwhile, the old progress is still whole.
## Returns false if nothing could be written.
static func save_progress() -> bool:
	var file := FileAccess.open(path + TEMPORARY_SUFFIX, FileAccess.WRITE)
	if file == null:
		push_error("Cannot save the progress: %s" % error_string(FileAccess.get_open_error()))
		return false
	var is_written := file.store_string(JSON.stringify(GameState.to_dict(), "\t"))
	file.close()
	if not is_written:
		push_error("Cannot save the progress: the disk may be full")
		return false
	var error := DirAccess.rename_absolute(path + TEMPORARY_SUFFIX, path)
	if error != OK:
		push_error("Cannot save the progress: %s" % error_string(error))
	return error == OK
