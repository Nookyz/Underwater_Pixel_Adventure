extends TextureButton
## A bubble with a gear that turns while the cursor is over it.

@onready var _gear: AnimatedSprite2D = $Gear


func _ready() -> void:
	mouse_entered.connect(_gear.play)
	mouse_exited.connect(_gear.stop)
