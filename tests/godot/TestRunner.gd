extends Node

const WavePowerModelAPI := preload("res://scripts/battle/WavePowerModel.gd")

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
	_test_campaign_power()
	_test_run_journal()
	var results := preload("res://tests/godot/BuildComparison.gd")._summarize_wave10([
		{"route": "a", "wave": 10, "lost": true, "hp": 0},
		{"route": "a", "wave": 10, "lost": false, "hp": 30}])
	check(results.a.reached == 2 and results.a.cleared == 1 and results.a.mean_hp == 30, "Wave 10 counts only survivors in mean HP")
	_test_wave_preview()
	preload("res://tests/godot/ActiveMechanicTests.gd").run(self)
	preload("res://tests/godot/OpeningBalanceTests.gd").run(self)
	_test_combat()
	_test_enemy_poses()
	_test_network_economy()
	_test_field_navigation()
	_test_battle_ui_layout()
	_test_battle_atmosphere()
	_test_recipe_steps()
	await _test_recipe_pin()
	await _test_sidebar_and_placement()
	_finish()

func _test_sidebar_and_placement() -> void:
	MatchState.reset_for_new_run()
	for key in ["Иса", "Совело", "Уруз"]:
		MatchState.hand_runes.append({"type": key, "level": 1})
	var b := preload("res://scenes/battle/Battle.tscn").instantiate()
	add_child(b)
	await get_tree().process_frame
	await get_tree().process_frame
	b._pin_recipe("mjoelnir")
	var pinned: Rect2 = b._recipe_tracker.get_global_rect()
	for child in b.craft_box.get_children():
		child.free()
	b.sidebar.show_scouts(b.craft_box, {"queue": GameData.enemy_types.keys(), "wave": 1, "weather": ""})
	for i in 6:
		await get_tree().process_frame
	b.info_panel.scroll_vertical = 5000
	await get_tree().process_frame
	check(b.info_panel.scroll_vertical > 0, "Long scouting list scrolls")
	check(not b.info_panel.get_global_rect().intersects(pinned), "Scouts stay above the recipe")
	check(b._recipe_tracker.get_global_rect() == pinned, "Scrolling keeps the recipe fixed")
	var cell := Vector2i(9, 5)
	var second := Vector2i(10, 5)
	b._try_place_wall(cell)
	b._try_place_wall(second)
	var enemy := preload("res://scenes/entities/Enemy.tscn").instantiate() as Enemy
	b.enemies_layer.add_child(enemy)
	enemy.position = b._cell_center(cell) + Vector2.UP * GameData.CELL_SIZE
	enemy.hit_radius = GameData.CELL_SIZE
	var mb := InputEventMouseButton.new()
	mb.button_index = MOUSE_BUTTON_LEFT
	mb.pressed = true
	mb.position = b._world_root.to_global(b._cell_center(cell))
	b._input_ctrl.handle_input(mb)
	check(b._selected_enemy == enemy, "Enemy remains selectable without a rune")
	MatchState.selected_rune_index = 0
	b._input_ctrl.zoom_at(1.35, mb.position)
	mb.position = b._world_root.to_global(b._cell_center(cell))
	b._input_ctrl.handle_input(mb)
	check(b._tower_nodes.has(cell) and not b._wall_nodes.has(cell), "Selected rune takes priority on a wall at zoom")
	check(b._selected_enemy == null, "Building clears the enemy selection")
	MatchState.selected_rune_index = 0
	mb.position = b._world_root.to_global(b._cell_center(second))
	var count := MatchState.hand_runes.size()
	b._input_ctrl.handle_input(mb)
	check(b.message_label.visible and b.message_label.text.contains("после волны"), "Show the wave limit")
	check(b._wall_nodes.has(second) and MatchState.hand_runes.size() == count and MatchState.selected_rune_index == 0, "A refused placement keeps the wall and selected rune")
	MatchState.tower_placed = false
	MatchState.wave_number = 1
	b._input_ctrl.handle_input(mb)
	check(b._tower_nodes.has(second) and MatchState.hand_runes.size() == count - 1, "Next wave allows placement")
	b.free()
	MatchState.reset_for_new_run()

func _test_recipe_steps() -> void:
	var hand := [{"type": "Уруз", "level": 1}, {"type": "Иса", "level": 1}, {"type": "Совело", "level": 1}]
	check(GameData.get_recipe_hint("plasma", {}, hand).begins_with("Поставьте"), "A full hand cannot be crafted directly")
	var board := {
		Vector2i(1, 1): {"type": "tower", "rune": "Уруз", "level": 1},
		Vector2i(2, 1): {"type": "tower", "rune": "Совело", "level": 1}}
	var high := [{"type": "Иса", "level": 3}]
	var hint := GameData.get_recipe_hint("plasma", board, high)
	check(hint.contains("Иса III") and hint.contains("до I за 2 шага") and hint.contains("2 уровня"), "Show downgrade cost before placing")
	board[Vector2i(3, 1)] = {"type": "tower", "rune": "Иса", "level": 3}
	check(GameData.get_recipe_hint("plasma", board).begins_with("Выберите руну Иса III"), "Downgrade a placed rune")
	board[Vector2i(3, 1)].level = 1
	check(GameData.get_recipe_hint("plasma", board, [], 3) == "Готово к сборке", "Full field can craft")
	check(GameData.get_recipe_field_progress("fimbulwinter", board) == Vector2i(1, 3), "One Isa only counts once")
	board[Vector2i(4, 1)] = {"type": "tower", "rune": "Иса", "level": 1}
	check(not GameData.get_recipe_hint("fimbulwinter", board, hand, 4).contains("Слейте"), "Keep both required Isa towers")
	board[Vector2i(5, 1)] = {"type": "tower", "rune": "Уруз", "level": 1}
	check(GameData.get_recipe_hint("fimbulwinter", board, hand, 5).contains("две руны Уруз"), "Merge spare pair before placing at cap")

