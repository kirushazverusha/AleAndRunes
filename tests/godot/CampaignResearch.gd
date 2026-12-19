extends Node

# Каждый CAMPAIGN содержит [стратегия, seed, волны]. Формат строки волны:
# [номер, HP после регена, прорывы, из них боссы, длина очереди, башни, погода, бюджет].
# --feedback-report добавляет коэффициент до боя, прогноз, секунды зачистки,
# среднюю глубину (-1 без результата), серию и интервал выхода в секундах.
# Для исключённых волн прогноз и время равны -1, при поражении время равно -1.

const CELLS := preload("res://tests/godot/BudgetResearch.gd").CELLS
const ROUTES := {
	"single": ["Уруз","Уруз","Эйваз"],
	"crowd": ["Совело","Совело","Совело"],
	"control": ["Уруз","Уруз","Иса","Иса","Иса","Иса"],
	"poison": ["Эйваз","Эйваз","Эйваз","Уруз","Уруз","Эйваз"],
	"recipes": ["Уруз","Совело","Иса","Уруз","Уруз","Иса"],
	"mixed": ["Уруз","Уруз","Иса","Совело","Совело","Совело","Уруз","Уруз","Эйваз"],
	"casual": ["Уруз","Совело","Иса","Эйваз"]
}
var leaks := 0
var bosses := 0
var speed := 5.0
var swap_layout := false
var feedback_report := false
var legacy := false
var wave_limit := 30
var trial_rhythm := 0.0
var mechanics := "control"
var difficulty := "normal"
var checkpoint_wave := 0
var checkpoint_assist := false

class TrialBalance extends "res://scripts/battle/AdaptiveBalanceController.gd":
	var boss_rhythm := 1.0

	func rhythm_factor(wave: int) -> float:
		return boss_rhythm if wave == 30 else super(wave)
var replay: Array[Dictionary] = []

# До введения уровней доминирования. Штраф за потери и плотность не менялись.
class LegacyBalance extends "res://scripts/battle/AdaptiveBalanceController.gd":
	func rhythm_factor(wave: int) -> float:
		return float(CFG.rhythm[wave % 10]) if wave > 10 else 1.0

	func record_wave(result: Dictionary) -> void:
		var before := feedback_factor
		super(result)
		dominance = 0.0
		_ceiling = minf(_ceiling, 1.8)
		if result.wave < 11:
			perfect_wins = 0
			streak = 0
		if result.leaked_enemies == 0 and result.tavern_damage == 0:
			var fill := clampf(float(result.actual_wave_cost) / result.target_budget, 0.0, 1.0)
			var speed_factor := 1.0 - clampf(result.clear_time / 40.0, 0.0, 1.0)
			var shallow := clampf((0.70 - result.mean_depth) / 0.45, 0.0, 1.0)
			var step := streak * 0.012 * shallow * fill * (0.75 + 0.25 * speed_factor)
			feedback_factor = minf(1.80, before * (1.0 + step))
		history.back().feedback_factor = feedback_factor
		history.back().step = feedback_factor / before - 1.0
		history.back().streak = streak

class TrialBattle extends "res://scripts/battle/Battle.gd":
	var hand_seed := 0

	func _on_wave_finished() -> void:
		seed(hand_seed + MatchState.wave_number)
		super()

	func _refresh_ui() -> void:
		pass

	func _on_game_over(_won: bool) -> void:
		_is_game_over = true
		MatchState.wave_in_progress = false

	func _on_enemy_reached_tavern(enemy: Enemy) -> void:
		get_parent().leaks += 1
		if enemy.type_key in GameData.boss_types:
			get_parent().bosses += 1
		super(enemy)

