extends Node

func _ready() -> void:
	if not "--test" in OS.get_cmdline_user_args():
		get_tree().quit(2)
		return
	seed(42)
	MatchState.reset_for_new_run()
	AudioManager.enabled = false
	var battle = preload("res://scenes/battle/Battle.tscn").instantiate()
	add_child(battle)
	await capture("empty")
	# Контрольная компоновка руки: десять карт должны ужаться до 75 px,
	# сохранить TowerVisual и показать уровень в правом верхнем углу.
	var hand_types := ["Уруз", "Иса", "Эйваз", "Совело", "Альгиз"]
	var hand10: Array[Dictionary] = []
	for i in range(10):
		hand10.append({"type": hand_types[i % hand_types.size()], "level": (i % 5) + 1})
	MatchState.hand_runes = hand10
	battle._refresh_ui()
	await capture("hand10")
	# Восемь длинных названий проверяют обрезку строк и цветовую шкалу.
	MatchState.damage_by_source = {
		"Уруз": 120.0, "Иса": 90.0, "Эйваз": 75.0, "Совело": 61.0,
		"Альгиз": 54.0, "Сумерки Свартальфа": 48.0,
		"Ледяной молот": 31.0, "Охота Фенрира": 17.0
	}
	MatchState.total_damage = 496.0
	battle._refresh_ui()
	await capture("stats8")
	battle.net_apply_wall(Vector2i(6, 6))
	for c in [Vector2i(4, 5), Vector2i(6, 5), Vector2i(8, 5)]:
		battle.net_apply_wall(c)
		battle.net_apply_tower(c, "Совело", 1)
	battle._on_field_left_click(Vector2i(6, 5))
	await capture("selection")
	var recipe = battle.craft_box.get_child(1)
	var recipe_hover: Vector2 = recipe.get_global_transform_with_canvas() * (recipe.size * 0.5)
	get_viewport().warp_mouse(recipe_hover)
	await get_tree().create_timer(0.15).timeout
	await capture("recipe")
	get_viewport().warp_mouse(Vector2(20, 20))
	battle.net_apply_merge(Vector2i(6, 5), Vector2i(4, 5))
	MatchState.damage_tavern(50)
	await capture("merge")
	MatchState.tavern_hp = MatchState.max_tavern_hp
	await capture("healed")
	# UI-only acceptance frames: these mutate the temporary MatchState run,
	# never SaveManager or network state.
	MatchState.reroll_used = true
	battle._refresh_ui()
	await capture("reroll_used")
	MatchState.difficulty = "endless_ragnarok"
	MatchState.wave_number = 12
	battle._refresh_ui()
	await capture("endless")
	MatchState.difficulty = "normal"
	MatchState.wave_number = GameData.MAX_WAVES + 1
	battle._refresh_ui()
	await capture("endless-overflow")
	# A second network peer is intentionally not started in headless preview.
	# Paint the ready state on the existing controller for a deterministic frame.
	battle._mp.local_ready = true
	battle._mp.peer_ready = true
	battle.start_btn.text = "Готов ✓"
	await capture("coop_ready")
	for speed_step in range(4):
		battle._on_speed_pressed()
		await capture("speed-%d" % speed_step)
	# Проверка координат в реальном viewport: наведение переводится через
	# canvas transform, а масштаб сцены не подменяет масштаб окна.
	var hover_screen: Vector2 = battle.get_global_transform_with_canvas() * Vector2(850, 500)
	get_viewport().warp_mouse(hover_screen)
	await get_tree().process_frame
	await capture("scaled-hover")
	get_tree().quit()

func capture(label: String) -> void:
	await get_tree().create_timer(1.2).timeout
	await RenderingServer.frame_post_draw
	var frame := get_viewport().get_texture().get_image()
	var file := "res://.godot/%s-%dx%d.png" % [label, frame.get_width(), frame.get_height()]
	var result := frame.save_png(file)
	print(file, " ", result)
	if result != OK:
		get_tree().quit(1)