func _click_control(control: Control) -> void:
	for down in [true, false]:
		var event := InputEventMouseButton.new()
		event.button_index = MOUSE_BUTTON_LEFT
		event.position = control.get_global_rect().get_center()
		event.pressed = down
		get_viewport().push_input(event, true)

func _test_recipe_pin() -> void:
	NetworkManager.is_mp = false
	SaveManager.data = SaveManager.make_empty_save()
	MatchState.reset_for_new_run()
	var battle := preload("res://scenes/battle/Battle.tscn").instantiate()
	add_child(battle)
	battle._toggle_recipe_book()
	await get_tree().process_frame
	await get_tree().process_frame
	var panel: Panel = battle._recipe_book_panel
	check(panel.find_child("Pin_skadi_bow", true, false) == null, "Locked Skadi cannot be pinned")
	var unlock_hint := false
	for label in panel.find_children("*", "RichTextLabel", true, false):
		if label.text.contains("Ледяной след") and label.text.contains("6-й"):
			unlock_hint = true
	check(unlock_hint, "Locked recipe names achievement and wave")
	var first := panel.find_child("Pin_mjoelnir", true, false) as Button
	var plasma := panel.find_child("Pin_plasma", true, false) as Button
	_click_control(first)
	check(battle._pinned_recipe == "mjoelnir", "Click pins first recipe")
	_click_control(plasma)
	check(not first.button_pressed and plasma.button_pressed and battle._pinned_recipe == "plasma", "Only one pin at a time")
	_click_control(plasma)
	check(not battle._recipe_tracker.visible, "Click again unpins")
	_click_control(plasma)
	battle._toggle_recipe_book()
	await get_tree().process_frame
	var tracker: Button = battle._recipe_tracker
	check(tracker.is_visible_in_tree() and tracker.count.text == "0/3", "Tracker persists outside book")
	check(tracker.artwork.texture != null and tracker.title.text == "Плазма", "Tracker shows recipe art and title")
	check(not tracker.get_global_rect().intersects(battle.info_panel.get_global_rect()), "Tracker leaves tower controls clear")
	battle._pin_recipe("svartalf_twilight")
	tracker.show_recipe("svartalf_twilight", Vector2i(2, 3), "Поставьте руну Эйваз V и понизьте до II за 3 шага. Потеряете 3 уровня")
	await get_tree().process_frame
	check(tracker.title.get_rect().end.y < 84 and tracker.hint.get_rect().end.y <= tracker.size.y - 14, "Long recipe title and downgrade fit the frame")
	battle._pin_recipe("plasma")
	_click_control(tracker)
	await get_tree().process_frame
	var reopened: Array = battle._recipe_book_panel.find_children("Pin_*", "Button", true, false)
	check(reopened[0].name == "Pin_plasma" and reopened[0].button_pressed, "Pinned recipe reopens first")
	MatchState.wave_number = 6
	battle._on_wave_finished()
	check(battle._recipe_book_panel.find_child("Pin_skadi_bow", true, false) != null, "Open book reflects new wave unlock")
	check(battle._pinned_recipe == "plasma", "Wave change preserves the pin")
	battle._toggle_recipe_book()
	var cells: Array[Vector2i] = [Vector2i(2, 2), Vector2i(3, 2), Vector2i(4, 2)]
	for i in range(3):
		MatchState.placed_runes[cells[i]] = {"type": "tower", "rune": GameData.RECIPES.plasma.rune_types[i], "level": 1}
		battle._spawn_tower_node(cells[i], "tower", GameData.RECIPES.plasma.rune_types[i], 1)
	battle._selected_cell = cells[0]
	battle._refresh_ui()
	await get_tree().process_frame
	check(battle.craft_box.get_child_count() > 0 and not tracker.get_global_rect().intersects(battle.info_panel.get_global_rect()), "Selected tower actions stay below tracker")
	check(tracker.count.text == "3/3" and tracker.hint.text.contains("Готово"), "Tracker refreshes when ready")
	battle._apply_recipe_craft("plasma", cells, cells[0])
	check(not battle._stats_visual.compact, "Unpin restores full damage chart")
	check(battle._pinned_recipe.is_empty() and not battle._recipe_tracker.visible, "Craft clears the pin")
	battle.free()
	MatchState.reset_for_new_run()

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
		if key == "skeleton":
			check(not enemy.sprite.flip_h, "Skeleton faces right without mirroring")
			enemy.path_points = PackedVector2Array([Vector2(50, 300)])
			enemy._process(0.01)
			check(enemy.sprite.flip_h, "Skeleton mirrors when turning left")
			enemy.path_points = PackedVector2Array([Vector2(900, 300)])
			enemy._process(0.01)
			check(not enemy.sprite.flip_h, "Skeleton turns right again")
		else:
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
	MatchState.reset_for_new_run()
	var hint_placed := {Vector2i(1, 1): {"type": "tower", "rune": "Уруз", "level": 1}}
	var hint := GameData.get_recipe_hint("plasma", hint_placed, [{"type": "Совело", "level": 1}])
	check(hint.contains("Иса") or hint.contains("Совело"), "Recipe hint names a missing component")
	var ready_hint := GameData.get_recipe_hint("plasma", {
		Vector2i(1, 1): {"type": "tower", "rune": "Уруз", "level": 1},
		Vector2i(2, 1): {"type": "tower", "rune": "Совело", "level": 1},
		Vector2i(3, 1): {"type": "tower", "rune": "Иса", "level": 1}}, [])
	check(ready_hint == "Готово к сборке", "Recipe hint recognizes a complete field recipe")
	var battle := preload("res://scenes/battle/Battle.tscn").instantiate()
	add_child(battle)
	MatchState.tavern_hp = 73
	MatchState.max_tavern_hp = 100
	battle._selected_cell = Vector2i(-1, -1)
	battle._refresh_ui()
	check(battle.info_panel.visible and battle.tavern_hp_label.text.contains("73 / 100"), "Sidebar shows tavern health")
	for action: Button in [battle.start_btn, battle.speed_btn, battle._reroll_btn, battle._spell_btn, battle._bottle_btn, battle._bet_btn]:
		var glyph := action.icon as AtlasTexture
		check(glyph != null and glyph.region.end.x <= glyph.atlas.get_width(), "Battle action has a valid glyph")
	battle._pin_recipe("mjoelnir")
	battle.sidebar.show_page(1)
	battle._refresh_ui()
	check(not battle.info_panel.visible and battle._stats_visual.visible, "Damage tab survives HUD refresh")
	check(battle._recipe_tracker.visible and battle.tavern_hp_label.visible, "Damage tab keeps recipe and health")
	battle.sidebar.show_page(0)
	check(battle.info_panel.visible and not battle._stats_visual.visible and battle._recipe_tracker.visible, "Inspect tab keeps recipe")
	battle._pin_recipe("")
	check(battle.get_card_rect(0, 3).position.x < battle.get_card_rect(1, 3).position.x, "Gift cards use a shared centered layout")
	MatchState.tavern_hp = MatchState.max_tavern_hp
	check(not battle._gift_is_available("tavern_heal"), "Full tavern excludes a useless healing gift")
	MatchState.tavern_hp = 50
	MatchState.spawn_mark_duration = 120
	MatchState.desperation_damage_bonus = 0.4
	check(not battle._gift_is_available("loki_curse") and not battle._gift_is_available("berserker_rune"), "Active capped gifts are excluded")
	var hand_btn := battle.hand_box.get_child(0) as TowerVisual.RuneCard
	check(hand_btn != null and hand_btn.has_node("Level"), "Hand uses a rune card with level badge")
	MatchState.selected_rune_index = 0
	battle._refresh_ui()
	var selection := hand_btn._selection_tween
	battle._refresh_ui()
	check(battle.hand_box.get_child(0) == hand_btn, "HUD refresh preserves the rune card")
	check(selection != null and hand_btn._selection_tween == selection, "HUD refresh does not restart the rune pulse")
	MatchState.selected_rune_index = -1
	battle._refresh_ui()
	check(not selection.is_valid(), "Deselecting cancels the previous pulse")
	var rune_card := TowerVisual.create_rune_button("Иса", 5, true)
	check(rune_card.icon != null and rune_card.get_node("Level").text == "V", "Rune artwork and Roman level V")
	check(rune_card._material == TowerVisual.RuneCard.STONE, "High level alone keeps the stone frame")
	var relic := TowerVisual.RuneCard.new("Иса", 1, rune_card.icon, false, true)
	check(relic._material == TowerVisual.RuneCard.RELIC, "Special rune uses relic frame")
	relic.free()
	rune_card.free()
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
	var boosted_damage: Variant = MatchState.rune_stats["Уруз"]["levels"][1]["damage"]
	check(boosted_damage is int and absi(int(boosted_damage) - int(roundf(base_damage * 1.30))) <= 3, "Damage cards cap at 30% and keep damage an int")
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

