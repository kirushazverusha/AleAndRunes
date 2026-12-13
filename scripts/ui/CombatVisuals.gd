class_name CombatVisuals
extends Node

static var effects_enabled: bool = true

static func set_enabled(value: bool) -> void:
	effects_enabled = value
	ImpactBurst.effects_enabled = value

static func spawn_projectile_trail(parent: Node, at: Vector2, end_at: Vector2, tint: Color) -> void:
	if not effects_enabled or not is_instance_valid(parent):
		return
	var trail := Line2D.new()
	trail.width = 3.0
	trail.default_color = Color(tint, 0.55)
	trail.points = PackedVector2Array([at, end_at])
	parent.add_child(trail)
	trail.add_to_group("combat_fx_trail")
	var tw := parent.create_tween()
	tw.tween_property(trail, "modulate:a", 0.0, 7.0 / 60.0)
	tw.tween_callback(trail.queue_free)

static func spawn_aura_frost(parent: Node2D, center: Vector2, radius: float, tint: Color = Color(0.65, 0.85, 1.0, 0.3)) -> Node2D:
	if not effects_enabled:
		return null
	var frost := Node2D.new()
	frost.position = center
	parent.add_child(frost)
	frost.add_to_group("combat_fx_frost")
	var ring := Line2D.new()
	ring.width = 2.0
	ring.default_color = tint
	var pts := PackedVector2Array()
	for i in range(25):
		var a := TAU * float(i) / 24.0
		pts.append(Vector2(cos(a), sin(a)) * radius)
	ring.points = pts
	frost.add_child(ring)
	return frost

static func draw_lightning(line: Line2D, points: PackedVector2Array, tint: Color) -> void:
	if not effects_enabled:
		return
	line.default_color = tint
	line.points = points