func _ready() -> void:
	var args := OS.get_cmdline_user_args()
	if "--test" not in args:
		get_tree().quit(2)
		return
	var count := 1
	swap_layout = "--swap-layout" in args
	var start := 0
	var routes := ROUTES.keys()
	feedback_report = "--feedback-report" in args
	legacy = "--legacy" in args
	for arg in args:
		if arg.begins_with("--waves="): wave_limit = int(arg.trim_prefix("--waves="))
		if arg.begins_with("--count="): count = int(arg.trim_prefix("--count="))
		if arg.begins_with("--start="): start = int(arg.trim_prefix("--start="))
		if arg.begins_with("--route="): routes = [arg.trim_prefix("--route=")]
		if arg.begins_with("--speed="): speed = float(arg.trim_prefix("--speed="))
		if arg.begins_with("--mechanics="): mechanics = arg.trim_prefix("--mechanics=")
		if arg.begins_with("--difficulty="): difficulty = arg.trim_prefix("--difficulty=")
		if arg.begins_with("--checkpoint="): checkpoint_wave = int(arg.trim_prefix("--checkpoint="))
		if arg == "--checkpoint-assist": checkpoint_assist = true
		if arg.begins_with("--boss-rhythm="): trial_rhythm = float(arg.trim_prefix("--boss-rhythm="))
		if arg.begins_with("--journal="):
			var path := arg.trim_prefix("--journal=")
			for line in FileAccess.get_file_as_string(path).split("\n", false):
				var row: Dictionary = JSON.parse_string(line)
				if row.event == "start" and row.wave == replay.size() + 1 and not row.custom:
					replay.append(row)
			if replay.size() < 30 or replay.size() > GameData.MAX_WAVES:
				push_error("Expected at least 30 campaign wave starts")
				get_tree().quit(2)
				return
	if not replay.is_empty():
		routes = ["player"]
	if wave_limit < 1 or wave_limit > GameData.MAX_WAVES or count < 1 or start < 0 or speed not in GameData.SPEED_LEVELS or (replay.is_empty() and routes[0] not in ROUTES):
		push_error("Invalid campaign research arguments")
		get_tree().quit(2)
		return
	AudioManager.enabled = false
	preload("res://scripts/ui/CombatVisuals.gd").set_enabled(false)
	NetworkManager.is_mp = false
	for route: String in routes:
		for id in range(start,start+count):
			await _run(route,id)
	get_tree().quit()

func _place(battle: Node, route: String, wave: int) -> void:
	var order: Array = ROUTES[route]
	var wanted: String = order[(wave-1)%order.size()]
	var best := -1.0
	for i in MatchState.hand_runes.size():
		var item := MatchState.hand_runes[i]
		var score := float(item.level) + (1.5 if item.type == wanted else 0.0)
		if item.type == "Альгиз": score -= 1.0
		if wave <= 3 and item.type == "Уруз" and (wave < 3 or route != "control"): score += 3.0
		if route == "casual" and wave > 3: score = randf() + (0.5 if item.type == wanted else 0.0)
		if score > best:
			best = score
			MatchState.selected_rune_index = i
	if battle._tower_nodes.size() >= MatchState.max_towers:
		for cell: Vector2i in CELLS:
			var pair := RuneManager.get_merge_cells(MatchState.placed_runes,cell)
			if not pair.is_empty():
				battle._apply_rune_merge(pair[0],pair[1])
				break
	if battle._tower_nodes.size() >= MatchState.max_towers:
		battle._selected_cell = CELLS[-1]
		battle._on_delete_obj_pressed()
	for cell: Vector2i in CELLS:
		if not MatchState.placed_runes.has(cell): battle._try_place_wall(cell)
		if MatchState.placed_runes.get(cell,{}).get("type") == "wall":
			battle._on_field_left_click(cell)
			break
	for key: String in GameData.RECIPES:
		if not SaveManager.is_recipe_unlocked(key): continue
		var cells := RuneManager.get_recipe_cells(key,MatchState.placed_runes)
		if not cells.is_empty():
			battle._apply_recipe_craft(key,cells,cells[0])
			break

func _restore(battle: Node, row: Dictionary) -> void:
	battle._pending_cards.clear()
	for key in row.cards:
		var card: String = {"speed_percent":"speed_boost", "tavern_regen":"tavern_regen",
			"range":"range_boost", "damage_percent":"damage_boost", "max_hp":"max_hp"}.get(key, "")
		while MatchState.card_bonuses.get(key, 0) < row.cards[key]:
			var previous := float(MatchState.card_bonuses.get(key, 0))
			MatchState.apply_card_bonus(card)
			if previous == MatchState.card_bonuses.get(key, 0):
				push_error("Unsupported card bonus " + key)
				get_tree().quit(2)
				return
	var board := {}
	for key: String in row.board:
		var coords := key.trim_prefix("(").trim_suffix(")").split(",")
		var cell := Vector2i(int(coords[0]), int(coords[1]))
		board[cell] = row.board[key]
	for cell: Vector2i in battle._tower_nodes.keys():
		if board.get(cell) != MatchState.placed_runes.get(cell):
			battle._tower_nodes[cell].free()
			battle._tower_nodes.erase(cell)
	MatchState.placed_runes.clear()
	MatchState.placed_runes.merge(board)
	for cell: Vector2i in board:
		var item: Dictionary = board[cell]
		if item.type != "wall" and not battle._tower_nodes.has(cell):
			battle._spawn_tower_node(cell, item.type, item.get("recipe", item.rune), int(item.level))
	battle._update_path_preview()
	battle._recalculate_all_auras()
	MatchState.tower_placed = true

