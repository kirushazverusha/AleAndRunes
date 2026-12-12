class_name DamageStatsPanel
extends Node2D

const PANEL_SIZE := Vector2(300, 500)
var elapsed := 0.0

func _ready() -> void:
	z_index = 2
	queue_redraw()

func _process(delta: float) -> void:
	elapsed += delta
	queue_redraw()

func _draw() -> void:
	draw_string(ThemeDB.fallback_font, Vector2(15, 34), "СТАТИСТИКА УРОНА", HORIZONTAL_ALIGNMENT_LEFT, -1, 18, Color("#f0e2bd"))
	var values: Array[Dictionary] = []
	var total := 0.0
	for key in MatchState.damage_by_source.keys():
		var amount := float(MatchState.damage_by_source[key])
		values.append({"key": str(key), "amount": amount})
		total += amount
	values.sort_custom(func(a: Dictionary, b: Dictionary): return a["amount"] > b["amount"])
	var y := 72.0
	for item in values.slice(0, 7):
		var amount: float = item["amount"]
		var ratio := clampf(amount / maxf(total, 1.0), 0.0, 1.0)
		draw_string(ThemeDB.fallback_font, Vector2(15, y), item["key"], HORIZONTAL_ALIGNMENT_LEFT, 155, 15, Color("#d9e1e6"))
		draw_string(ThemeDB.fallback_font, Vector2(245, y), str(int(amount)), HORIZONTAL_ALIGNMENT_RIGHT, 40, 15, Color("#dab770"))
		draw_rect(Rect2(15, y + 8, 270, 7), Color("#111b24"), true)
		draw_rect(Rect2(15, y + 8, 270 * ratio, 7), Color("#5db6b0"), true)
		y += 43.0
	draw_line(Vector2(15, PANEL_SIZE.y - 62), Vector2(285, PANEL_SIZE.y - 62), Color("#967d59", 0.65), 1.0)
	draw_string(ThemeDB.fallback_font, Vector2(15, PANEL_SIZE.y - 30), "Всего: %d" % int(total), HORIZONTAL_ALIGNMENT_LEFT, -1, 17, Color("#f0e2bd"))
