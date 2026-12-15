extends Node

const STEP := 1.0 / 60.0
const MULTIPLIERS := [0.5, 0.75, 1.0, 1.25, 1.5]
const STRATEGIES := ["uruz", "mjoelnir", "stonebreaker"]
const CELLS := [Vector2i(9,5), Vector2i(10,5), Vector2i(9,7), Vector2i(10,7), Vector2i(8,5), Vector2i(8,7), Vector2i(11,5), Vector2i(11,7), Vector2i(12,5), Vector2i(12,7), Vector2i(13,5), Vector2i(13,7), Vector2i(14,5), Vector2i(14,7), Vector2i(15,5), Vector2i(15,7)]
var rows: Array = []
var failures: Array = []
var seed_count := 5
var seed_start := 0
var first_wave := 1
var last_wave := 40
var output := "res://docs/research/budget-results.json"
var optimized := false
var budget_profile := ""
var plans: Dictionary = {}
var plan_sha256 := ""

func _ready() -> void:
	if not "--test" in OS.get_cmdline_user_args():
		get_tree().quit(2)
		return
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--seeds="): seed_count = int(arg.trim_prefix("--seeds="))
		if arg.begins_with("--seed-start="): seed_start = int(arg.trim_prefix("--seed-start="))
		if arg.begins_with("--first="): first_wave = int(arg.trim_prefix("--first="))
		if arg.begins_with("--last="): last_wave = int(arg.trim_prefix("--last="))
		if arg.begins_with("--output="): output = arg.trim_prefix("--output=")
		if arg == "--optimized": optimized = true
		if arg.begins_with("--profile="): budget_profile = arg.trim_prefix("--profile=")
	AudioManager.enabled = false
	preload("res://scripts/ui/CombatVisuals.gd").set_enabled(false)
	NetworkManager.is_mp = false
	SaveManager.data = SaveManager.make_empty_save()
	if optimized:
		var plan_text := FileAccess.get_file_as_string("res://docs/research/available-towers.json")
		plan_sha256 = plan_text.sha256_text()
		var data = JSON.parse_string(plan_text)
		if int(data.get("ragnarok_design_min_wave",0)) != 24:
			push_error("Research plans require Ragnarok design minimum wave 24")
			get_tree().quit(2)
			return
		for row: Dictionary in data.rows:
			if int(row.wave) < 24:
				for item: Dictionary in row.inventory + row.primary_inventory:
					if item.get("recipe","") == "ragnarok":
						push_error("Early Ragnarok violates research scenario")
						get_tree().quit(2)
						return
			plans["%d/%d" % [int(row.seed),int(row.wave)]] = row
	for run_seed in range(seed_start,seed_start+seed_count):
		for strategy: String in (["optimized_primary","optimized_crowd3"] if optimized else STRATEGIES):
			var inventory: Array = []
			for wave in range(1, last_wave + 1):
				seed(100000 + run_seed * 100 + wave)
				var hand := RuneManager.generate_hand(maxi(1,wave-1),0,0,SaveManager.get_unlocked_runes_list())
				if optimized:
					var plan: Dictionary = plans["%d/%d" % [run_seed,wave]]
					inventory = plan.primary_inventory.duplicate(true) if strategy == "optimized_primary" else plan.inventory.duplicate(true)
				else: _build(inventory,hand,strategy)
				if wave < first_wave: continue
				seed(200000 + run_seed * 100 + wave)
				var base := WaveBuilder.build_wave_queue(wave,[],SaveManager.get_unlocked_monsters_list())
				var multipliers := [1.0] if budget_profile in ["proposal", "proposal2"] else MULTIPLIERS
				for multiplier: float in multipliers:
					seed(200000 + run_seed * 100 + wave)
					var queue := _queue(wave,base,multiplier)
					rows.append(await _trial(wave,run_seed,strategy,multiplier,inventory,queue))
			print("BUDGET_PROGRESS seed=%d strategy=%s rows=%d" % [run_seed,strategy,rows.size()])
			_save()
	_save()
	print("BudgetResearch rows=%d failures=%d" % [rows.size(),failures.size()])
	get_tree().quit(0 if failures.is_empty() else 1)

