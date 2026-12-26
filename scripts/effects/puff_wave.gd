class_name PuffWave
extends Node2D
## Ring of water that spreads from the hero when it puffs up. Drawn in whole art pixels.

const BLOCK := 3.0
const TIME := 0.55
const START_RADIUS := 100.0
const DOTS := 110
const COLOR := Color(0.75, 0.96, 0.94)

var _radius := 0.0
var _strength := 0.0
var _tween: Tween = null


func _draw() -> void:
	if _strength <= 0.0:
		return
	for ring in 2:  # a fainter one follows
		var radius := _radius - ring * 27.0
		if radius < START_RADIUS:
			continue
		for i in DOTS:
			if (i + ring * 4) % 11 > 7:  # broken into arcs
				continue
			var side := BLOCK * (1.0 if ring else 2.0)
			var point := (Vector2.from_angle(TAU * i / DOTS) * radius / BLOCK).round() * BLOCK
			var alpha := _strength * (0.5 if ring else 0.85)
			draw_rect(Rect2(point, Vector2(side, side)), Color(COLOR, alpha))


func spread(radius: float) -> void:
	if _tween:
		_tween.kill()
	var set_progress := func(progress: float) -> void:
		_radius = lerpf(START_RADIUS, radius, progress)
		_strength = 1.0 - progress * progress
		queue_redraw()
	_tween = create_tween()
	_tween.tween_method(set_progress, 0.0, 1.0, TIME).set_trans(Tween.TRANS_QUAD).set_ease(
		Tween.EASE_OUT
	)
