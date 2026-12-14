extends Node

# Controlled experiment, not a balance acceptance test or an optimal-build solver.
const STEP := 1.0 / 60.0
const RUN_SEED := 42
const CELLS := [Vector2i(9, 5), Vector2i(10, 5), Vector2i(9, 7), Vector2i(10, 7), Vector2i(8, 5), Vector2i(8, 7)]
const MATRIX_SEEDS := [7, 19, 42, 73, 101]
const LAYOUTS := {
	"crossing": CELLS,
	"compact": [Vector2i(9, 5), Vector2i(10, 5), Vector2i(10, 4), Vector2i(11, 5), Vector2i(8, 5), Vector2i(8, 7)],
	"vertical": [Vector2i(8, 4), Vector2i(8, 5), Vector2i(8, 3), Vector2i(8, 9), Vector2i(10, 3), Vector2i(10, 5)],
	"east_turn": [Vector2i(15, 3), Vector2i(15, 5), Vector2i(13, 5), Vector2i(13, 3), Vector2i(11, 5), Vector2i(11, 3)],
}
const EXTRA_START_WALL_CANDIDATES := {
	"crossing": [Vector2i(3, 1), Vector2i(3, 2), Vector2i(4, 1), Vector2i(4, 2)],
	"compact": [Vector2i(3, 1), Vector2i(3, 2), Vector2i(4, 1), Vector2i(4, 2)],
	"vertical": [Vector2i(3, 1), Vector2i(3, 2), Vector2i(4, 1), Vector2i(4, 2)],
	"east_turn": [Vector2i(12, 4), Vector2i(12, 3), Vector2i(13, 4), Vector2i(14, 3)],
}
const ROUTES := {
	"plasma": ["Уруз", "Совело", "Иса"],
	"mjoelnir": ["Совело", "Совело", "Совело"],
	"gridrvel": ["Уруз", "Альгиз", "Альгиз", "Альгиз"],
}
var failures: Array[String] = []
var rows: Array = []
var active_routes: Dictionary = {}
var experiment_bonus: String = ""
var extra_start_wall := false
var first_wave_ease := false
var first_wave_ease_hard := false
var production_balance := false
var all_recipes := false
var stonebreaker_compare := false
var stonebreaker_buff := false
var stonebreaker_speed10 := false
var late_dense := false
var runemark_support := false
var runemark_solo := false
var runemark_late := false
var runemark_no_mark := false
var runemark_raw := false
var runemark_real := false
var runemark_two_wave_ease := false
var runemark_start_uruz := false
var runemark_start_uruz_soft := false
var runemark_start_hp20 := false
var start_uruz_all := false
var mjoelnir_dense := false
var mjoelnir_compare := false
var mjoelnir_ease := false
var mjoelnir_ease_hard := false
var jormungandr_dense := false
var fenrir_dense := false
var squall_dense := false
var core_real := false
var core_start_uruz := false
var core_start_hp20 := false
var core_start_uruz2 := false
var core_addressed_uruz := false
var core_addressed_late_uruz := false
var core_delayed_craft := false
var core_legal_start_uruz := false
var core_ordinary_start := false
var fimbul_damage15 := false
var skadi_damage10 := false
var early_preset := ""