func _test_run_journal() -> void:
	AudioManager.enabled = false
	MatchState.reset_for_new_run()
	var battle = preload("res://scenes/battle/Battle.tscn").instantiate()
	add_child(battle)
	var journal = battle._run_journal
	check(not journal.enabled, "Simulation logs stay out of player runs")
	journal.directory = "res://.godot/journal-tests"
	journal.enabled = true
	MatchState.wave_number = 11
	MatchState.damage_by_source["Иса"] = 20.0
	MatchState.total_damage = 20.0
	var plan: Dictionary = battle.get_next_wave_plan()
	check(journal.path.is_empty(), "Preview does not create a journal")
	battle._launch_wave_now()
	var path: String = journal.path
	check(FileAccess.file_exists(path), "Start is immediately persisted")
	if not FileAccess.file_exists(path):
		battle.free()
		MatchState.reset_for_new_run()
		return
	MatchState.active_weather = null
	var spawn := (Vector2(GameData.SPAWN_CELL) + Vector2(0.5, 0.5)) * GameData.CELL_SIZE
	battle._spawn_enemy("hel", spawn, -1)
	battle._wave_stats.duration_seconds = 3.0
	battle.enemies_layer.get_child(0).take_damage(10000000.0)
	MatchState.damage_by_source["Иса"] = 65.0
	MatchState.total_damage = 65.0
	battle._spawn_queue.clear()
	battle._on_wave_finished()
	MatchState.wave_number = 30
	MatchState.tavern_hp = 10
	battle._launch_wave_now()
	battle._wave_stats.spawned_count = 1
	battle._on_enemy_reached_tavern(null)
	check(battle.has_node("Results/RunLogs"), "Open journals from the results screen")
	battle.free()
	var lines := FileAccess.get_file_as_string(path).strip_edges().split("\n")
	check(lines.size() == 4, "One start and outcome per wave, including defeat")
	if lines.size() == 4:
		var start: Dictionary = JSON.parse_string(lines[0])
		var cleared: Dictionary = JSON.parse_string(lines[1])
		var late: Dictionary = JSON.parse_string(lines[2])
		var lost: Dictionary = JSON.parse_string(lines[3])
		check(start.wave == 12 and start.target_budget == plan.budget and start.queue == plan.queue, "Journal matches launched wave")
		check(is_equal_approx(start.boost_percent, (float(plan.budget) / plan.base_budget - 1.0) * 100.0), "Journal matches panel percentage")
		check(cleared.event == "cleared" and cleared.damage_by_source["Иса"] == 45 and cleared.damage == 45, "Damage delta per wave")
		check(cleared.bosses.size() == 1 and cleared.bosses[0].outcome == "killed" and cleared.bosses[0].lifetime_seconds == 3.0, "Boss lifetime recorded")
		check(cleared.peak_alive == 1 and cleared.max_depth < 0.001 and lost.max_depth == 1.0, "Depth and simultaneous enemies recorded")
		check(late.wave == 31 and late.adaptive and late.target_budget > 0 and late.has("boost_percent"), "Late waves journal their adaptive budget")
		check(lost.event == "defeat" and lost.hp_before_regen == 0 and lost.leaked_enemies == 1 and lost.tavern_damage == 10, "Fatal leak recorded once")
	MatchState.reset_for_new_run()

