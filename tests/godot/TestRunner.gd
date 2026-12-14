extends Node

var failures: Array[String] = []
var checks: int = 0

func check(condition: bool, message: String) -> void:
	checks += 1
	if not condition:
		failures.append(message)
		push_error(message)

func _ready() -> void:
	# Run with: godot --headless --path . res://tests/godot/TestRunner.tscn -- --test
	if not "--test" in OS.get_cmdline_user_args():
		push_error("Tests require -- --test to isolate player progress.")
		get_tree().quit(2)
		return
	SaveManager.data = SaveManager.make_empty_save()
	MatchState.reset_for_new_run()
	if not "--effects-only" in OS.get_cmdline_user_args():
		preload("res://tests/godot/TimingTests.gd").run(self)
	if "--timing-only" in OS.get_cmdline_user_args():
		_finish()
		return
	preload("res://tests/godot/EffectTests.gd").run(self)
	if "--effects-only" in OS.get_cmdline_user_args():
		_finish()
		return
	_test_save_migration()
	_test_recipe_unlock_progression()
	_test_recipe_book_unlock_display()
	_test_cards()
	_test_recipes_and_merges()
	_test_waves()
	preload("res://tests/godot/OpeningBalanceTests.gd").run(self)
	_test_combat()
	_test_enemy_poses()
	_test_network_economy()
	_test_field_navigation()
	_test_battle_ui_layout()
	_test_battle_atmosphere()
	_finish()

func _finish() -> void:
	for message in failures:
		print("FAIL: ", message)
	print("Checks: %d; failures: %d" % [checks, failures.size()])
	get_tree().quit(0 if failures.is_empty() else 1)

func _test_enemy_poses() -> void:
	MatchState.reset_for_new_run()
	AudioManager.enabled = false
	MatchState.wave_in_progress = true
	for key in EnemyVisual.ANIMATED_ENEMIES:
		check(EnemyVisual.has_animation_set(key), key + " animation set")
		if not EnemyVisual.has_animation_set(key):
			continue
		var enemy := preload("res://scenes/entities/Enemy.tscn").instantiate() as Enemy
		add_child(enemy)
		enemy.setup(key, 1, Vector2(300, 300))
		enemy.path_points = PackedVector2Array([Vector2(900, 300)])
		var idle := enemy.sprite.texture as AtlasTexture
		enemy._process(0.01)
		check(enemy.sprite.flip_h == (not EnemyVisual.SHEETS.has(key)), key + " faces path direction")
		var regions := []
		for pose in [["idle", 0], ["hit", 0], ["dead", 0], ["walk", 0], ["walk", 1], ["walk", 2]]:
			var tile := EnemyVisual.texture_for(key, pose[1], pose[0]) as AtlasTexture
			check(tile.atlas == idle.atlas and Rect2(Vector2.ZERO, idle.atlas.get_size()).encloses(tile.region),
					key + " pose within one atlas")
			check(tile.region.has_area() and (key == "berserker" or tile.region not in regions), key + " separate pose")
			regions.append(tile.region)
		if key == "berserker" and regions.size() == 6:
			check(regions[3] != regions[4] and regions[4] != regions[5], key + " distinct walk frames")
		check(enemy.sprite.texture == EnemyVisual.texture_for(key, 0), key + " first step")
		enemy._process(0.25)
		check(enemy.sprite.texture == EnemyVisual.texture_for(key, 2), key + " opposite step")
		enemy.stun_timer = 0.1
		enemy._process(0.02)
		check(enemy.sprite.texture == idle and enemy.sprite.scale.y > enemy.sprite.scale.x, key + " idle breathing")
		enemy.stun_timer = 0.0
		enemy.take_damage(1.0)
		enemy._process(0.05)
		check(enemy.sprite.texture == EnemyVisual.texture_for(key, 0, "hit") and absf(enemy.sprite.position.x) > 0, key + " recoil")
		enemy._process(0.14)
		check(enemy.animation_state == "walk", key + " resume walk")
		enemy.take_damage(enemy.max_hp * 10)
		check(enemy.sprite.texture == EnemyVisual.texture_for(key, 0, "dead") and not enemy.alive, key + " dead")
		enemy.free()
	MatchState.reset_for_new_run()