func _ready() -> void:
	if not "--test" in OS.get_cmdline_user_args():
		push_error("BuildComparison requires --test")
		get_tree().quit(2)
		return
	preload("res://scripts/ui/CombatVisuals.gd").set_enabled(false)
	AudioManager.enabled = false
	NetworkManager.is_mp = false
	var matrix := "--matrix" in OS.get_cmdline_user_args()
	var alt_gridrvel := "--gridrvel-alt" in OS.get_cmdline_user_args()
	extra_start_wall = "--extra-start-wall" in OS.get_cmdline_user_args()
	first_wave_ease = "--first-wave-ease" in OS.get_cmdline_user_args()
	first_wave_ease_hard = "--first-wave-ease-hard" in OS.get_cmdline_user_args()
	production_balance = "--production-balance" in OS.get_cmdline_user_args()
	all_recipes = "--all-recipes" in OS.get_cmdline_user_args()
	stonebreaker_compare = "--stonebreaker-compare" in OS.get_cmdline_user_args()
	stonebreaker_buff = "--stonebreaker-buff" in OS.get_cmdline_user_args()
	stonebreaker_speed10 = "--stonebreaker-speed10" in OS.get_cmdline_user_args()
	late_dense = "--stonebreaker-late-dense" in OS.get_cmdline_user_args()
	runemark_support = "--runemark-support" in OS.get_cmdline_user_args()
	runemark_solo = "--runemark-solo" in OS.get_cmdline_user_args()
	runemark_late = "--runemark-late" in OS.get_cmdline_user_args()
	runemark_no_mark = "--runemark-no-mark" in OS.get_cmdline_user_args()
	runemark_raw = "--runemark-raw" in OS.get_cmdline_user_args()
	runemark_real = "--runemark-real" in OS.get_cmdline_user_args()
	runemark_two_wave_ease = "--runemark-two-wave-ease" in OS.get_cmdline_user_args()
	runemark_start_uruz = "--runemark-start-uruz" in OS.get_cmdline_user_args()
	runemark_start_uruz_soft = "--runemark-start-uruz-soft" in OS.get_cmdline_user_args()
	runemark_start_hp20 = "--runemark-start-hp20" in OS.get_cmdline_user_args()
	start_uruz_all = "--start-uruz-all" in OS.get_cmdline_user_args()
	mjoelnir_dense = "--mjoelnir-dense" in OS.get_cmdline_user_args()
	mjoelnir_compare = "--mjoelnir-compare" in OS.get_cmdline_user_args()
	mjoelnir_ease = "--mjoelnir-ease" in OS.get_cmdline_user_args()
	mjoelnir_ease_hard = "--mjoelnir-ease-hard" in OS.get_cmdline_user_args()
	jormungandr_dense = "--jormungandr-dense" in OS.get_cmdline_user_args()
	fenrir_dense = "--fenrir-dense" in OS.get_cmdline_user_args()
	squall_dense = "--squall-dense" in OS.get_cmdline_user_args()
	core_real = "--core-real" in OS.get_cmdline_user_args()
	core_start_uruz = "--core-start-uruz" in OS.get_cmdline_user_args()
	core_start_hp20 = "--core-start-hp20" in OS.get_cmdline_user_args()
	core_start_uruz2 = "--core-start-uruz2" in OS.get_cmdline_user_args()
	core_addressed_uruz = "--core-addressed-uruz" in OS.get_cmdline_user_args()
	core_addressed_late_uruz = "--core-addressed-late-uruz" in OS.get_cmdline_user_args()
	core_delayed_craft = "--core-delayed-craft" in OS.get_cmdline_user_args()
	core_legal_start_uruz = "--core-legal-start-uruz" in OS.get_cmdline_user_args()
	core_ordinary_start = "--core-ordinary-start" in OS.get_cmdline_user_args()
	fimbul_damage15 = "--fimbul-damage15" in OS.get_cmdline_user_args()
	skadi_damage10 = "--skadi-damage10" in OS.get_cmdline_user_args()
	if jormungandr_dense or fenrir_dense or squall_dense:
		all_recipes = true
	if runemark_support:
		all_recipes = true
	if runemark_solo:
		all_recipes = true
	if runemark_late:
		all_recipes = true
	if mjoelnir_dense:
		all_recipes = true
	if late_dense:
		all_recipes = true
	if all_recipes:
		production_balance = true
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--gridrvel-bonus="):
			experiment_bonus = arg.trim_prefix("--gridrvel-bonus=")
			if experiment_bonus not in ["damage15", "hp20", "hp40", "hp20_damage5", "speed10", "speed15", "speed20"]:
				push_error("Unknown Gridrvel bonus " + experiment_bonus)
				get_tree().quit(2)
				return
	active_routes = ROUTES.duplicate(true)
	if start_uruz_all:
		# Проверяем ту же стартовую помощь и для добивающей сборки Фенрира.
		active_routes["fenrir_hunt"] = ["Уруз", "Уруз", "Эйваз"]
	if alt_gridrvel:
		active_routes["gridrvel_alt"] = ["Уруз", "Альгиз", "Альгиз"]
	var layout_names: Array = LAYOUTS.keys() if matrix else ["crossing"]
	var seed_values: Array = MATRIX_SEEDS.duplicate() if matrix else [RUN_SEED]
	var report_name := "build-matrix" if matrix else "build-comparison"
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--seeds="):
			seed_values.clear()
			for raw_seed in arg.trim_prefix("--seeds=").split(","):
				if not raw_seed.is_valid_int():
					push_error("Invalid seed " + raw_seed)
					get_tree().quit(2)
					return
				seed_values.append(int(raw_seed))
			if seed_values.is_empty():
				push_error("--seeds requires at least one seed")
				get_tree().quit(2)
				return
			report_name += "-seeds-" + arg.trim_prefix("--seeds=").replace(",", "-")
		if arg.begins_with("--early-preset="):
			early_preset = arg.trim_prefix("--early-preset=")
			if early_preset not in preload("res://tests/godot/EarlyWaveExperiment.gd").PRESETS:
				push_error("Unknown early preset " + early_preset)
				get_tree().quit(2)
				return
			report_name += "-" + early_preset
	if alt_gridrvel:
		report_name += "-gridrvel-alt"
	if experiment_bonus != "":
		report_name += "-" + experiment_bonus
	if extra_start_wall:
		report_name += "-extra-wall"
	if first_wave_ease:
		report_name += "-first-wave-ease"
	if first_wave_ease_hard:
		report_name += "-first-wave-ease-hard"
	if production_balance:
		report_name += "-production"
	var route_names: Array = ["gridrvel_alt"] if alt_gridrvel else active_routes.keys()
	if all_recipes:
		report_name += "-all-recipes"
		route_names = GameData.RECIPES.keys()
	if stonebreaker_compare:
		report_name += "-stonebreaker-compare"
	if stonebreaker_buff:
		report_name += "-buff"
	if stonebreaker_speed10:
		report_name += "-speed10"
	if late_dense:
		report_name += "-late-dense"
	if runemark_support:
		report_name += "-runemark-support"
	if runemark_solo:
		report_name += "-runemark-solo"
	if runemark_late:
		report_name += "-runemark-late"
	if runemark_no_mark:
		report_name += "-no-mark"
	if runemark_raw:
		report_name += "-raw"
	if runemark_real:
		report_name += "-real"
	if runemark_two_wave_ease:
		report_name += "-two-wave-ease"
	if runemark_start_uruz:
		report_name += "-start-uruz"
	if runemark_start_uruz_soft:
		report_name += "-soft"
	if runemark_start_hp20:
		report_name += "-start-hp20"
	if start_uruz_all:
		report_name += "-start-uruz-all"
	if mjoelnir_dense:
		report_name += "-mjoelnir-dense"
	if mjoelnir_compare:
		report_name += "-mjoelnir-compare"
	if mjoelnir_ease:
		report_name += "-mjoelnir-ease"
	if mjoelnir_ease_hard:
		report_name += "-mjoelnir-ease-hard"
	if jormungandr_dense:
		report_name += "-jormungandr-dense"
	if fenrir_dense:
		report_name += "-fenrir-dense"
	if squall_dense:
		report_name += "-squall-dense"
	if core_real:
		report_name += "-core-real"
	if core_start_uruz:
		report_name += "-core-start-uruz"
	if core_start_hp20:
		report_name += "-core-start-hp20"
	if core_start_uruz2:
		report_name += "-core-start-uruz2"
	if core_addressed_uruz:
		report_name += "-core-addressed-uruz"
	if core_addressed_late_uruz:
		report_name += "-core-addressed-late-uruz"
	if core_delayed_craft:
		report_name += "-core-delayed-craft"
	if core_legal_start_uruz:
		report_name += "-core-legal-start-uruz"
	if core_ordinary_start:
		report_name += "-core-ordinary-start"
	if fimbul_damage15:
		report_name += "-fimbul-damage15"
	if skadi_damage10:
		report_name += "-skadi-damage10"
	if stonebreaker_compare:
		active_routes["stonebreaker_raw"] = ["Уруз", "Уруз", "Уруз"]
		active_routes["stonebreaker"] = ["Уруз", "Уруз", "Уруз"]
		route_names = ["stonebreaker", "stonebreaker_raw"]
	if late_dense:
		route_names = ["stonebreaker"]
	if runemark_support:
		route_names = ["rune_mark"]
	if runemark_solo:
		route_names = ["rune_mark"]
	if runemark_late:
		route_names = ["rune_mark"]
	if runemark_raw:
		route_names = ["rune_mark_raw"]
	if runemark_real:
		active_routes["rune_mark_real"] = ["Иса", "Эйваз", "Альгиз"]
		route_names = ["rune_mark_real"]
	if runemark_start_uruz:
		active_routes["rune_mark_real"] = ["Иса", "Эйваз", "Альгиз"]
		route_names = ["rune_mark_real"]
	if mjoelnir_dense:
		route_names = ["mjoelnir"]
	if mjoelnir_compare:
		active_routes["mjoelnir_raw"] = ["Совело", "Совело", "Совело"]
		route_names = ["mjoelnir", "mjoelnir_raw"]
	if mjoelnir_ease:
		route_names = ["mjoelnir"]
	if mjoelnir_ease_hard:
		route_names = ["mjoelnir"]
	if jormungandr_dense:
		route_names = ["jormungandr"]
	if fenrir_dense:
		route_names = ["fenrir_hunt"]
	if squall_dense:
		route_names = ["squall"]
	if core_real or core_start_uruz or core_start_hp20 or core_start_uruz2 or core_addressed_uruz or core_addressed_late_uruz or core_delayed_craft or core_legal_start_uruz or core_ordinary_start:
		active_routes = {
			"fimbulwinter": ["Иса", "Иса", "Иса"],
			"ice_hammer": ["Уруз", "Уруз", "Иса"],
			"skadi_bow": ["Иса", "Иса", "Альгиз"],
		}
		if core_ordinary_start and stonebreaker_compare:
			active_routes = {
				"stonebreaker": ["Уруз", "Уруз", "Уруз"],
				"stonebreaker_raw": ["Уруз", "Уруз", "Уруз"],
				"ice_hammer": ["Уруз", "Уруз", "Иса"],
			}
		route_names = active_routes.keys()
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--layout="):
			var chosen := arg.trim_prefix("--layout=")
			if not LAYOUTS.has(chosen):
				push_error("Unknown layout " + chosen)
				get_tree().quit(2)
				return
			layout_names = [chosen]
			report_name += "-" + chosen
	for layout: String in layout_names:
		for run_seed: int in seed_values:
			for route: String in route_names:
				var first: Array = await _run_route(route, run_seed, layout)
				# Replay seed 42 for every route/layout, plus the single-run mode.
				if run_seed == RUN_SEED:
					var second: Array = await _run_route(route, run_seed, layout)
					if first != second:
						failures.append("%s/%d/%s replay differs" % [layout, run_seed, route])
				rows.append_array(first)
				print("PROGRESS %s seed=%d %s waves=%d" % [layout, run_seed, route, first.size()])
	for row in rows:
		print("BUILD ", JSON.stringify(row))
	var report := {"seeds": seed_values, "layouts": layout_names, "step": STEP, "rows": rows, "failures": failures}
	if core_ordinary_start:
		report["wave10"] = _summarize_wave10(rows)
		print("Wave 10 ", JSON.stringify(report["wave10"]))
	var file := FileAccess.open("res://.godot/%s.json" % report_name, FileAccess.WRITE)
	file.store_string(JSON.stringify(report, "\t"))
	for message in failures:
		push_error(message)
	print("BuildComparison: %d rows, %d failures" % [rows.size(), failures.size()])
	get_tree().quit(0 if failures.is_empty() else 1)