func _test_dominance() -> void:
	MatchState.reset_for_new_run()
	var battle = preload("res://scenes/battle/Battle.tscn").instantiate()
	add_child(battle)
	var model = battle._adaptive_balance
	var result := {"wave": 5, "max_tavern_hp": 100, "tavern_hp": 100, "tavern_damage": 0,
		"spawned_count": 20, "leaked_enemies": 0, "target_budget": 1000, "actual_wave_cost": 1000,
		"clear_time": 0.0, "mean_depth": 0.08, "max_depth": 0.2}
	model.record_wave(result)
	check(model.perfect_wins == 0, "Opening is protected through wave five")
	for wave in range(6, 21):
		result.wave = wave
		model.record_wave(result)
		if wave == 6:
			check(model.perfect_wins == 1 and model.feedback_factor > 1.0, "Sixth wave starts the streak")
		if wave == 10:
			check(is_equal_approx(model.history.back().step, 0.12), "Very shallow wins can add twelve percent")
		if wave == 15:
			check(model.budget_ceiling() == 2.2 and model.modifiers(16).hp == 1.125, "Ten dominant wins unlock half bonuses")
	check(model.budget_ceiling() == 2.6 and model.modifiers(21).hp == 1.25, "Fifteen dominant wins unlock full bonuses")
	check(model.rhythm_factor(21) == 1.0, "Shallow win cancels relief")
	MatchState.wave_number = 20
	battle._launch_wave_now()
	MatchState.active_weather = null
	var spawn := (Vector2(GameData.SPAWN_CELL) + Vector2(0.5, 0.5)) * GameData.CELL_SIZE
	for i in 20:
		battle._spawn_enemy("small_rat", spawn, -1)
	battle._spawn_enemy("hel", spawn, -1)
	check(battle._wave_stats.elite_count == 3 and battle.enemies_layer.get_child(6).is_elite, "Elite distribution")
	check(not battle.enemies_layer.get_child(20).is_elite and battle._wave_stats.eligible_count == 20, "Boss cannot be elite")
	result.wave = 21
	result.max_depth = 0.95
	model.record_wave(result)
	check(model.modifiers(22).hp == 1.0, "Near leak suspends modifiers")
	result.wave = 22
	result.leaked_enemies = 1
	model.record_wave(result)
	check(model.budget_ceiling() == 2.6 and model.modifiers(23).elite_share == 0.0 and model.perfect_wins == 0, "A leak preserves cap only")
	result.wave = 25
	model.record_wave(result)
	check(model.rhythm_factor(26) == 0.85, "Leak before relief eases the next wave")
	battle.free()
	MatchState.reset_for_new_run()

