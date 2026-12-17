class_name BattleAtmosphere
extends Node2D

var field_size := Vector2(1463.0, 1001.0)
var portal_pos := Vector2(192.5, 38.5)
var tavern_pos := Vector2(1424.5, 962.5)

func configure_from_map(map: MapTemplate) -> void:
	if map == null:
		return
	field_size = map.get_field_size()
	portal_pos = map.cell_center(map.get_spawn_cell())
	tavern_pos = map.cell_center(map.get_tavern_cell())
	illustrated = map.illustrated_effects
	queue_redraw()

var elapsed := 0.0
var weather := ""
var illustrated := true
var lightning_flash := 0.0
var lightning_target := Vector2.ZERO

func _ready() -> void:
	z_index = -8
	queue_redraw()

func set_weather(value: String) -> void:
	if weather == value:
		return
	weather = value
	queue_redraw()

func set_illustrated(value: bool) -> void:
	illustrated = value
	queue_redraw()

func trigger_lightning(target: Vector2 = Vector2.ZERO) -> void:
	# Вспышка запускается только фактическим событием грозовой молнии.
	lightning_flash = 0.12
	lightning_target = target
	queue_redraw()

func _process(delta: float) -> void:
	elapsed += delta
	lightning_flash = maxf(0.0, lightning_flash - delta)
	if weather != "" or lightning_flash > 0.0:
		queue_redraw()

func _draw() -> void:
	# Мягкое затемнение по краям поля повторяет атмосферный слой Pygame.
	var edge := Color(0.02, 0.04, 0.07, 0.16)
	draw_rect(Rect2(0, 0, field_size.x, 70), edge)
	draw_rect(Rect2(0, field_size.y - 78, field_size.x, 78), Color(edge, 0.22))
	draw_rect(Rect2(0, 0, 70, field_size.y), Color(edge, 0.20))
	draw_rect(Rect2(field_size.x - 70, 0, 70, field_size.y), Color(edge, 0.20))
	if not illustrated:
		# На резервной карте иллюстрационные привязки намеренно отключены.
		_draw_edge_debris()
		_draw_weather()
		return

	_draw_tavern_smoke()
	_draw_portal_sparks()
	_draw_edge_debris()
	_draw_weather()

func _draw_tavern_smoke() -> void:
	var wind := _wind_vector()
	var chimney := tavern_pos + Vector2(-72, -142)
	for i in range(7):
		var phase := elapsed * (0.34 + float(i % 3) * 0.06) + float(i) * 0.83
		var p := chimney + Vector2(sin(phase) * 9.0, -float(i) * 18.0) + wind * (float(i) * 0.7)
		draw_circle(p, 8.0 + float(i % 3) * 3.0, Color(0.17, 0.22, 0.25, 0.12 - float(i) * 0.012))

func _draw_portal_sparks() -> void:
	for i in range(12):
		var phase := fmod(elapsed * (0.45 + float(i % 4) * 0.08) + float(i) * 0.17, 1.0)
		var angle := float(i) * 2.399 + elapsed * 0.25
		var p := portal_pos + Vector2(cos(angle) * (18.0 + phase * 25.0), sin(angle) * (28.0 + phase * 34.0))
		draw_circle(p, 1.2 + (1.0 - phase) * 1.4, Color(0.40, 0.95, 0.89, (1.0 - phase) * 0.65))

func _draw_edge_debris() -> void:
	var max_y: int = maxi(64, int(field_size.y) - 36)
	for i in range(28):
		var x := fmod(float(i * 193) + elapsed * (9.0 + float(i % 5)), field_size.x)
		var y := 18.0 + float((i * 71) % max_y)
		if i % 2 == 0:
			x = fmod(float(i * 47), 120.0) + elapsed * (3.0 + float(i % 3))
		else:
			x = field_size.x - fmod(float(i * 53), 120.0) - elapsed * (3.0 + float(i % 3))
		x = fmod(x + field_size.x, field_size.x)
		var size := 2.0 + float(i % 3)
		draw_line(Vector2(x, y), Vector2(x + 5.0 * sin(elapsed + i), y + size), Color(0.68, 0.53, 0.28, 0.28), 1.4)

func _draw_weather() -> void:
	if weather == "dense_fog":
		var fog_w: float = maxf(200.0, field_size.x - 420.0)
		var fog_h: int = maxi(120, int(field_size.y * 0.45))
		for i in range(10):
			var p := Vector2(210.0 + fmod(float(i * 181) + elapsed * (8.0 + i % 3), fog_w), field_size.y * 0.3 + float((i * 83) % fog_h))
			draw_circle(p, 90.0 + float(i % 3) * 25.0, Color(0.45, 0.68, 0.60, 0.035))
		for i in range(18):
			var p := Vector2(fmod(float(i * 151) + elapsed * 5.0, field_size.x), 100.0 + float((i * 97) % maxi(120, int(field_size.y) - 200)))
			draw_circle(p, 34.0, Color(0.46, 0.65, 0.59, 0.025))
	elif weather == "blizzard":
		for i in range(46):
			var p := Vector2(fmod(float(i * 173) + elapsed * (68.0 + float(i % 5) * 9.0), field_size.x), fmod(float(i * 97) + elapsed * 88.0, field_size.y))
			draw_line(p, p + Vector2(-18.0, 25.0), Color(0.78, 0.92, 1.0, 0.36), 1.5)
	elif weather == "storm":
		for i in range(34):
			var p := Vector2(fmod(float(i * 211) + elapsed * 155.0, field_size.x + 120.0) - 60.0, fmod(float(i * 83) + elapsed * 250.0, field_size.y))
			draw_line(p, p + Vector2(-20.0, 40.0), Color(0.54, 0.72, 0.86, 0.23), 1.5)
	elif weather == "blood_moon":
		draw_circle(Vector2(field_size.x - 118.0, 116.0), 82.0, Color(0.68, 0.10, 0.12, 0.10))

	if lightning_flash > 0.0:
		draw_rect(Rect2(Vector2.ZERO, field_size), Color(0.78, 0.88, 1.0, lightning_flash * 0.55))
		if lightning_target != Vector2.ZERO:
			draw_line(Vector2(field_size.x - 180, 0), lightning_target, Color(1.0, 0.94, 0.62, lightning_flash * 4.0), 3.0)

func _wind_vector() -> Vector2:
	return Vector2(-18.0 if weather in ["blizzard", "storm"] else -5.0, 0.0)
