class_name OpponentField
extends Control

var snapshot: Dictionary = {}

func _ready() -> void:
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_STOP
	z_index = 80

func update_snapshot(value: Dictionary) -> void:
	snapshot = value
	queue_redraw()

func _draw() -> void:
	draw_rect(Rect2(Vector2.ZERO, Vector2(1920, 1080)), Color("#101824"))
	var origin := Vector2(148, 58)
	var cell := float(GameData.CELL_SIZE)
	for x in range(GameData.GRID_COLS + 1):
		draw_line(origin + Vector2(x * cell, 0), origin + Vector2(x * cell, GameData.GRID_ROWS * cell), Color("#34404d"))
	for y in range(GameData.GRID_ROWS + 1):
		draw_line(origin + Vector2(0, y * cell), origin + Vector2(GameData.GRID_COLS * cell, y * cell), Color("#34404d"))
	var placed: Dictionary = snapshot.get("placed", {})
	for coord: Vector2i in placed:
		var data: Dictionary = placed[coord]
		var pos := origin + Vector2(coord) * cell + Vector2.ONE * cell * 0.5
		var color := Color("#778080")
		if data.get("type") == "tower":
			color = GameData.RUNES_CONFIG.get(data.get("rune", ""), {}).get("color", color)
		elif data.get("type") == "recipe_tower":
			color = MatchState.recipe_stats.get(data.get("recipe", ""), {}).get("color", color)
		draw_rect(Rect2(pos - Vector2(23, 23), Vector2(46, 46)), color)
	for enemy: Dictionary in snapshot.get("enemies", []):
		var pos: Vector2 = origin + enemy["position"]
		var frame := int(enemy.get("frame", int(Time.get_ticks_msec() / 125)))
		var texture := EnemyVisual.texture_for(str(enemy["type"]), frame, str(enemy.get("pose", "walk")))
		if texture != null:
			var extent := texture.get_size()
			extent *= 56.0 / maxf(extent.x, extent.y)
			var rect := Rect2(pos - extent * 0.5, extent)
			if enemy.get("flip", false):
				rect.size.x *= -1.0
			draw_texture_rect(texture, rect, false, Color(1, 1, 1, float(enemy.get("alpha", 1.0))))
		else:
			draw_circle(pos, 12.0, Color("#c76b65"))
	draw_string(ThemeDB.fallback_font, Vector2(148, 32), "ПОЛЕ СОПЕРНИКА — TAB: вернуться   |   Волна %d   |   Таверна %d/%d" % [int(snapshot.get("wave", 0)), int(snapshot.get("hp", 0)), int(snapshot.get("max_hp", 100))], HORIZONTAL_ALIGNMENT_LEFT, -1, 23, Color("#dab770"))