func _test_feedback() -> void:
	_test_dominance()
	var adaptive := preload("res://scripts/battle/AdaptiveBalanceController.gd").new()
	var result := {"wave": 1, "max_tavern_hp": 100, "tavern_hp": 100, "tavern_damage": 0,
		"spawned_count": 20, "leaked_enemies": 0, "target_budget": 1000,
		"actual_wave_cost": 1000, "clear_time": 25.0, "mean_depth": 0.25}
	adaptive.record_wave(result)
	check(adaptive.feedback_factor == 1.0, "Opening wins do not boost the next wave")
	check(adaptive.interval_factor(2) == 1.0, "Opening keeps normal spacing")
	check(adaptive.apply_to_budget(1000, 1000, 30) == 820 and adaptive.apply_to_budget(1000, 1000, 20) == 1000, "Only wave 30 gets the three-boss rhythm")
	check(adaptive.apply_to_budget(900, 1000, 30) == 750, "Boss rhythm respects the budget floor")
	check(adaptive.apply_to_budget(1000, 1000, 15) > 1000 and adaptive.apply_to_budget(1000, 1000, 16) < 1000, "Peak followed by relief")
	result.wave = 11
	result.clear_time = 0.0
	adaptive.record_wave(result)
	var first_step: float = adaptive.history.back().step
	check(is_equal_approx(first_step, 0.012), "First perfect clear gives up to 1.2 percent")
	adaptive.record_wave(result)
	check(first_step > 0 and adaptive.history.back().step > first_step, "Perfect streak accelerates")
	result.mean_depth = 0.85
	adaptive.record_wave(result)
	check(is_equal_approx(adaptive.history.back().step, -0.02), "Deep clear eases pressure")
	check(adaptive.interval_factor(12) == 1.0, "Deep clear keeps normal spacing")
	result.mean_depth = 0.25
	adaptive.record_wave(result)
	check(adaptive.streak == 4 and adaptive.apply_to_budget(2000, 1000, 20) == 1300, "Four wins keep normal boss cap")
	adaptive.record_wave(result)
	check(is_equal_approx(adaptive.history.back().step, 0.06), "Fifth win gives up to six percent")
	check(adaptive.apply_to_budget(2000, 1000, 20) == 1800, "Five wins unlock boss cap")
	check(adaptive.apply_to_budget(1000, 1000, 20) < 1300, "Unlock is not a forced boost")
	result.clear_time = 1.0
	for i in 30:
		adaptive.record_wave(result)
	check(adaptive.apply_to_budget(1150, 1000) == 1800, "Combined upper limit")
	result.tavern_hp = 80
	result.tavern_damage = 20
	result.leaked_enemies = 2
	adaptive.record_wave(result)
	check(adaptive.feedback_factor < 1.80 and adaptive.apply_to_budget(1150, 1000) == 1800, "Leak lowers pressure but keeps unlocked cap")
	check(adaptive.streak == 0, "Leaks break the streak")
	check(adaptive.interval_factor(12) == 1.0, "Leaks cancel faster spawns")
	var spacing := preload("res://scripts/battle/AdaptiveBalanceController.gd").new()
	var clean := result.duplicate()
	clean.merge({"wave": 11, "tavern_hp": 20, "tavern_damage": 0, "leaked_enemies": 0, "mean_depth": 0.1}, true)
	spacing.record_wave(clean)
	check(spacing.interval_factor(12) == 1.0, "Critical HP prevents compression even after a clean win")
	clean.tavern_hp = 100
	for i in 6:
		clean.wave += 1
		spacing.record_wave(clean)
	check(spacing.perfect_wins == 7 and spacing.streak == 5, "Panel counts victories beyond boost cap")
	check(spacing.interval_factor(18) < 1.0 and spacing.interval_factor(19) == 1.0, "Only the next wave uses depth")
	result.tavern_hp = 20
	result.tavern_damage = 80
	result.leaked_enemies = 8
	var previous := adaptive.feedback_factor
	adaptive.record_wave(result)
	check(is_equal_approx(adaptive.feedback_factor, previous * 0.92), "Critical recovery respects step limit")
	for i in 30:
		adaptive.record_wave(result)
	check(adaptive.apply_to_budget(900, 1000) == 750 and adaptive.history.size() == 8, "Combined floor and bounded history")
	check(adaptive.apply_to_budget(3000, 1000, 30) == 1800, "Boss keeps unlocked cap after repeated losses")

	MatchState.reset_for_new_run()
	var battle = preload("res://scenes/battle/Battle.tscn").instantiate()
	add_child(battle)
	MatchState.wave_number = 5
	MatchState.tavern_regen = 5
	battle._launch_wave_now()
	var spent := 0
	for key in battle._spawn_queue:
		spent += WavePowerModelAPI.enemy_cost(key, 6)
	battle._spawn_queue.clear()
	var spawn := (Vector2(GameData.SPAWN_CELL) + Vector2(0.5, 0.5)) * GameData.CELL_SIZE
	battle._spawn_enemy("small_rat", spawn, -1)
	var enemy: Enemy = battle.enemies_layer.get_child(0)
	check(battle._adaptive_balance.depth(enemy) < 0.001, "Spawn depth is zero")
	enemy.position = enemy.position.lerp(enemy.path_points[0], 0.5)
	var partial: float = battle._adaptive_balance.depth(enemy)
	check(partial > 0.0 and partial < 1.0, "Partial segment counts toward depth")
	enemy.take_damage(100000.0)
	battle._wave_stats.spawned_count += 2
	battle._on_enemy_reached_tavern(null)
	battle._on_enemy_reached_tavern(null)
	battle._on_wave_finished()
	var stats: Dictionary = battle._adaptive_balance.history.back()
	check(is_equal_approx(stats.mean_depth, (2.0 + partial) / 3.0), "Death records depth and leaks count as full path")
	check(stats.actual_wave_cost == spent and spent > 0, "Record launched threat")
	check(stats.tavern_damage == 20 and stats.tavern_hp + 5 == MatchState.tavern_hp, "Measure damage before healing")
	var plan: Dictionary = battle.get_next_wave_plan()
	check(plan.budget < plan.predicted_budget and plan == battle.get_next_wave_plan(), "Heavy wave reduces stable preview")
	battle._debug_override_wave.assign(["small_rat"])
	battle._launch_wave_now()
	battle._spawn_queue.clear()
	battle._on_wave_finished()
	check(battle._adaptive_balance.history.size() == 1, "Debug queue excluded")
	MatchState.wave_number = 9
	var boss: Dictionary = battle.get_next_wave_plan()
	check(boss.budget < boss.predicted_budget and boss.base_budget > 0, "First boss receives accumulated relief")
	MatchState.wave_number = 19
	check(battle._adaptive_balance.apply_to_budget(2000, 1000) == 1300, "New battle starts with normal cap")
	for wave in range(15, 20):
		battle._adaptive_balance.record_wave({"wave": wave, "max_tavern_hp": 100, "tavern_hp": 100,
			"tavern_damage": 0, "spawned_count": 10, "leaked_enemies": 0, "target_budget": 1000,
			"actual_wave_cost": 1000, "clear_time": 10.0, "mean_depth": 0.25})
	battle._adaptive_balance.feedback_factor = 1.6
	var key_event := InputEventKey.new()
	key_event.keycode = KEY_F8
	key_event.pressed = true
	battle._input(key_event)
	check(battle._balance_panel == null, "F8 is reserved for the editor")
	key_event.keycode = KEY_B
	var prepared: int = battle._prepared_wave
	battle._input(key_event)
	var panel = battle._balance_panel
	check(panel.visible and panel.total.text.contains("+60.0%"), "B shows final budget increase")
	check(battle._prepared_wave == prepared, "Debug preview never rolls a new queue")
	boss = battle.get_next_wave_plan()
	check(is_equal_approx(boss.interval_factor, 0.90), "Depth 25 percent accelerates the next boss")
	check(boss.budget > boss.base_budget * 1.3, "Full streak strengthens wave 20")
	for key in GameData.WAVE_CONFIG[20]:
		check(boss.queue.count(key) >= GameData.WAVE_CONFIG[20][key], "Boss roster preserved")
	battle._launch_wave_now()
	check(battle._spawn_queue == boss.queue and battle._adaptive_balance.streak == 5, "Boss launch preserves preview and streak")
	panel.refresh()
	check(is_equal_approx(battle._spawn_interval, boss.interval_factor) and panel.details.text.contains("Потрачено"), "Panel shows launched wave and preview interval")
	key_event.keycode = KEY_NONE
	key_event.physical_keycode = KEY_B
	battle._input(key_event)
	check(not panel.visible, "Physical B closes the panel across layouts")
	battle._spawn_queue.clear()
	battle._on_wave_finished()
	check(battle._adaptive_balance.history.back().wave == 20 and battle._adaptive_balance.streak == 5, "Perfect boss continues streak")
	battle.free()
	MatchState.reset_for_new_run()

