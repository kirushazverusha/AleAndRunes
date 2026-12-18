extends PanelContainer

var title := Label.new()
var total := Label.new()
var details := Label.new()
var _timer := 0.0

func _ready() -> void:
	name = "WaveBalancePanel"
	position = Vector2(16, 64)
	z_index = 15
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_theme_stylebox_override("panel", UiTheme.make_box(Color("#101924f5"), UiTheme.COL_GOLD, 2, 8, 14))
	var box := VBoxContainer.new()
	box.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(box)
	for label: Label in [title, total, details]:
		label.mouse_filter = Control.MOUSE_FILTER_IGNORE
		label.add_theme_font_override("font", UiTheme.ui_font())
		label.add_theme_font_size_override("font_size", 19 if label == total else 16)
		box.add_child(label)
	title.add_theme_color_override("font_color", UiTheme.COL_GOLD)
	total.add_theme_color_override("font_color", Color("#85e5de"))
	visibility_changed.connect(func(): set_process(visible))

func _process(delta: float) -> void:
	_timer -= delta
	if _timer <= 0.0:
		refresh()

func refresh() -> void:
	_timer = 0.25
	var battle = get_parent()
	var active := MatchState.wave_in_progress
	var wave := MatchState.wave_number if active else MatchState.wave_number + 1
	var info: Dictionary = battle._wave_stats if active else battle._wave_budget_info(wave)
	title.text = "B / И   ·   %s ВОЛНА %d" % ["ТЕКУЩАЯ" if active else "СЛЕДУЮЩАЯ", wave]
	if info.get("base_budget", -1) <= 0:
		total.text = "Адаптация отключена"
		details.text = ""
		return
	var model = battle._adaptive_balance
	var target: int = info.target_budget if active else info.budget
	var ratio: float = float(target) / info.base_budget
	total.text = "Общее усиление бюджета  %+.1f%%" % ((ratio - 1.0) * 100.0)
	var interval := float(GameData.WAVE_SPAWN_INTERVALS.get(wave, 60)) / 60.0 * float(info.interval_factor)
	var lines := PackedStringArray([
		"Эталон %d   →   Цель %d" % [info.base_budget, target],
		"Поправка башен ×%.2f   ·   Ритм ×%.2f" % [float(info.predicted_budget) / info.base_budget, model.rhythm_factor(wave)],
		"Адаптация ×%.3f   ·   Предел %.0f%%" % [model.feedback_factor, 100.0 * model.budget_ceiling()],
		"Идеальных побед подряд   %d" % model.perfect_wins,
		"Интервал %.2f с   ·   Темп %+.1f%%" % [interval, (1.0 / info.interval_factor - 1.0) * 100.0],
	])
	if active:
		lines.append("Потрачено %d   ·   Прорывы %d" % [info.actual_wave_cost, info.leaked_enemies])
	var mods: Dictionary = info.modifiers if active else model.modifiers(wave)
	lines.append("HP +%.1f%%   ·   Скорость +%.1f%%   ·   Элита %.1f%%" % [
		100.0 * (mods.hp - 1.0), 100.0 * (mods.speed - 1.0), 100.0 * mods.elite_share])
	if not model.history.is_empty():
		var last: Dictionary = model.history.back()
		lines.append("Волна %d   ·   Глубина %.1f%%" % [last.wave, 100.0 * last.mean_depth])
		lines.append("Макс. глубина %.1f%%   ·   Элита %d" % [last.get("max_depth", 0.0) * 100.0, last.get("elite_count", 0)])
		lines.append("Зачистка %.1f с   ·   Прорывы %d" % [last.clear_time, last.leaked_enemies])
	details.text = "\n".join(lines)
	reset_size()