func _test_field_navigation() -> void:
	MatchState.reset_for_new_run()
	AudioManager.enabled = false
	var battle = preload("res://scenes/battle/Battle.tscn").instantiate()
	add_child(battle)
	var nav = battle.navigation
	var obstacle := Vector2i(6, 6)
	var point: Vector2 = nav.center(obstacle)
	check(nav.route.get_closest_point(point).distance_to(point) < 1, "initial path through cell")
	battle.net_apply_wall(obstacle)
	check(nav.route.get_closest_point(point).distance_to(point) > 30, "route bypasses wall")
	var target := Vector2i(6, 5)
	var source := Vector2i(4, 5)
	for c in [source, target, Vector2i(8, 5)]:
		battle.net_apply_wall(c)
		battle.net_apply_tower(c, "Совело", 1)
	battle._on_field_left_click(target)
	check(nav.recipes.size() == 3 and nav.merging.size() == 3, "simultaneous merge and recipe")
	nav.show_recipe("mjoelnir")
	check(nav.preview.size() == 3 and nav.preview[0] == target, "preview uses selected ingredients")
	battle.net_apply_merge(target, source)
	check(nav.recipes.is_empty() and nav.merging.is_empty() and nav.preview.is_empty(), "clear marks after merge")
	check(not battle._tower_nodes.has(source) and battle._wall_nodes.has(source), "wall replaces lit tower")
	MatchState.max_tavern_hp = 100
	for pair in [[100,0], [76,0], [75,1], [50,2], [25,3], [1,3], [0,4], [51,1], [100,0]]:
		MatchState.tavern_hp = pair[0]
		nav.update_tavern()
		check(nav.stage == pair[1] and nav.clearing.visible == (pair[1] > 0), "tavern at %d HP" % pair[0])
	battle.free()

func _test_battle_atmosphere() -> void:
	var atmosphere := preload("res://scripts/ui/BattleAtmosphere.gd").new()
	add_child(atmosphere)
	atmosphere.set_illustrated(false)
	atmosphere.set_weather("dense_fog")
	check(atmosphere.weather == "dense_fog" and not atmosphere.illustrated, "Fallback map disables illustrated atmosphere anchors")
	atmosphere.set_weather("blizzard")
	check(atmosphere.weather == "blizzard", "Blizzard weather is forwarded to atmosphere")
	atmosphere.trigger_lightning(Vector2(50, 60))
	check(atmosphere.lightning_flash > 0.0 and atmosphere.lightning_target == Vector2(50, 60), "Lightning flash is event-triggered")
	atmosphere.free()

func _test_battle_ui_layout() -> void:
	var battle := preload("res://scenes/battle/Battle.tscn").instantiate()
	add_child(battle)
	MatchState.tavern_hp = 73
	MatchState.max_tavern_hp = 100
	battle._selected_cell = Vector2i(-1, -1)
	battle._update_info_panel()
	check(battle.info_panel.visible and battle.info_label.text.contains("73 / 100"), "Empty selection keeps tavern health panel visible")
	check(battle.get_card_rect(0, 3).position.x < battle.get_card_rect(1, 3).position.x, "Gift cards use a shared centered layout")
	var hand_btn := battle.hand_box.get_child(0) as Button
	check(hand_btn != null and hand_btn.icon != null and hand_btn.get_child_count() > 0, "Hand rune button uses TowerVisual icon and level badge")
	var ft := preload("res://scenes/entities/FloatingText.tscn").instantiate() as FloatingText
	battle.fx_layer.add_child(ft)
	ft.setup(Vector2(200, 300), "42")
	check(ft.position == Vector2(200, 300), "FloatingText uses local coordinates inside FxLayer")
	ft.free()
	battle.free()


