class_name ImpactBurst
extends Node2D

var tint := Color.WHITE
var critical := false
var age := 0.0
var duration := 0.16

func setup(at: Vector2, color: Color, is_critical: bool = false) -> void:
	position = at
	tint = color
	critical = is_critical
	duration = 0.24 if critical else 0.16
	queue_redraw()

func _process(delta: float) -> void:
	age += delta
	queue_redraw()
	if age >= duration:
		queue_free()

func _draw() -> void:
	var p := clampf(age / duration, 0.0, 1.0)
	var alpha := 1.0 - p
	var radius := lerpf(5.0, 25.0 if critical else 18.0, p)
	draw_circle(Vector2.ZERO, radius * 0.35, Color(tint, alpha * 0.5))
	draw_arc(Vector2.ZERO, radius, 0.0, TAU, 20, Color(tint, alpha * 0.9), 2.5)
	var rays := 10 if critical else 6
	for i in range(rays):
		var a := TAU * float(i) / float(rays) + (0.18 if critical else 0.0)
		var inner := Vector2(cos(a), sin(a)) * radius * 0.55
		var outer := Vector2(cos(a), sin(a)) * (radius + (8.0 if critical else 4.0))
		draw_line(inner, outer, Color(tint, alpha), 2.0 if critical else 1.5)
