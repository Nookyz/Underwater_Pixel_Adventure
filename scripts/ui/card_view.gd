extends ItemView
## A card of the library, large. The picture has the name of the card.

const PICTURE := "res://assets/ui/cards/%s.png"

@onready var _picture: TextureRect = $Picture


func _ready() -> void:
	_picture.texture = load(PICTURE % item.id)