func _test_waves() -> void:
	_test_feedback()
	check(WavePowerModelAPI.adaptive_budget(100, 50.0, 50.0) == 100, "Adaptive budget keeps reference power unchanged")
	check(WavePowerModelAPI.adaptive_budget(100, 1000.0, 50.0) == 115, "Adaptive budget caps the upper adjustment")
	check(WavePowerModelAPI.adaptive_budget(100, 1.0, 1000.0) == 90, "Adaptive budget caps the lower adjustment")
	var experiment := preload("res://tests/godot/EarlyWaveExperiment.gd")
	check(GameData.EARLY_WAVE_WEIGHT_BUDGETS.size() == experiment.BASE_BUDGETS.size(), "Early wave range matches budget10")
	for wave: int in experiment.BASE_BUDGETS:
		check(GameData.EARLY_WAVE_WEIGHT_BUDGETS.get(wave) == floori(experiment.BASE_BUDGETS[wave] * 1.1), "Approved budget for wave %d" % wave)
	for preset: String in experiment.PRESETS:
		for run_seed in range(100):
			for wave: int in experiment.BASE_BUDGETS:
				seed(run_seed)
				var trial: Array[String] = experiment.build(wave, SaveManager.get_unlocked_monsters_list(), preset)
				var cost := 0
				for key: String in trial:
					cost += int(GameData.VERSUS_MONSTER_COSTS[key])
				var cap := int(floor(int(experiment.BASE_BUDGETS[wave]) * (1.2 if preset == "budget20" else 1.1)))
				check(not trial.is_empty() and cost <= cap, "Experimental early wave respects total cap")
				if preset == "budget10":
					seed(run_seed)
					var production: Array[String] = WaveBuilder.build_wave_queue(wave, [], SaveManager.get_unlocked_monsters_list())
					var production_cost := 0
					for key: String in production:
						production_cost += int(GameData.VERSUS_MONSTER_COSTS[key])
					check(production_cost <= int(GameData.CAMPAIGN_WAVE_BUDGETS[wave]), "Production wave stays within campaign budget")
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
			if GameData.CAMPAIGN_WAVE_BUDGETS.has(wave):
				for key: String in expected_counts:
					if key in GameData.boss_types:
						check(int(actual_counts.get(key, 0)) == int(expected_counts[key]), "Campaign wave %d preserves boss count for %s" % [wave, key])
					else:
						check(int(actual_counts.get(key, 0)) >= int(expected_counts[key]), "Campaign wave %d preserves regular minimum for %s" % [wave, key])
			else:
				check(actual_counts == expected_counts, "Campaign wave %d preserves configured enemy counts" % wave)
	for run_seed in range(100):
		for wave: int in GameData.EARLY_WAVE_WEIGHT_BUDGETS:
			seed(run_seed)
			var early := WaveBuilder.build_wave_queue(wave)
			var cost := 0
			for enemy: String in early:
				cost += int(GameData.VERSUS_MONSTER_COSTS[enemy])
			check(not early.is_empty() and cost <= int(GameData.CAMPAIGN_WAVE_BUDGETS[wave]), "Early wave stays within campaign budget including companions")
			for leader: String in GameData.ENEMY_COMPANION_RULES:
				if leader in early:
					for companion: String in GameData.ENEMY_COMPANION_RULES[leader]:
						check(companion in early, "Early leader has its companion")
	for wave in [1, 2, 3]:
		seed(42 + wave)
		for enemy: String in WaveBuilder.build_wave_queue(wave):
			check(float(GameData.enemy_types[enemy].get("hp", 30)) <= 50.0, "Opening wave %d keeps enemies at or below 50 HP" % wave)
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
		if GameData.CAMPAIGN_WAVE_BUDGETS.has(wave):
			check(WaveBuilder.build_wave_queue(wave, [], ["small_rat"]).size() >= expected, "Wave %d uses its tuned progression stage" % wave)
		else:
			check(WaveBuilder.build_wave_queue(wave, [], ["small_rat"]).size() == expected, "Wave %d uses its progression stage" % wave)
	var endless_bosses := 0
	for enemy: String in WaveBuilder.build_wave_queue(50, [], ["small_rat"]):
		if enemy in GameData.boss_types:
			endless_bosses += 1
	check(endless_bosses == 2, "Wave fifty has two endless bosses")
	var restricted := WaveBuilder.build_wave_queue(9, [], ["nix"])
	check(restricted.is_empty(), "Restricted pool cannot inject a forbidden companion")
	var custom := WaveBuilder.build_wave_queue(12, ["wolf", "troll"])
	check(not custom.is_empty(), "Custom/Versus horde keeps a regular wave")
	for key: String in custom:
		check(key in ["wolf", "troll"], "Custom/Versus horde keeps the allowed pool")