func _test_save_migration() -> void:
	var normalized := SaveManager.normalize_save({"silver": 250.0, "upgrades": {"strong_tavern": 2.0}, "settings": {"fullscreen": true}})
	check(int(normalized["silver"]) == 250, "Pygame silver survives JSON numeric conversion")
	check(int(normalized["upgrades"]["strong_tavern"]) == 2, "Pygame upgrades survive migration")
	check(normalized["upgrades"].has("rich_hand"), "Old saves receive new upgrade keys")
	check(normalized["stats"].has("best_endless_wave"), "Old saves receive endless record")
	check(normalized["settings"].has("music_volume"), "Partial settings receive defaults")
	check(SaveManager.get_upgrade_price("missing") == -1, "Unknown purchases are rejected")

func _test_recipe_unlock_progression() -> void:
	SaveManager.data = SaveManager.make_empty_save()
	check(GameData.UNLOCKABLE_RECIPES["skadi_bow"] == "reach_wave_6", "Skadi recipe uses the sixth-wave unlock")
	check(not "Скади" in GameData.ACHIEVEMENTS["reach_wave_15"]["reward_text"], "Wave fifteen does not promise Skadi again")
	check(not SaveManager.is_recipe_unlocked("skadi_bow"), "Skadi stays locked before the unlock achievement")
	SaveManager.evaluate_achievements(5)
	check(not SaveManager.is_recipe_unlocked("skadi_bow"), "Skadi stays locked at wave five")
	SaveManager.evaluate_achievements(6)
	check("reach_wave_6" in SaveManager.data["unlocked_achievements"], "Sixth-wave achievement is recorded")
	check(SaveManager.is_recipe_unlocked("skadi_bow"), "Skadi unlocks at wave six")
	var persisted := SaveManager.normalize_save(SaveManager.data.duplicate(true))
	check("skadi_bow" in persisted["unlocked_recipes"], "Skadi unlock survives save normalization")
	SaveManager.data = SaveManager.make_empty_save()

func _test_recipe_book_unlock_display() -> void:
	SaveManager.data = SaveManager.make_empty_save()
	var battle := preload("res://scenes/battle/Battle.tscn").instantiate()
	add_child(battle)
	var locked_panel := BattleOverlays.open_recipe_book(battle, {})
	var locked_labels := locked_panel.find_children("*", "Label", true, false)
	var locked_skadi := false
	for node in locked_labels:
		if node is Label and node.text == "ЗАБЛОКИРОВАНО":
			locked_skadi = true
	check(locked_skadi, "Recipe book hides locked recipe details")
	locked_panel.queue_free()
	SaveManager.data["unlocked_recipes"] = ["skadi_bow"]
	var open_panel := BattleOverlays.open_recipe_book(battle, {})
	var open_labels := open_panel.find_children("*", "Label", true, false)
	var skadi_name_visible := false
	for node in open_labels:
		if node is Label and node.text == "Лук Скади":
			skadi_name_visible = true
	check(skadi_name_visible, "Recipe book shows unlocked Skadi")
	open_panel.queue_free()
	battle.free()
	SaveManager.data = SaveManager.make_empty_save()

func _test_cards() -> void:
	var base_damage := float(MatchState.rune_stats["Уруз"]["levels"][1]["damage"])
	for i in range(10):
		MatchState.apply_card_bonus("damage_boost")
		MatchState.apply_card_bonus("speed_boost")
		MatchState.apply_card_bonus("range_boost")
		MatchState.apply_card_bonus("tavern_regen")
		MatchState.apply_card_bonus("max_hp")
	check(is_equal_approx(float(MatchState.rune_stats["Уруз"]["levels"][1]["damage"]), base_damage * 1.30), "Damage cards add up to 30%, without per-card rounding")
	check(is_equal_approx(float(MatchState.rune_stats["Уруз"]["levels"][1]["attack_speed"]), 1.30), "Attack speed cards cap at 30%")
	check(is_equal_approx(float(MatchState.rune_stats["Уруз"]["levels"][1]["range"]), 2.5), "Range cards cap at +1 cell")
	check(MatchState.tavern_regen == 12, "Regen cards cap at +12")
	check(MatchState.max_tavern_hp == 160, "Health cards cap at +60")
	MatchState.reset_for_new_run()
	check(MatchState.card_bonuses.is_empty(), "New run clears card caps")

