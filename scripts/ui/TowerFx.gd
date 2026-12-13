class_name TowerFx
extends Node2D

## Real-time presentation of placement, upgrades and recipes.
var events: Dictionary = {}

static func signature(data: Dictionary) -> String:
	return "%s|%s|%s" % [str(data.get("rune", "")), str(data.get("recipe", "")), str(data.get("level", 0))]

func start(data: Dictionary, cell: Vector2i, sources: Array = []) -> void:
	var clean: Array = []
	for source in sources:
		if source != cell:
			clean.append(source)
	events[cell] = {"started": Time.get_ticks_msec(), "duration": 1100.0 if data.has("recipe") else (800.0 if not clean.is_empty() else 420.0), "sources": clean, "signature": signature(data)}
	queue_redraw()

func cancel(cell: Vector2i) -> void:
	events.erase(cell)
	queue_redraw()

func _process(_delta: float) -> void:
	var now := Time.get_ticks_msec()
	for cell in events.keys().duplicate():
		var e: Dictionary = events[cell]
		if float(now - int(e["started"])) >= float(e["duration"]):
			events.erase(cell)
	queue_redraw()

func _field_pos(cell: Vector2i) -> Vector2:
	return Vector2(cell.x * GameData.CELL_SIZE + GameData.CELL_SIZE * 0.5, cell.y * GameData.CELL_SIZE + GameData.CELL_SIZE * 0.5)

func _draw() -> void:
	if not CombatVisuals.effects_enabled:
		return
	var now := Time.get_ticks_msec()
	for cell in events:
		var e: Dictionary = events[cell]
		var t := clampf(float(now - int(e["started"])) / float(e["duration"]), 0.0, 1.0)
		var center := _field_pos(cell)
		var sources: Array = e["sources"]
		var color := Color("#f5c96b")
		if not sources.is_empty() and t < 0.48:
			var p := clampf(t / 0.38, 0.0, 1.0)
			for source in sources:
				var points := PackedVector2Array()
				var start := _field_pos(source)
				for i in range(13):
					var u := clampf(p - float(12 - i) * 0.02, 0.0, 1.0)
					points.append(start.lerp(center, u) + Vector2(0, -88.0 * u * (1.0 - u)))
				draw_polyline(points, Color("#fff2c6", (1.0 - t) * 0.9), 2.0, true)
		var arrival := 0.38 if not sources.is_empty() else 0.0
		var p2 := clampf((t - arrival) / maxf(0.01, 1.0 - arrival), 0.0, 1.0)
		var radius := (36.0 + 15.0 * p2) if not sources.is_empty() else (13.0 + 28.0 * p2)
		draw_arc(center, radius, 0.0, TAU, 40, Color(color, 0.85 * (1.0 - p2)), 2.0)
		for i in range(12):
			var a := TAU * float(i) / 12.0
			var r := (31.0 + float(i % 3) * 9.0) * sqrt(p2)
			draw_circle(center + Vector2(cos(a), sin(a)) * r, 2.0, Color("#ffedb3", 0.8 * (1.0 - p2)))