func _build(inventory: Array, hand: Array, strategy: String) -> void:
	var desired := "Совело" if strategy == "mjoelnir" else "Уруз"
	var chosen: Dictionary = {}
	for rune: Dictionary in hand:
		if rune.type == desired: chosen = rune.duplicate()
	if chosen.is_empty(): chosen = hand[0].duplicate()
	# Deleting one weakest rune at the tower cap is a legal preparation action.
	if inventory.size() >= 16:
		var weakest := -1
		for i in range(inventory.size()):
			if inventory[i].has("level") and (weakest < 0 or int(inventory[i].level) < int(inventory[weakest].level)): weakest = i
		if weakest >= 0: inventory.remove_at(weakest)
	if inventory.size() < 16: inventory.append(chosen)
	if strategy != "uruz":
		var indices: Array[int] = []
		for i in range(inventory.size()):
			if inventory[i].get("type", "") == desired and int(inventory[i].get("level",0)) == 1: indices.append(i)
		if indices.size() >= 3:
			for j in range(2,-1,-1): inventory.remove_at(indices[j])
			inventory.append({"recipe":strategy})
	# Merge identical pairs, leaving I ingredients until a recipe can be made.
	var changed := true
	while changed:
		changed = false
		for i in range(inventory.size()):
			if not inventory[i].has("level") or int(inventory[i].level)>=5: continue
			if strategy != "uruz" and int(inventory[i].level)==1: continue
			for j in range(i+1,inventory.size()):
				if inventory[i] == inventory[j]:
					inventory[i] = inventory[i].duplicate()
					inventory[i].level += 1
					inventory.remove_at(j)
					changed = true
					break
			if changed: break

func _cost(queue: Array) -> int:
	var cost := 0
	for key: String in queue:
		if key not in GameData.boss_types: cost += int(GameData.VERSUS_MONSTER_COSTS.get(key,25))
	return cost

func _queue(wave: int, base: Array[String], multiplier: float) -> Array[String]:
	if budget_profile in ["proposal", "proposal2"]:
		return _proposal_queue(wave,base)
	if is_equal_approx(multiplier,1.0): return base.duplicate()
	if wave <= 9:
		var budget := floori(int(GameData.EARLY_WAVE_WEIGHT_BUDGETS[wave])*multiplier)
		var pool := SaveManager.get_unlocked_monsters_list()
		var result: Array[String] = []
		while true:
			var choices: Array[String] = []
			for key: String in pool:
				if key in GameData.boss_types or GameData.enemy_types[key].get("summon_only",false): continue
				var candidate := result.duplicate()
				candidate.append(key)
				if _cost(WaveBuilder._enforce_companion_rules(candidate)) <= budget: choices.append(key)
			if choices.is_empty(): break
			result.append(choices[randi()%choices.size()])
			result = WaveBuilder._enforce_companion_rules(result)
		result.shuffle()
		return result
	var regular: Array[String] = []
	var bosses: Array[String] = []
	for key: String in base:
		if key in GameData.boss_types: bosses.append(key)
		else: regular.append(key)
	var result: Array[String] = []
	if regular.is_empty(): return bosses.duplicate()
	for i in range(maxi(1,roundi(regular.size()*multiplier))): result.append(regular[i%regular.size()])
	result.append_array(bosses)
	return WaveBuilder._enforce_companion_rules(result)

func _proposal_budget(wave: int) -> int:
	if budget_profile == "proposal2":
		var adjusted := {
			1:125, 2:175, 3:275, 4:360, 5:470, 6:550, 7:650, 8:780, 9:900,
			10:600, 11:1250, 12:1400, 13:1650, 14:1850, 15:1500, 16:1250,
			17:1250, 18:1000, 19:1050, 20:750, 21:580, 22:575, 23:480,
			24:1250, 25:1200
		}
		return int(adjusted.get(wave,0))
	var budgets := {
		1:105, 2:145, 3:230, 4:295, 5:390, 6:460, 7:550, 8:650, 9:760,
		10:500, 11:1055, 12:1170, 13:1440, 14:1550, 15:1430, 16:1840,
		17:1100, 18:825, 19:875, 20:635, 21:520, 22:500, 23:405,
		24:1460, 25:1650
	}
	return int(budgets.get(wave,0))