func _test_campaign_power() -> void:
	NetworkManager.is_mp = false
	MatchState.difficulty = "normal"
	MatchState.reset_for_new_run()
	check(GameData.POWER_7S.size() == GameData.WAVE_LOAD.size(), "Every reference has a load")
	check(WavePowerModelAPI.adaptive_budget(1000, 150, 100) == 1107, "Power adaptation uses a fourth root")
	check(is_equal_approx(WavePowerModelAPI.hp_scale(17), pow(1.17,9) * pow(1.21,2)), "Preserve HP through anchor")
	check(WavePowerModelAPI.hp_scale(30) < 15.0, "Late HP follows achievable tower growth")
	check(GameData.POWER_7S.size() == GameData.MAX_WAVES + 1, "Power profile covers the entire campaign")
	for wave in range(31, GameData.MAX_WAVES + 1):
		var growth := WavePowerModelAPI.hp_scale(wave) / WavePowerModelAPI.hp_scale(wave - 1)
		check(growth >= 1.0 and growth <= 1.051, "Smooth late campaign HP at wave %d" % wave)
	NetworkManager.is_mp = true
	check(is_equal_approx(WavePowerModelAPI.hp_scale(30), pow(1.17,9) * pow(1.21,15)), "Multiplayer retains original HP")
	NetworkManager.is_mp = false
	check(WavePowerModelAPI.enemy_cost("troll", 1) > 150 * 0.8, "Armor increases threat")
	check(WavePowerModelAPI.enemy_cost("big_rat", 1) == 176 + 3 * WavePowerModelAPI.enemy_cost("small_rat", 1), "Spawned rats count toward threat")
	check(WavePowerModelAPI.enemy_cost("wolf", 4) > WavePowerModelAPI.enemy_cost("wolf", 3) * 1.1, "Dodge only counts after unlock")
	check(RuneManager.get_recipe_cells("plasma", {}).is_empty(), "Missing ingredients yield a typed empty list")
	var rng := RandomNumberGenerator.new()
	rng.seed = 923
	var allowed := SaveManager.get_unlocked_monsters_list()
	check(WaveBuilder.campaign_queue(9, ["nix"], 1000, {}, rng).is_empty(), "Campaign respects locked companions")
	for wave in range(1, GameData.MAX_WAVES + 1):
		var reference := float(GameData.POWER_7S[wave])
		var base := roundi(reference * GameData.WAVE_LOAD[wave])
		for power in [0.0, reference * 0.1, reference, reference * 3.0]:
			var previous := WavePowerModelAPI.adaptive_budget(base, power, reference)
			check(WavePowerModelAPI.budget(wave, power) == roundi(previous * 1.10), "Campaign wave %d gains 10%% after adaptation" % wave)
		var fixed: Dictionary = GameData.WAVE_CONFIG.get(wave, {})
		for weather: Dictionary in [{}, GameData.WEATHER_EVENTS.shadow_split, GameData.WEATHER_EVENTS.blood_moon]:
			for power in [reference * 0.1, reference, reference * 3.0]:
				var budget := WavePowerModelAPI.budget(wave, power)
				var queue := WaveBuilder.campaign_queue(wave, allowed, budget, weather, rng)
				var factor := WavePowerModelAPI.fixed_hp_factor(wave, budget, weather)
				check(not queue.is_empty(), "Campaign queue exists at wave %d" % wave)
				var spent := 0
				for key in queue:
					spent += WavePowerModelAPI.enemy_cost(key, wave, weather)
					for companion in GameData.ENEMY_COMPANION_RULES.get(key, []):
						check(companion in queue, "Campaign includes mandatory companions")
				check(roundi(spent * factor) <= budget, "Campaign charges bosses and escorts at wave %d" % wave)
				for key in fixed:
					check(queue.count(key) >= fixed[key], "Fixed campaign roster is preserved")
					if key in GameData.boss_types:
						check(queue.count(key) == fixed[key], "Boss count cannot grow")
	var tower := preload("res://scenes/entities/Tower.tscn").instantiate() as Tower
	add_child(tower)
	tower.setup_rune(Vector2i.ZERO, "Уруз", 1)
	var towers := {Vector2i.ZERO: tower}
	check(is_equal_approx(WavePowerModelAPI.estimate_towers_damage_7s(towers), 77.0), "Expected critical damage in seven seconds")
	var far := PackedVector2Array([Vector2(10000, 10000)])
	check(WavePowerModelAPI.estimate_towers_damage_7s(towers, far) == 0.0, "Towers outside route do not count")
	tower.setup_recipe(Vector2i.ZERO, "stonebreaker")
	var crowd := WavePowerModelAPI.estimate_towers_damage_7s(towers)
	check(crowd > WavePowerModelAPI.estimate_towers_damage_7s(towers, PackedVector2Array(), true), "Boss waves favor single-target damage")
	tower.free()

