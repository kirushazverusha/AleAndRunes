extends Node

const BATTLE_SCENE := preload("res://scenes/battle/Battle.tscn")
const FX := preload("res://scripts/ui/CombatVisuals.gd")

var _failures: Array[String] = []

func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	if not OS.get_cmdline_user_args().has("--test"):
		_fail("CombatPreview requires --test")
		_finish()
		return
	await _run_preview()
	_finish()

func _run_preview() -> void:
	for mode in [1, 2]:
		var with_fx := await _run_battle(mode, true)
		var without_fx := await _run_battle(mode, false)
		if with_fx.total_damage != without_fx.total_damage:
			_fail("mode %d: FX changed total damage" % mode)
		if with_fx.damage_by_source != without_fx.damage_by_source:
			_fail("mode %d: FX changed source damage" % mode)
		if with_fx.tavern_hp != without_fx.tavern_hp or with_fx.completed_waves != without_fx.completed_waves:
			_fail("mode %d: FX changed battle outcome" % mode)

func _run_battle(mode: int, enable_fx: bool) -> Dictionary:
	FX.set_enabled(enable_fx)
	seed(42)
	SaveManager.data = SaveManager.make_empty_save()
	MatchState.reset_for_new_run()
	AudioManager.enabled = false
	MatchState.game_speed = mode
	var battle = BATTLE_SCENE.instantiate()
	battle.process_mode = Node.PROCESS_MODE_PAUSABLE
	add_child(battle)
	battle.net_apply_wall(Vector2i(3, 0))
	battle.net_apply_wall(Vector2i(3, 2))
	battle.net_apply_wall(Vector2i(3, 4))
	battle.net_apply_tower(Vector2i(3, 1), "Уруз", 1)
	battle.net_apply_tower(Vector2i(3, 3), "Иса", 1)
	var cells: Array[Vector2i] = [Vector2i(3, 5)]
	battle._apply_recipe_craft("mjoelnir", cells, Vector2i(3, 5))
	battle._launch_wave_now()
	MatchState.game_speed = mode
	battle._spawn_queue.clear()
	for i in 15:
		battle._spawn_queue.append("small_rat")
	battle._spawn_interval = 0.17
	await _pause_probe(battle)
	var elapsed := 0.0
	var peak_fx := {"trail": 0, "burst": 0, "frost": 0, "lightning": 0}
	var seen_fx := {}
	while MatchState.wave_in_progress and elapsed < 90.0:
		await get_tree().process_frame
		var current_fx := _fx_counts()
		for key in current_fx:
			peak_fx[key] = maxi(peak_fx[key], current_fx[key])
			if not enable_fx and current_fx[key] > 0:
				_fail("mode %d: FX appeared while disabled: %s" % [mode, key])
			if enable_fx and current_fx[key] > 0 and not seen_fx.has(key):
				seen_fx[key] = true
				if not DisplayServer.get_name().to_lower().contains("headless"):
					await _capture_first_frame("mode%d_%s_f%d" % [mode, key, Engine.get_process_frames()])
		elapsed += get_process_delta_time()
	if MatchState.wave_in_progress:
		_fail("mode %d: wave timeout" % mode)
	if enable_fx:
		for key in ["trail", "burst", "frost", "lightning"]:
			if not seen_fx.has(key):
				_fail("mode %d: FX group never appeared: %s" % [mode, key])
	else:
		for key in peak_fx:
			if peak_fx[key] > 0:
				_fail("mode %d: disabled FX peak is non-zero: %s=%d" % [mode, key, peak_fx[key]])
	var result := {
		"total_damage": MatchState.total_damage,
		"damage_by_source": MatchState.damage_by_source.duplicate(true),
		"tavern_hp": MatchState.tavern_hp,
		"completed_waves": MatchState.completed_waves
	}
	print("CombatPreview mode=%d fx=%s duration=%.3f speed=%s damage=%s sources=%s tavern=%s waves=%s peaks=%s" % [mode, enable_fx, elapsed, MatchState.game_speed, result.total_damage, result.damage_by_source, result.tavern_hp, result.completed_waves, peak_fx])
	if not result.damage_by_source.has("Уруз") or not result.damage_by_source.has("Иса") or not result.damage_by_source.has("Мьёльнир"):
		_fail("mode %d: missing source damage" % mode)
	if not enable_fx and _fx_counts().values().any(func(v): return int(v) > 0):
		_fail("mode %d: effects remain disabled run" % mode)
	await get_tree().create_timer(0.5, true, false, true).timeout
	var leftovers := _fx_counts()
	if leftovers.trail > 0 or leftovers.burst > 0 or leftovers.lightning > 0:
		_fail("mode %d: temporary FX remain: %s" % [mode, leftovers])
	battle.queue_free()
	await get_tree().process_frame
	return result

func _fx_counts() -> Dictionary:
	return {
		"trail": get_tree().get_nodes_in_group("combat_fx_trail").size(),
		"burst": get_tree().get_nodes_in_group("combat_fx_burst").size(),
		"frost": get_tree().get_nodes_in_group("combat_fx_frost").size(),
		"lightning": get_tree().get_nodes_in_group("combat_fx_lightning").size()
	}

func _capture_frame(tag: String) -> void:
	await RenderingServer.frame_post_draw
	var image := get_viewport().get_texture().get_image()
	for effect in ["trail", "burst", "frost", "lightning"]:
		image.save_png("res://.godot/combat_preview_%s_%s.png" % [tag, effect])

func _capture_first_frame(tag: String) -> void:
	await RenderingServer.frame_post_draw
	var image := get_viewport().get_texture().get_image()
	image.save_png("res://.godot/combat_preview_%s.png" % tag)

func _pause_probe(battle: Node) -> void:
	var damage_before := MatchState.total_damage
	var fx_before := _fx_counts()
	get_tree().paused = true
	for i in 3:
		await get_tree().process_frame
	if MatchState.total_damage != damage_before or _fx_counts() != fx_before:
		_fail("pause changed damage or FX nodes")
	get_tree().paused = false
	await get_tree().process_frame

func _fail(message: String) -> void:
	_failures.append(message)
	push_error(message)

func _finish() -> void:
	FX.set_enabled(true)
	get_tree().paused = false
	if _failures.is_empty():
		print("CombatPreview: PASS; FINAL_MARKER=COMBAT_PREVIEW_DONE")
		get_tree().quit(0)
	else:
		get_tree().quit(1)