func _test_recipes_and_merges() -> void:
	var placed := {
		Vector2i(1, 1): {"type": "tower", "rune": "Совело", "level": 1},
		Vector2i(2, 1): {"type": "tower", "rune": "Совело", "level": 1},
		Vector2i(3, 1): {"type": "tower", "rune": "Совело", "level": 1},
	}
	check(RuneManager.get_recipe_cells("mjoelnir", placed, Vector2i(2, 1)).size() == 3, "Repeated ingredients use three separate runes")
	var ingredients: Array[Vector2i] = [Vector2i(1, 1), Vector2i(2, 1), Vector2i(3, 1)]
	check(RuneManager.can_craft_cells("mjoelnir", ingredients, placed, Vector2i(2, 1)), "Remote crafting accepts the exact ingredient multiset")
	var repeated: Array[Vector2i] = [Vector2i(1, 1), Vector2i(1, 1), Vector2i(3, 1)]
	check(not RuneManager.can_craft_cells("mjoelnir", repeated, placed, Vector2i(1, 1)), "Remote crafting rejects repeated cells")
	placed.erase(Vector2i(3, 1))
	check(RuneManager.get_recipe_cells("mjoelnir", placed).is_empty(), "One rune cannot satisfy two ingredients")
	check(RuneManager.get_merge_cells(placed, Vector2i(2, 1))[1] == Vector2i(1, 1), "Merge partner is deterministic")
	placed[Vector2i(2, 1)]["level"] = 5
	check(RuneManager.get_merge_cells(placed, Vector2i(2, 1)).is_empty(), "Level-five runes cannot merge")
	check(Pathfinder.is_path_valid({}), "Empty board reaches all checkpoints")

func _test_waves() -> void:
	var experiment := preload("res://tests/godot/EarlyWaveExperiment.gd")
	for preset: String in experiment.PRESETS:
		for run_seed in range(100):
			for wave: int in GameData.EARLY_WAVE_WEIGHT_BUDGETS:
				seed(run_seed)
				var trial: Array[String] = experiment.build(wave, [], preset)
				var cost := 0
				for key: String in trial:
					cost += int(GameData.VERSUS_MONSTER_COSTS[key])
				var cap := int(floor(int(experiment.BASE_BUDGETS[wave]) * (1.2 if preset == "budget20" else 1.1)))
				check(not trial.is_empty() and cost <= cap, "Experimental early wave respects total cap")
				if preset == "budget10":
					seed(run_seed)
					check(trial == WaveBuilder.build_wave_queue(wave), "Production wave matches accepted plus-ten-percent candidate")
				for leader: String in GameData.ENEMY_COMPANION_RULES:
					if leader in trial:
						for companion: String in GameData.ENEMY_COMPANION_RULES[leader]:
							check(companion in trial, "Experimental wave preserves companions")
		seed(42)
		var first: Array[String] = experiment.build(6, [], preset)
		seed(42)
		check(first == experiment.build(6, [], preset), "Experimental seed is reproducible")
	for wave in range(1, 61):
		var queue := WaveBuilder.build_wave_queue(wave, [], SaveManager.get_unlocked_monsters_list())
		check(not queue.is_empty(), "Wave %d has enemies" % wave)
		for key in queue:
			check(GameData.enemy_types.has(key), "Wave %d references known enemy %s" % [wave, key])
		if wave > GameData.MAX_WAVES and wave % 10 != 0:
			for key in GameData.boss_types:
				check(key not in queue, "Endless bosses appear only every tenth wave")
		if GameData.WAVE_CONFIG.has(wave):
			var expected_counts: Dictionary = {}
			var config = GameData.WAVE_CONFIG[wave]
			if config is Dictionary:
				expected_counts = config.duplicate()
			else:
				for pair in config:
					expected_counts[str(pair[0])] = int(expected_counts.get(str(pair[0]), 0)) + int(pair[1])
			var actual_counts: Dictionary = {}
			# Configured bosses may require companions absent from the source list.
			for leader: String in GameData.ENEMY_COMPANION_RULES:
				if int(expected_counts.get(leader, 0)) > 0:
					for companion: String in GameData.ENEMY_COMPANION_RULES[leader]:
						if not expected_counts.has(companion):
							expected_counts[companion] = 1
			for key in queue:
				actual_counts[key] = int(actual_counts.get(key, 0)) + 1
			check(actual_counts == expected_counts, "Campaign wave %d preserves configured enemy counts" % wave)
	for run_seed in range(100):
		for wave: int in GameData.EARLY_WAVE_WEIGHT_BUDGETS:
			seed(run_seed)
			var early := WaveBuilder.build_wave_queue(wave)
			var cost := 0
			for enemy: String in early:
				cost += int(GameData.VERSUS_MONSTER_COSTS[enemy])
			check(not early.is_empty() and cost <= int(GameData.EARLY_WAVE_WEIGHT_BUDGETS[wave]), "Early wave stays within budget including companions")
			for leader: String in GameData.ENEMY_COMPANION_RULES:
				if leader in early:
					for companion: String in GameData.ENEMY_COMPANION_RULES[leader]:
						check(companion in early, "Early leader has its companion")
	seed(42)
	var repeated := WaveBuilder.build_wave_queue(6)
	seed(42)
	check(repeated == WaveBuilder.build_wave_queue(6), "Wave seed is reproducible")
	for wave in [11, 19, 21, 29, 31, 39, 41]:
		var expected := 0
		for stage: Dictionary in GameData.WAVE_STAGE_TEMPLATES:
			if wave >= stage["min"] and wave <= stage["max"]:
				expected = stage["base_count"] + (wave - stage["min"]) * stage["count_per_wave"]
		if wave == 41:
			expected = GameData.ENDLESS_WAVE_SETTINGS["base_count"] + wave
		check(WaveBuilder.build_wave_queue(wave, [], ["small_rat"]).size() == expected, "Wave %d uses its progression stage" % wave)
	var endless_bosses := 0
	for enemy: String in WaveBuilder.build_wave_queue(50, [], ["small_rat"]):
		if enemy in GameData.boss_types:
			endless_bosses += 1
	check(endless_bosses == 2, "Wave fifty has two endless bosses")
	var restricted := WaveBuilder.build_wave_queue(9, [], ["nix"])
	check(restricted.is_empty(), "Restricted pool cannot inject a forbidden companion")
	var custom := WaveBuilder.build_wave_queue(12, ["wolf", "troll"])
	check(custom == ["wolf", "troll"], "Custom/Versus horde replaces regular wave")

