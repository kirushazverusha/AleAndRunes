extends Node

# Каждый CAMPAIGN содержит [стратегия, seed, волны]. Формат строки волны:
# [номер, HP после регена, прорывы, из них боссы, длина очереди, башни, погода, бюджет].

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
	for arg in args:
		if arg.begins_with("--count="): count = int(arg.trim_prefix("--count="))
		if arg.begins_with("--start="): start = int(arg.trim_prefix("--start="))
		if arg.begins_with("--route="): routes = [arg.trim_prefix("--route=")]
		if arg.begins_with("--speed="): speed = float(arg.trim_prefix("--speed="))
	if count < 1 or start < 0 or speed not in GameData.SPEED_LEVELS or routes[0] not in ROUTES:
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

func _run(route: String,id: int) -> void:
	seed(100000 + id)
	SaveManager.data = SaveManager.make_empty_save()
	MatchState.difficulty = "normal"
	MatchState.patron_god = "none"
	MatchState.reset_for_new_run()
	var battle := preload("res://scenes/battle/Battle.tscn").instantiate()
	battle.set_script(TrialBattle)
	battle.hand_seed = 400000 + id*100
	battle.hide()
	add_child(battle)
	MatchState.game_speed = speed
	var rows := []
	for wave in range(1,31):
		if not battle._pending_cards.is_empty():
			var pick: String = battle._pending_cards[0][0]
			for card in battle._pending_cards:
				if card[0] in ["tavern_regen","damage_boost","range_boost","thor_wrath","odin_eye"]:
					pick = card[0]
					break
			battle._apply_selected_card(pick)
		seed(200000 + id*100 + wave)
		_place(battle,route,wave)
		await get_tree().process_frame
		if not MatchState.tower_placed or not is_equal_approx(get_process_delta_time(),1.0/60.0):
			push_error("Invalid placement or missing --fixed-fps 60 at wave %d" % wave)
			get_tree().quit(2)
			return
		if (id % 2 == 0) != swap_layout and wave <= 5:
			for y in range(4,-1,-1):
				if MatchState.walls_placed >= MatchState.max_walls: break
				if not MatchState.placed_runes.has(Vector2i(10,y)):
					battle._try_place_wall(Vector2i(10,y))
		leaks = 0
		bosses = 0
		seed(300000 + id*100 + wave)
		battle._launch_wave_now()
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
		if MatchState.tavern_hp <= 0: break
	print("CAMPAIGN ",JSON.stringify([route,id,rows]))
	battle.free()
	await get_tree().process_frame
