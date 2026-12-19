class_name DamageStatsPanel
extends Node2D

const Type := preload("res://scripts/ui/BattleType.gd")
const STATS_H := 500
const COMPACT_H := 350
var compact := false
const SOURCE_COLORS := [Color("#dc3c3c"), Color("#3c8cdc"), Color("#62cf77"), Color("#ffdc50"), Color("#c878f0"), Color("#78c8ff"), Color("#dc965a"), Color("#a573d2")]
var _color_cache: Dictionary = {}

func _ready() -> void:
	position.y = 10
	for rname: String in GameData.RUNES_CONFIG.keys():
		_color_cache[rname] = GameData.RUNES_CONFIG[rname].get("color", Color.WHITE)
	for rec: Dictionary in MatchState.recipe_stats.values():
		_color_cache[str(rec.get("name", ""))] = rec.get("color", Color.WHITE)
	queue_redraw()

func _draw() -> void:
	draw_string(Type.heading(), Vector2(15, 34), "СТАТИСТИКА УРОНА", HORIZONTAL_ALIGNMENT_LEFT, -1, 18, Color("#dbecef"))
	var values: Array[Dictionary] = []
	var total := 0.0
	var color_index := 0
	for key in MatchState.damage_by_source.keys():
		var amount := float(MatchState.damage_by_source[key])
		var color: Color = _color_cache.get(str(key), SOURCE_COLORS[color_index % SOURCE_COLORS.size()])
		values.append({"key": str(key), "amount": amount, "color": color})
		color_index += 1
		total += amount
	values.sort_custom(func(a: Dictionary, b: Dictionary): return a["amount"] > b["amount"])
	if values.is_empty():
		draw_string(ThemeDB.fallback_font, Vector2(15, 80), "Пока нет нанесённого урона", HORIZONTAL_ALIGNMENT_LEFT, 270, 15, UiTheme.COL_DIM)
	var y := 76.0
	for item in values.slice(0, 8):
		var amount: float = item["amount"]
		var ratio := clampf(amount / maxf(total, 1.0), 0.0, 1.0)
		var source_name := str(item["key"])
		var value_text := "%d    %d%%" % [int(amount), roundi(ratio * 100)]
		var value_width := ceili(ThemeDB.fallback_font.get_string_size(value_text, HORIZONTAL_ALIGNMENT_LEFT, -1, 16).x) + 2
		var source_width := 270 - value_width - 12
		while source_name.length() > 2 and ThemeDB.fallback_font.get_string_size(source_name + "…", HORIZONTAL_ALIGNMENT_LEFT, -1, 15).x > source_width:
			source_name = source_name.left(source_name.length() - 1)
		if source_name != str(item["key"]):
			source_name += "…"
		draw_string(ThemeDB.fallback_font, Vector2(15, y), source_name, HORIZONTAL_ALIGNMENT_LEFT, source_width, 15, Color("#d9e1e6"))
		draw_string(ThemeDB.fallback_font, Vector2(285 - value_width, y), value_text, HORIZONTAL_ALIGNMENT_RIGHT, value_width, 16, Color("#8bcaca"))
		var bar := Rect2(15, y + (5 if compact else 8), 270, 4 if compact else 7)
		draw_rect(bar, Color("#111b24"), true)
		bar.size.x *= ratio
		draw_rect(bar, item["color"], true)
		y += 48.0
	var divider := y + 4.0
	draw_line(Vector2(15, divider), Vector2(285, divider), Color("#587581", 0.65), 1.0)
	draw_string(Type.serif(), Vector2(15, divider + 30), "Всего: %d" % int(total), HORIZONTAL_ALIGNMENT_LEFT, -1, 17, Color("#dbecef"))
