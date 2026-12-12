class_name FloatingText
extends Node2D

@onready var label: Label = $Label

var _timer: float = 1.0
var _duration: float = 1.0

func setup(pos: Vector2, text: String, color := Color.WHITE, duration_sec: float = 0.9) -> void:
	global_position = pos
	_duration = maxf(0.1, duration_sec)
	_timer = _duration
	if label:
		label.text = text
		label.modulate = color

func _process(delta: float) -> void:
	var spd := MatchState.game_speed
	position.y -= 30.0 * delta * spd
	_timer -= delta * spd
	if _timer <= 0.0:
		queue_free()
		return
	modulate.a = clampf(_timer / _duration, 0.0, 1.0)
