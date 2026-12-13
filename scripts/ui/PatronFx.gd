class_name PatronFx
extends Node2D

const MAX_EFFECTS := 16
var patron_id := "none"
var effects: Array[Dictionary] = []
var elapsed := 0.0

func set_patron(value: String) -> void:
	patron_id = value
	queue_redraw()

func add_effect(kind: String, position: Vector2, color: Color = Color.WHITE) -> void:
	if patron_id == "none":
		return
	effects.push_front({"kind": kind, "position": position, "color": color, "age": 0.0})
	if effects.size() > MAX_EFFECTS:
		effects.resize(MAX_EFFECTS)
	queue_redraw()

func record_thor_hit(position: Vector2) -> void:
	add_effect("thor", position, Color("#ffd75a"))

func record_loki_crit(position: Vector2) -> void:
	add_effect("loki", position, Color("#7de691"))

func record_freya_heal(position: Vector2, amount: int) -> void:
	add_effect("freya:%d" % amount, position, Color("#f591d2"))

func snapshot() -> Array[Dictionary]:
	var result: Array[Dictionary] = []
	for fx in effects:
		result.append({"kind": fx.kind, "position": fx.position, "color": fx.color, "age": fx.age})
	return result

func apply_snapshot(value: Array) -> void:
	effects.clear()
	for raw in value.slice(0, MAX_EFFECTS):
		if raw is Dictionary:
			effects.append(raw.duplicate(true))
	queue_redraw()

func _process(delta: float) -> void:
	for fx in effects:
		fx.age = float(fx.get("age", 0.0)) + delta
	effects = effects.filter(func(fx: Dictionary) -> bool: return float(fx.get("age", 0.0)) < 0.75)
	queue_redraw()

func _draw() -> void:
	for fx in effects:
		var age := float(fx.get("age", 0.0))
		var alpha := clampf(1.0 - age / 0.75, 0.0, 1.0)
		var p: Vector2 = fx.get("position", Vector2.ZERO)
		var col: Color = fx.get("color", Color.WHITE)
		var kind := str(fx.get("kind", ""))
		if kind.begins_with("freya"):
			for i in range(5):
				draw_circle(p + Vector2.from_angle(float(i) * TAU / 5.0 + age) * (8.0 + age * 10.0), 3.0, Color(col, alpha))
		else:
			draw_circle(p, 8.0 + age * 10.0, Color(col, alpha * 0.24))
			draw_arc(p, 12.0 + age * 12.0, 0.0, TAU, 16, Color(col, alpha), 2.0)
			if kind == "loki":
				draw_line(p + Vector2(-7, 0), p + Vector2(7, 0), Color(col, alpha), 2.0)