func _test_wave_preview() -> void:
	NetworkManager.is_mp = false
	AudioManager.enabled = false
	SaveManager.data = SaveManager.make_empty_save()
	for wave in [6, 10, 20, 21, 30, 31, 35, 39, 40]:
		MatchState.reset_for_new_run()
		var battle = preload("res://scenes/battle/Battle.tscn").instantiate()
		add_child(battle)
		MatchState.wave_number = wave - 1
		var plan: Dictionary = battle.get_next_wave_plan()
		check(plan.wave == wave, "Preview uses requested wave")
		if wave > 30:
			check(plan.base_budget > 0 and plan.budget > 0, "Adaptive late preview")
		if wave == 40:
			check(plan.queue.count("hel") == 2 and plan.queue.count("dragon") == 2 and plan.queue.count("aegir") == 1, "Final roster has five bosses")
			check("nix" in plan.queue and "fossegrim" in plan.queue, "Aegir has both companions in final preview")
			check(battle._get_adaptive_wave_budget(41) == -1, "No campaign adaptation past the final wave")
		if wave == 21:
			battle._try_place_wall(Vector2i(9,5))
			MatchState.hand_runes[0] = {"type":"Уруз", "level":1}
			MatchState.selected_rune_index = 0
			battle._on_field_left_click(Vector2i(9,5))
			var revised: Dictionary = battle.get_next_wave_plan()
			check(revised.weather == plan.weather and revised.budget < plan.budget, "Placement updates power without rerolling weather")
			plan = revised
		if wave == 30:
			battle._debug_forced_weather = "shadow_split"
			plan = battle.get_next_wave_plan()
			check(plan.hp_factor > 0.0 and plan.hp_factor < 1.0, "Shadow boss roster scales to budget")
		var original: Array = plan.queue.duplicate()
		plan.queue.clear()
		check(battle.get_next_wave_plan().queue == original, "Preview returns an isolated queue copy")
		battle._toggle_recipe_book()
		battle._toggle_recipe_book()
		check(battle.get_next_wave_plan().queue == original, "Recipe book preserves wave %d preview" % wave)
		battle._launch_wave_now()
		check(battle._spawn_queue == original, "Wave %d launches exact preview order" % wave)
		check(MatchState.active_weather == plan.weather, "Wave %d launches preview weather" % wave)
		check(is_equal_approx(battle._wave_hp_factor, plan.hp_factor), "Launch uses preview HP factor")
		if wave == 30:
			battle._spawn_enemy("hel", Vector2(192.5, 38.5), -1)
			var boss := battle.enemies_layer.get_child(0) as Enemy
			var scaled := roundf(float(GameData.enemy_types.hel.hp) * WavePowerModelAPI.hp_scale(wave) * float(plan.hp_factor))
			check(boss.max_hp == roundf(scaled * 0.5), "Spawned boss applies budget factor and weather once")
		battle.free()
	MatchState.reset_for_new_run()

func _test_combat() -> void:
	MatchState.reset_for_new_run()
	var scene := load("res://scenes/entities/Enemy.tscn") as PackedScene
	var wave_six := scene.instantiate() as Enemy
	add_child(wave_six)
	wave_six.setup("draugr", 6, Vector2(192.5, 38.5), -1)
	var wave_seven := scene.instantiate() as Enemy
	add_child(wave_seven)
	wave_seven.setup("draugr", 7, Vector2(192.5, 38.5), -1)
	var expected_speed_ratio := (1.0 + 5.0 * 0.012 + 1.0 * 0.018) * GameData.POST_WAVE_6_ENEMY_SPEED_MULT / (1.0 + 5.0 * 0.012)
	check(is_equal_approx(wave_seven.base_speed / wave_six.base_speed, expected_speed_ratio), "Wave seven applies the 10% enemy speed increase")
	wave_six.queue_free()
	wave_seven.queue_free()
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
