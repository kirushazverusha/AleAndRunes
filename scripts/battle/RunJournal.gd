extends RefCounted

const DIRECTORY := "user://run_logs"

var directory := DIRECTORY
var path := ""
var enabled := not SaveManager._test_mode
var _sources := {}
var _damage := 0.0
var _wave := 0

func _append(row: Dictionary) -> void:
	if not enabled:
		return
	var mode := FileAccess.READ_WRITE
	if path.is_empty():
		if DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path(directory)) != OK:
			_fail()
			return
		var stamp := Time.get_datetime_string_from_system().replace(":", "-")
		var prefix := directory.path_join("run_%s_%d" % [stamp, OS.get_process_id()])
		path = prefix + ".jsonl"
		var suffix := 1
		while FileAccess.file_exists(path):
			path = "%s_%d.jsonl" % [prefix, suffix]
			suffix += 1
		mode = FileAccess.WRITE
	var file := FileAccess.open(path, mode)
	if file == null:
		_fail()
		return
	file.seek_end()
	row["time"] = Time.get_datetime_string_from_system()
	row["wave"] = _wave
	if not file.store_line(JSON.stringify(row)):
		_fail()
	file.close()

func _fail() -> void:
	enabled = false
	push_warning("Не удалось записать журнал забега в " + directory)

func event(name: String, data: Dictionary = {}) -> void:
	if not enabled:
		return
	var row := {"event": name}
	row.merge(data)
	_append(row)

func start(stats: Dictionary, queue: Array[String], interval: float, hp_factor: float, model: RefCounted, custom: bool) -> void:
	if not enabled:
		return
	_wave = stats.wave
	_sources = MatchState.damage_by_source.duplicate()
	_damage = MatchState.total_damage
	var board := {}
	for cell: Vector2i in MatchState.placed_runes:
		board[str(cell)] = MatchState.placed_runes[cell]
	var row := {"event": "start", "difficulty": MatchState.difficulty, "patron": MatchState.patron_god,
		"weather": MatchState.active_weather, "custom": custom, "queue": queue, "board": board,
		"cards": MatchState.card_bonuses, "hp": MatchState.tavern_hp, "max_hp": MatchState.max_tavern_hp,
		"hp_factor": hp_factor, "interval_seconds": interval, "game_speed": MatchState.game_speed,
		"tempo_percent": (1.0 / stats.interval_factor - 1.0) * 100.0, "adaptive": stats.base_budget > 0}
	if stats.has("bet_offered"):
		row.merge({"bet_offered": stats.bet_offered, "bet_extra_count": stats.get("bet_extra_count", 0), "bet_accepted": stats.get("bet_accepted", false)})
	if stats.base_budget > 0:
		var raw := roundi(stats.predicted_budget * model.feedback_factor * model.rhythm_factor(_wave))
		row.merge({"modifiers": stats.modifiers, "budget_clipped": maxi(0, raw - stats.target_budget),
			"base_budget": stats.base_budget, "target_budget": stats.target_budget,
			"predicted_budget": stats.predicted_budget, "actual_wave_cost": stats.actual_wave_cost,
			"boost_percent": (float(stats.target_budget) / stats.base_budget - 1.0) * 100.0,
			"tower_factor": float(stats.predicted_budget) / stats.base_budget,
			"rhythm": model.rhythm_factor(_wave), "feedback_factor": model.feedback_factor,
			"ceiling": model.budget_ceiling(), "perfect_wins": model.perfect_wins})
	_append(row)

func finish(stats: Dictionary, outcome: String, model: RefCounted) -> void:
	if not enabled or _wave == 0:
		return
	var sources := {}
	for key in MatchState.damage_by_source:
		var amount := float(MatchState.damage_by_source[key]) - float(_sources.get(key, 0.0))
		if amount > 0.0:
			sources[key] = amount
	var row := {"event": outcome, "hp_before_regen": stats.tavern_hp, "tavern_damage": stats.tavern_damage,
		"damage": MatchState.total_damage - _damage, "damage_by_source": sources,
		"spawned_count": stats.spawned_count, "leaked_enemies": stats.leaked_enemies,
		"duration_seconds": stats.duration_seconds, "max_depth": stats.max_depth, "p90_depth": stats.p90_depth,
		"bosses": stats.bosses, "elite_count": stats.elite_count, "spawn_hp": stats.spawn_hp,
		"peak_alive": stats.peak_alive}
	if stats.has("bet_offered"):
		row.merge({"bet_accepted": stats.get("bet_accepted", false), "bet_won": stats.get("bet_won", false), "bet_reward": stats.get("bet_reward", "")})
	if outcome in ["cleared", "victory"]:
		row.merge({"mean_depth": stats.mean_depth, "clear_seconds": stats.clear_time})
		if stats.base_budget > 0:
			row.merge({"feedback_after": model.feedback_factor, "perfect_wins_after": model.perfect_wins,
				"ceiling_after": model.budget_ceiling()})
	_append(row)
	_wave = 0