func _proposal_queue(wave: int, base: Array[String]) -> Array[String]:
	var target := _proposal_budget(wave)
	if wave <= 9:
		var pool := SaveManager.get_unlocked_monsters_list()
		var result: Array[String] = []
		while true:
			var choices: Array[String] = []
			for key: String in pool:
				if key in GameData.boss_types or GameData.enemy_types[key].get("summon_only",false): continue
				var candidate := result.duplicate()
				candidate.append(key)
				if _cost(WaveBuilder._enforce_companion_rules(candidate)) <= target: choices.append(key)
			if choices.is_empty(): break
			result.append(choices[randi()%choices.size()])
			result = WaveBuilder._enforce_companion_rules(result)
		result.shuffle()
		return result
	var regular: Array[String] = []
	var bosses: Array[String] = []
	for key: String in base:
		if key in GameData.boss_types: bosses.append(key)
		else: regular.append(key)
	var result: Array[String] = bosses.duplicate()
	if regular.is_empty(): return result
	regular.shuffle()
	var attempts := maxi(regular.size() * 4, 8)
	for i in range(attempts):
		var candidate := result.duplicate()
		candidate.append(regular[i % regular.size()])
		var enforced := WaveBuilder._enforce_companion_rules(candidate)
		if _cost(enforced) <= target:
			result = enforced
		else:
			break
	return result

func _trial(wave: int, run_seed: int, strategy: String, multiplier: float, inventory: Array, queue: Array[String]) -> Dictionary:
	MatchState.difficulty = "normal"
	MatchState.patron_god = "none"
	MatchState.reset_for_new_run()
	var battle = load("res://scenes/battle/Battle.tscn").instantiate()
	battle.set_script(preload("res://tests/godot/BudgetResearchBattle.gd"))
	add_child(battle)
	for i in range(inventory.size()):
		var item: Dictionary = inventory[i]
		var cell: Vector2i = CELLS[i]
		if item.has("recipe"):
			MatchState.placed_runes[cell] = {"type":"recipe_tower","recipe":item.recipe}
			battle._spawn_tower_node(cell,"recipe_tower",item.recipe,1)
		else:
			MatchState.placed_runes[cell] = {"type":"tower","rune":item.type,"level":item.level}
			battle._spawn_tower_node(cell,"tower",item.type,item.level)
	if not Pathfinder.is_path_valid(MatchState.placed_runes): failures.append("invalid path")
	battle.navigation.queue_redraw()
	var nominal := 0.0
	for tower: Tower in battle.towers_layer.get_children():
		var stats := tower.get_stats()
		nominal += float(stats.get("damage",0))*(1.0 if stats.get("attack_mode", "projectile")=="aura" else float(stats.get("attack_speed",0)))
	var scale := pow(1.17,clampf(wave-6,0,9))*pow(1.21,maxi(0,wave-15))
	var hp := 0.0
	for key: String in queue: hp += roundf(float(GameData.enemy_types[key].get("hp",30))*scale)
	MatchState.wave_number = wave-1
	MatchState.tower_placed = true
	battle._debug_override_wave = queue.duplicate()
	battle._launch_wave_now()
	MatchState.active_weather = null
	battle._recalculate_all_auras()
	seed(300000 + run_seed*100 + wave)
	var history: Array[float] = [0.0]
	var peak := 0.0
	var frames := 0
	while MatchState.wave_in_progress and frames < 18000:
		await get_tree().process_frame
		if not is_equal_approx(get_process_delta_time(),STEP):
			push_error("BudgetResearch requires --fixed-fps 60")
			get_tree().quit(2)
			return {}
		frames += 1
		history.append(MatchState.total_damage)
		if history.size()>61: history.pop_front()
		peak = maxf(peak,MatchState.total_damage-history[0])
	var timeout := MatchState.wave_in_progress
	if timeout: failures.append("timeout wave %d" % wave)
	var result := {"wave":wave,"seed":run_seed,"strategy":strategy,"multiplier":multiplier,"profile":budget_profile,"target_budget":_proposal_budget(wave) if budget_profile in ["proposal", "proposal2"] else null,"passed":not timeout and not battle._is_game_over and MatchState.tavern_hp>0,"no_leaks":not timeout and MatchState.tavern_hp==100,"cost":_cost(queue),"queue_hp":hp,"nominal_dps":nominal,"peak_dps":peak,"average_dps":MatchState.total_damage/maxf(STEP,frames*STEP),"timeout":timeout,"hp":MatchState.tavern_hp,"frames":frames,"damage":MatchState.total_damage,"queue":queue,"inventory":inventory.duplicate(true)}
	battle.free()
	await get_tree().process_frame
	return result

func _save() -> void:
	DirAccess.make_dir_recursive_absolute("res://docs/research")
	var file := FileAccess.open(output,FileAccess.WRITE)
	file.store_string(JSON.stringify({"mode":"independent_wave_inventory_snapshot","plan_sha256":plan_sha256,"ragnarok_design_min_wave":24 if optimized else null,"rows":rows,"failures":failures,"seeds":seed_count,"step":STEP,"cells":CELLS,"independent_wave_hp":100,"weather":false,"gifts":false},"\t"))