func _test_combat() -> void:
	var scene := load("res://scenes/entities/Enemy.tscn") as PackedScene
	var enemy := scene.instantiate() as Enemy
	add_child(enemy)
	enemy.setup("skeleton", 1, Vector2(192.5, 38.5), -1)
	check(enemy.checkpoint_index == -1, "Spawn starts before first checkpoint")
	check(enemy.position == Vector2(192.5, 38.5), "Enemy coordinates are relative to field")
	check(is_equal_approx(enemy.take_damage(10.0, "physical", "projectile"), 6.0), "Wooden shield reduces physical projectiles")
	check(is_equal_approx(enemy.take_damage(10.0, "magic", "projectile"), 10.0), "Magic bypasses wooden shield")
	check(is_equal_approx(enemy.take_damage(10.0, "hybrid", "projectile"), 8.0), "Hybrid damage splits into physical and magic")
	enemy.hp = enemy.max_hp
	check(is_equal_approx(enemy.take_damage(10.0, "physical", "projectile", 1.0), 10.0), "Full armor penetration bypasses shield")
	enemy.queue_free()

func _test_network_economy() -> void:
	var controller := MultiplayerBattleController.new(Control.new())
	check(GameData.get_versus_wave_income(1) == 85, "Initial Versus budget matches Pygame")
	check(GameData.get_versus_wave_income(2) == 110, "Next Versus budget matches Pygame")
	check(controller.try_hire_monster("small_rat"), "Hire accepts affordable monster")
	check(controller.versus_budget == 77, "Hiring uses Pygame prices")
	controller.refund_all()
	check(controller.versus_budget == 85, "Refund restores exact budget")
	var first := controller._sanitize_incoming_horde(["small_rat", "unknown"])
	var repeated := controller._sanitize_incoming_horde(["small_rat"])
	check(first == repeated, "Readiness toggle does not spend opponent budget repeatedly")
	controller.battle.free()
