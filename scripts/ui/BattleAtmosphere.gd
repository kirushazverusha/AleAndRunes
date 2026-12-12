class_name BattleAtmosphere
extends Node2D

const FIELD_SIZE := Vector2(1463.0, 1001.0)
var elapsed := 0.0
var weather := ""

func _ready() -> void:
	z_index = -2
	queue_redraw()

func set_weather(value: String) -> void:
	if weather == value:
		return
	weather = value
	queue_redraw()

func _process(delta: float) -> void:
	elapsed += delta
	if weather != "":
		queue_redraw()

func _draw() -> void:
	# Мягкое затемнение по краям поля повторяет атмосферный слой Pygame.
	var edge := Color(0.02, 0.04, 0.07, 0.16)
	draw_rect(Rect2(0, 0, FIELD_SIZE.x, 70), edge)
	draw_rect(Rect2(0, FIELD_SIZE.y - 78, FIELD_SIZE.x, 78), Color(edge, 0.22))
	draw_rect(Rect2(0, 0, 70, FIELD_SIZE.y), Color(edge, 0.20))
	draw_rect(Rect2(FIELD_SIZE.x - 70, 0, 70, FIELD_SIZE.y), Color(edge, 0.20))

	if weather == "snow" or weather == "frost":
		for i in 32:
			var x := fmod(float(i * 173) + elapsed * (18.0 + float(i % 5) * 4.0), FIELD_SIZE.x)
			var y := fmod(float(i * 97) + elapsed * (32.0 + float(i % 4) * 5.0), FIELD_SIZE.y)
			draw_circle(Vector2(x, y), 1.5 + float(i % 3) * 0.5, Color(0.72, 0.88, 0.95, 0.28))
	elif weather == "storm":
		for i in 24:
			var x := fmod(float(i * 211) + elapsed * 120.0, FIELD_SIZE.x + 120.0) - 60.0
			var y := fmod(float(i * 83) + elapsed * 210.0, FIELD_SIZE.y)
			draw_line(Vector2(x, y), Vector2(x - 15.0, y + 34.0), Color(0.54, 0.72, 0.86, 0.20), 1.5)
		if fmod(elapsed, 4.0) < 0.10:
			draw_rect(Rect2(0, 0, FIELD_SIZE.x, FIELD_SIZE.y), Color(0.58, 0.72, 0.92, 0.08))