static func _summarize_wave10(records: Array) -> Dictionary:
	var summary := {}
	for row: Dictionary in records:
		if not summary.has(row.route):
			summary[row.route] = {"starts": 0, "reached": 0, "cleared": 0, "survivor_hp": 0}
		var stats: Dictionary = summary[row.route]
		if row.wave == 1:
			stats.starts += 1
		if row.wave == 10:
			stats.reached += 1
			if not row.lost and row.hp > 0:
				stats.cleared += 1
				stats.survivor_hp += row.hp
	for stats: Dictionary in summary.values():
		stats.mean_hp = float(stats.survivor_hp) / stats.cleared if stats.cleared > 0 else null
	return summary

func _run_route(route: String, run_seed: int, layout: String) -> Array:
	var cells: Array = LAYOUTS[layout]
	seed(run_seed)
	SaveManager.data = SaveManager.make_empty_save()
	if core_delayed_craft or core_legal_start_uruz or core_ordinary_start:
		SaveManager.data["unlocked_recipes"] = ["skadi_bow"]
	MatchState.patron_god = "none"
	MatchState.difficulty = "normal"
	MatchState.reset_for_new_run()
	if runemark_start_hp20:
		MatchState.max_tavern_hp += 20
		MatchState.tavern_hp += 20
	var saved_uruz_damage := 0.0
	if runemark_start_uruz_soft:
		saved_uruz_damage = float(MatchState.rune_stats["Уруз"]["levels"][1].get("damage", 0.0))
		MatchState.rune_stats["Уруз"]["levels"][1]["damage"] = saved_uruz_damage * 0.75
	# Preserve historical experiment baselines after production tuning.
	if not production_balance:
		MatchState.recipe_stats["gridrvel"]["attack_speed"] = 1.2
	var battle = preload("res://scenes/battle/Battle.tscn").instantiate()
	battle.process_mode = Node.PROCESS_MODE_DISABLED
	add_child(battle)
	await get_tree().process_frame
	battle.process_mode = Node.PROCESS_MODE_INHERIT
	# Battle._ready() may reset MatchState; apply the experiment bonus after scene setup.
	if core_start_hp20:
		MatchState.max_tavern_hp += 20
		MatchState.tavern_hp += 20
	if extra_start_wall:
		MatchState.max_walls = 5
		for candidate: Vector2i in EXTRA_START_WALL_CANDIDATES[layout]:
			if Pathfinder.is_path_valid(MatchState.placed_runes, candidate):
				battle._try_place_wall(candidate)
				if MatchState.placed_runes.has(candidate):
					break
	for cell: Vector2i in cells.slice(0, 4):
		battle._try_place_wall(cell)
	if runemark_start_uruz:
		MatchState.placed_runes[cells[3]] = {"type": "tower", "rune": "Уруз", "level": 1}
		battle._spawn_tower_node(cells[3], "tower", "Уруз", 1)
	if start_uruz_all:
		MatchState.max_walls = 5
		for starter_cell: Vector2i in EXTRA_START_WALL_CANDIDATES[layout]:
			if Pathfinder.is_path_valid(MatchState.placed_runes, starter_cell):
				battle._try_place_wall(starter_cell)
				if MatchState.placed_runes.has(starter_cell):
					MatchState.placed_runes[starter_cell] = {"type": "tower", "rune": "Уруз", "level": 1}
					battle._spawn_tower_node(starter_cell, "tower", "Уруз", 1)
					break
	if core_start_uruz or core_start_uruz2 or core_addressed_uruz or core_addressed_late_uruz or core_delayed_craft or core_legal_start_uruz:
		MatchState.max_walls = 6 if (core_start_uruz2 or core_addressed_late_uruz) else 5
		var starter_count := 2 if core_start_uruz2 else (1 if core_start_uruz or core_delayed_craft or (core_legal_start_uruz and route in ["fimbulwinter", "skadi_bow"]) or ((core_addressed_uruz or core_addressed_late_uruz) and route in ["fimbulwinter", "skadi_bow"]) else 0)
		for starter_cell: Vector2i in EXTRA_START_WALL_CANDIDATES[layout]:
			if starter_count <= 0:
				break
			if Pathfinder.is_path_valid(MatchState.placed_runes, starter_cell):
				battle._try_place_wall(starter_cell)
				if MatchState.placed_runes.has(starter_cell):
					MatchState.placed_runes[starter_cell] = {"type": "tower", "rune": "Уруз", "level": 1}
					battle._spawn_tower_node(starter_cell, "tower", "Уруз", 1)
					starter_count -= 1
	var expected_start_walls := 6 if core_start_uruz2 else (5 if extra_start_wall or start_uruz_all or core_start_uruz or core_delayed_craft or (core_legal_start_uruz and route in ["fimbulwinter", "skadi_bow"]) or ((core_addressed_uruz or core_addressed_late_uruz) and route in ["fimbulwinter", "skadi_bow"]) else 4)
	if MatchState.placed_runes.size() != expected_start_walls or not Pathfinder.is_path_valid(MatchState.placed_runes):
		failures.append(layout + " invalid initial geometry")
	var leaks_by_type: Dictionary = {}
	var shots_by_target: Dictionary = {}
	var blocked_shots_by_source: Dictionary = {}
	battle.towers_layer.child_entered_tree.connect(func(node: Node):
		if node is Tower:
			node.shoot_requested.connect(func(_pos, enemy: Enemy, _damage, _kind, source_key, _school, _stats):
				var key := str(source_key) + "/" + enemy.type_key
				shots_by_target[key] = int(shots_by_target.get(key, 0)) + 1
				if enemy.nix_invulnerable or enemy.shield_active > 0.0:
					blocked_shots_by_source[source_key] = int(blocked_shots_by_source.get(source_key, 0)) + 1
			)
	)
	battle.enemies_layer.child_entered_tree.connect(func(node: Node):
		if node is Enemy:
			node.reached_tavern.connect(func(enemy: Enemy):
				leaks_by_type[enemy.type_key] = int(leaks_by_type.get(enemy.type_key, 0)) + 1
			)
	)
	var result: Array = []
	if all_recipes:
		battle._selected_cell = cells[1]
		var arena_cells: Array[Vector2i] = [Vector2i(cells[0]), Vector2i(cells[1]), Vector2i(cells[2])]
		if runemark_raw:
			for raw_cell in arena_cells:
				MatchState.placed_runes[raw_cell] = {"type": "tower", "rune": "Уруз", "level": 1}
				battle._spawn_tower_node(raw_cell, "tower", "Уруз", 1)
		else:
			battle._apply_recipe_craft(route, arena_cells, Vector2i(cells[1]))
		if runemark_no_mark:
			MatchState.recipe_stats["rune_mark"]["mark_damage_factor"] = 1.0
		if runemark_support:
			# Consumed ingredient cells stay available; later placements use 3/4/5.
			for support_cell in [cells[0], cells[2]]:
				MatchState.placed_runes[support_cell] = {"type": "tower", "rune": "Уруз", "level": 1}
				battle._spawn_tower_node(support_cell, "tower", "Уруз", 1)
		if late_dense and route == "stonebreaker":
			if stonebreaker_buff:
				MatchState.recipe_stats["stonebreaker"]["range"] = 2.3
				MatchState.recipe_stats["stonebreaker"]["splash_radius"] = 1.3
			if stonebreaker_speed10:
				MatchState.recipe_stats["stonebreaker"]["attack_speed"] = float(MatchState.recipe_stats["stonebreaker"].get("attack_speed", 0.0)) * 1.10
		MatchState.wave_number = 2
		MatchState.completed_waves = 2
		MatchState.tower_placed = true
	var final_wave := 16 if core_start_uruz or core_start_uruz2 or core_addressed_uruz or core_addressed_late_uruz else (11 if core_real or core_start_hp20 or core_delayed_craft or core_ordinary_start else (7 if core_legal_start_uruz else 7))
	for wave in range(3 if all_recipes else 1, final_wave):
		# Independent seed for hands, with the normal completed-wave level weights.
		leaks_by_type.clear()
		shots_by_target.clear()
		blocked_shots_by_source.clear()
		seed(run_seed + 100 + wave)
		MatchState.hand_runes = RuneManager.generate_hand(maxi(1, wave - 1), 0, 0, SaveManager.get_unlocked_runes_list())
		var rune: String = "Уруз" if all_recipes else (active_routes[route][wave - 1] if wave <= active_routes[route].size() else "Уруз")
		var late_core := (core_real or core_start_uruz or core_start_hp20 or core_start_uruz2 or core_addressed_uruz or core_addressed_late_uruz) and wave > 3
		if core_delayed_craft and wave == 4 and route in ["fimbulwinter", "skadi_bow"]:
			if not SaveManager.is_recipe_unlocked(route):
				failures.append(route + " recipe is locked in delayed-craft profile")
				break
			var delayed_cells: Array[Vector2i] = [Vector2i(cells[0]), Vector2i(cells[1]), Vector2i(cells[2])]
			battle._selected_cell = cells[1]
			battle._apply_recipe_craft(route, delayed_cells, Vector2i(cells[1]))
			if MatchState.placed_runes[cells[1]].get("recipe", "") != route:
				failures.append(route + " delayed craft rejected")
				break
		if core_addressed_late_uruz and wave == 4 and route in ["fimbulwinter", "skadi_bow"] and not MatchState.placed_runes.has(cells[4]):
			battle._try_place_wall(cells[4])
			if MatchState.placed_runes.has(cells[4]):
				MatchState.placed_runes[cells[4]] = {"type": "tower", "rune": "Уруз", "level": 1}
				battle._spawn_tower_node(cells[4], "tower", "Уруз", 1)
		var index := -1
		for i in range(MatchState.hand_runes.size()):
			if MatchState.hand_runes[i]["type"] == rune:
				index = i
				break
		if index < 0 and not late_core:
			failures.append("%s wave %d missing rune %s" % [route, wave, rune])
			break
		var cell: Vector2i = cells[min(wave - 1, cells.size() - 1)]
		if core_ordinary_start and wave > cells.size():
			for candidate: Vector2i in EXTRA_START_WALL_CANDIDATES[layout]:
				if not MatchState.placed_runes.has(candidate) and Pathfinder.is_path_valid(MatchState.placed_runes, candidate):
					cell = candidate
					break
		var placed_level: int = MatchState.hand_runes[index]["level"]
		if late_core:
			index = 0
			placed_level = 1
		if not late_core and not MatchState.placed_runes.has(cell):
			battle._try_place_wall(cell)
		MatchState.selected_rune_index = index
		var skip_start_uruz := runemark_start_uruz and route == "rune_mark_real" and wave >= 4
		if not late_core and (not all_recipes or wave > 3) and not skip_start_uruz:
			battle._on_field_left_click(cell)
		if not late_core and (not all_recipes or wave > 3) and not skip_start_uruz and (not MatchState.placed_runes.has(cell) or MatchState.placed_runes[cell].get("type") != "tower"):
			failures.append("%s wave %d placement rejected" % [route, wave])
			break
		if not all_recipes and not core_delayed_craft and route not in ["stonebreaker_raw", "mjoelnir_raw"] and wave == active_routes[route].size():
			battle._selected_cell = cells[1]
			var recipe_key := "gridrvel" if route == "gridrvel_alt" else ("rune_mark" if route == "rune_mark_real" else route)
			var craft_cells: Array[Vector2i] = [Vector2i(cells[0]), Vector2i(cells[1]), Vector2i(cells[2])]
			battle._apply_recipe_craft(recipe_key, craft_cells, Vector2i(cells[1]))
			if route == "rune_mark_real":
				for support_cell in [cells[0], cells[2]]:
					MatchState.placed_runes[support_cell] = {"type": "tower", "rune": "Уруз", "level": 1}
					battle._spawn_tower_node(support_cell, "tower", "Уруз", 1)
			if route == "stonebreaker" and stonebreaker_buff:
				MatchState.recipe_stats["stonebreaker"]["range"] = 2.3
				MatchState.recipe_stats["stonebreaker"]["splash_radius"] = 1.3
			if route == "stonebreaker" and stonebreaker_speed10:
				MatchState.recipe_stats["stonebreaker"]["attack_speed"] = float(MatchState.recipe_stats["stonebreaker"].get("attack_speed", 0.0)) * 1.10
			if route == "gridrvel_alt" and experiment_bonus == "damage15":
				MatchState.recipe_stats["gridrvel"]["damage"] = float(MatchState.recipe_stats["gridrvel"]["damage"]) * 1.15
			elif route in ["gridrvel", "gridrvel_alt"] and experiment_bonus in ["speed10", "speed15", "speed20"]:
				var speed_bonus: float = float({"speed10": 1.10, "speed15": 1.15, "speed20": 1.20}[experiment_bonus])
				MatchState.recipe_stats["gridrvel"]["attack_speed"] = float(MatchState.recipe_stats["gridrvel"].get("attack_speed", 0.0)) * speed_bonus
			elif route == "gridrvel_alt" and experiment_bonus in ["hp20", "hp20_damage5", "hp40"]:
				var hp_bonus := 40 if experiment_bonus == "hp40" else 20
				MatchState.max_tavern_hp += hp_bonus
				MatchState.tavern_hp += hp_bonus
				if experiment_bonus == "hp20_damage5":
					MatchState.recipe_stats["gridrvel"]["damage"] = float(MatchState.recipe_stats["gridrvel"]["damage"]) * 1.05
			if MatchState.placed_runes[cells[1]].get("recipe", "") != recipe_key:
				failures.append(route + " craft rejected")
				break
		# Precompute the queue separately so combat RNG cannot change future waves.
		seed(run_seed + wave)
		var queue := WaveBuilder.build_wave_queue(wave, [], SaveManager.get_unlocked_monsters_list())
		if not early_preset.is_empty() and GameData.EARLY_WAVE_WEIGHT_BUDGETS.has(wave):
			seed(run_seed + wave)
			queue = preload("res://tests/godot/EarlyWaveExperiment.gd").build(wave, SaveManager.get_unlocked_monsters_list(), early_preset)
		if late_dense and wave == 6:
			queue = ["skeleton", "skeleton", "skeleton", "troll", "troll", "big_rat", "big_rat", "skeleton", "troll", "skeleton", "big_rat", "skeleton"]
		elif late_dense and wave < 6:
			queue = ["small_rat", "small_rat"]
		if runemark_late and wave < 6:
			queue = ["small_rat", "small_rat"]
		if mjoelnir_dense and wave == 6:
			queue = ["skeleton", "skeleton", "skeleton", "troll", "troll", "big_rat", "big_rat", "skeleton", "troll", "skeleton", "big_rat", "skeleton"]
		elif mjoelnir_dense and wave < 6:
			queue = ["small_rat", "small_rat"]
		if (jormungandr_dense or fenrir_dense or squall_dense) and wave == 6:
			queue = ["skeleton", "skeleton", "skeleton", "troll", "troll", "big_rat", "big_rat", "skeleton", "troll", "skeleton", "big_rat", "skeleton"]
		elif (jormungandr_dense or fenrir_dense or squall_dense) and wave < 6:
			queue = ["small_rat", "small_rat"]
		if mjoelnir_ease and wave == 1 and queue.size() > 1:
			queue.pop_back()
		if mjoelnir_ease_hard and layout in ["vertical", "east_turn"] and wave == 1 and queue.size() > 1:
			queue.pop_back()
		if runemark_two_wave_ease and wave <= 2 and queue.size() > 1:
			queue.pop_back()
		if production_balance:
			queue = preload("res://scripts/battle/OpeningBalance.gd").adjust(queue, wave, MatchState.placed_runes)
		var ease_wave := first_wave_ease or (first_wave_ease_hard and layout in ["vertical", "east_turn"])
		if ease_wave and wave == 1 and queue.size() > 1:
			queue.pop_back()
		battle._debug_override_wave = queue.duplicate()
		if all_recipes:
			MatchState.tower_placed = true
		if late_core:
			MatchState.tower_placed = true
		if skip_start_uruz:
			MatchState.tower_placed = true
		battle._on_start_wave_pressed()
		MatchState.active_weather = null
		battle._recalculate_all_auras()
		if not MatchState.wave_in_progress:
			failures.append("%s wave %d start rejected" % [route, wave])
			break
		seed(run_seed + wave)
		var before_hp: int = MatchState.tavern_hp
		var frames := 0
		while MatchState.wave_in_progress and frames < 18000:
			await get_tree().process_frame
			if not is_equal_approx(get_process_delta_time(), STEP):
				failures.append("Simulation requires a 1/60 second frame")
				get_tree().quit(2)
				return result
			frames += 1
		if frames >= 18000:
			failures.append("%s wave %d timeout" % [route, wave])
		var result_recipe_key := "rune_mark" if route == "rune_mark_real" else route
		result.append({"route": route, "seed": run_seed, "layout": layout, "wave": wave, "hp": MatchState.tavern_hp,
			"leaks": (before_hp - MatchState.tavern_hp) / 10,
			"seconds": snappedf(frames * STEP, 0.001), "queue": queue, "damage": snappedf(MatchState.total_damage, 0.001),
			"placed_rune": rune, "placed_level": placed_level,
			"leaks_by_type": leaks_by_type.duplicate(),
			"shots_by_target": shots_by_target.duplicate(), "blocked_at_launch": blocked_shots_by_source.duplicate(),
			"damage_by_source": MatchState.damage_by_source.duplicate(true),
			"recipe_unlocked": SaveManager.is_recipe_unlocked(result_recipe_key),
			"recipe_built": false if route in ["stonebreaker_raw", "mjoelnir_raw", "rune_mark_raw"] else (true if all_recipes else (wave >= 4 if core_delayed_craft else wave >= active_routes[route].size())), "lost": battle._is_game_over})
		if battle._is_game_over:
			break
		if runemark_start_uruz_soft and wave == 1:
			MatchState.rune_stats["Уруз"]["levels"][1]["damage"] = saved_uruz_damage
		if wave == 5:
			# Equal, fixed gift for comparison. This bypasses random card availability.
			battle._pending_cards.clear()
			var overlay = battle.get_node_or_null("GodCardsOverlay")
			if overlay != null:
				overlay.queue_free()
			MatchState.apply_card_bonus("damage_boost")
	battle.free()
	await get_tree().process_frame
	return result