func _run(route: String,id: int) -> void:
	seed(100000 + id)
	SaveManager.data = SaveManager.make_empty_save()
	MatchState.difficulty = difficulty if difficulty in GameData.DIFFICULTY_MODES else "normal"
	MatchState.patron_god = "none" if replay.is_empty() else replay[0].patron
	if not replay.is_empty():
		MatchState.difficulty = replay[0].difficulty
		for row in replay:
			for key in row.queue:
				if key not in SaveManager.data.unlocked_monsters:
					SaveManager.data.unlocked_monsters.append(key)
	MatchState.reset_for_new_run()
	var battle := preload("res://scenes/battle/Battle.tscn").instantiate()
	battle.set_script(TrialBattle)
	if legacy:
		battle._adaptive_balance = LegacyBalance.new()
	elif trial_rhythm > 0.0:
		var trial := TrialBalance.new()
		trial.boss_rhythm = trial_rhythm
		battle._adaptive_balance = trial
	battle.hand_seed = 400000 + id*100
	battle.configure_mechanics("control" if checkpoint_wave > 0 else mechanics)
	battle.hide()
	add_child(battle)
	MatchState.game_speed = speed
	var rows := []
	for wave in range(1, wave_limit + 1):
		if checkpoint_wave > 0 and wave == checkpoint_wave + 1:
			battle.configure_mechanics(mechanics)
		if replay.is_empty() and not battle._pending_cards.is_empty():
			var pick: String = battle._pending_cards[0][0]
			for card in battle._pending_cards:
				if card[0] in ["tavern_regen","damage_boost","range_boost","thor_wrath","odin_eye"]:
					pick = card[0]
					break
			battle._apply_selected_card(pick)
		seed(200000 + id*100 + wave)
		if replay.is_empty():
			_place(battle,route,wave)
		else:
			# Beyond the journal keep the last board and bonuses, roll new weather.
			_restore(battle, replay[mini(wave, replay.size())-1])
		await get_tree().process_frame
		if not MatchState.tower_placed or not is_equal_approx(get_process_delta_time(),1.0/60.0):
			push_error("Invalid placement or missing --fixed-fps 60 at wave %d" % wave)
			get_tree().quit(2)
			return
		if replay.is_empty() and (id % 2 == 0) != swap_layout and wave <= 5:
			for y in range(4,-1,-1):
				if MatchState.walls_placed >= MatchState.max_walls: break
				if not MatchState.placed_runes.has(Vector2i(10,y)):
					battle._try_place_wall(Vector2i(10,y))
		leaks = 0
		bosses = 0
		seed(300000 + id*100 + wave)
		if wave <= replay.size():
			battle._prepared_wave = wave
			battle._prepared_seed = randi()
			battle._prepared_weather = replay[wave-1].weather
			battle._prepared_queue.clear()
		battle._launch_wave_now()
		var factor: float = battle._adaptive_balance.feedback_factor
		var predicted: int = battle._wave_stats.get("predicted_budget", -1)
		var count: int = battle._spawn_queue.size()
		if count == 0:
			push_error("Empty campaign queue at wave %d" % wave)
			get_tree().quit(2)
			return
		var weather := str(MatchState.active_weather)
		var frames := 0
		while MatchState.wave_in_progress and frames*speed < 18000:
			await get_tree().process_frame
			frames += 1
		if MatchState.wave_in_progress or MatchState.wave_number != wave:
			push_error("Timeout or invalid launch")
			get_tree().quit(2)
			return
		rows.append([wave,MatchState.tavern_hp,leaks,bosses,count,battle._tower_nodes.size(),weather,battle._prepared_budget])
		if feedback_report:
			var tail := -1.0
			if predicted > 0 and MatchState.tavern_hp > 0:
				tail = battle._adaptive_balance.history.back().clear_time
			var depth := -1.0
			if tail >= 0.0:
				depth = battle._adaptive_balance.history.back().mean_depth
			rows.back().append_array([factor, predicted, tail, depth, battle._adaptive_balance.streak, battle._spawn_interval])
		if MatchState.tavern_hp <= 0:
			if checkpoint_assist and checkpoint_wave > 0 and wave <= checkpoint_wave:
				MatchState.tavern_hp = MatchState.max_tavern_hp
				MatchState.total_damage = 0.0
				battle._is_game_over = false
			else:
				break
	print("CAMPAIGN ",JSON.stringify([route,id,rows]))
	battle.free()
	await get_tree().process_frame
