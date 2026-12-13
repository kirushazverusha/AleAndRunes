extends Node

const BATTLE_SCENE := preload("res://scenes/battle/Battle.tscn")
var failures: Array[String] = []

func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	if not OS.get_cmdline_user_args().has("--test"):
		_fail("Section7Preview requires --test")
		_finish()
		return
	SaveManager.data = SaveManager.make_empty_save()
	MatchState.reset_for_new_run()
	AudioManager.enabled = false
	var args := OS.get_cmdline_user_args()
	if "--benchmark" in args:
		await _benchmark()
		_finish()
		return
	if "--loopback-host" in args or "--loopback-client" in args:
		await _loopback("--loopback-host" in args)
		_finish()
		return
	var battle := BATTLE_SCENE.instantiate()
	add_child(battle)
	await get_tree().process_frame
	battle._selected_cell = Vector2i(-1, -1)
	battle._update_info_panel()
	if not battle.info_panel.visible or not battle.info_label.text.contains("Здоровье"):
		_fail("empty-selection health panel missing")
	await _capture("section7-empty-selection")
	battle.net_apply_wall(Vector2i(5, 5))
	battle.net_apply_tower(Vector2i(5, 5), "Уруз", 1)
	battle._selected_cell = Vector2i(5, 5)
	battle._update_info_panel()
	if not battle.info_panel.visible or not battle.delete_btn.visible:
		_fail("selected-object properties missing")
	await _capture("section7-selected-object")
	var original_hand := MatchState.hand_runes.duplicate()
	MatchState.hand_runes.clear()
	for i in 10:
		MatchState.hand_runes.append({"type": GameData.RUNES_CONFIG.keys()[i % 6], "level": i % 5 + 1})
	MatchState.selected_rune_index = 5
	MatchState.damage_by_source = {"Сумерки Свартальфа": 12345678, "Ледяной молот": 987654, "Уруз": 56789}
	battle._refresh_ui()
	await _capture("section7-hand10")
	for btn in battle.hand_box.get_children():
		var rune := MatchState.hand_runes[btn.get_index()]
		if btn.get_global_rect().end.y > battle._reroll_btn.get_global_rect().position.y or TowerVisual.icon_for_rune(str(rune.type), int(rune.level)) == null:
			_fail("missing or overflowing rune art")
	MatchState.hand_runes = original_hand
	MatchState.selected_rune_index = -1
	MatchState.damage_by_source.clear()
	for x in [6, 7, 8]:
		battle.net_apply_tower(Vector2i(x, 5), "Уруз", 1)
	battle.net_apply_tower(Vector2i(9, 5), "Иса", 1)
	battle.net_apply_tower(Vector2i(10, 5), "Совело", 1)
	battle.net_apply_tower(Vector2i(11, 5), "Эйваз", 1)
	battle._refresh_ui()
	await _capture("section7-crafting")
	if not battle.info_panel.get_global_rect().encloses(battle.delete_btn.get_global_rect()) or battle.info_panel.get_global_rect().end.y > 1080:
		_fail("craft controls outside panel")
	battle._toggle_recipe_book()
	await _capture("section7-recipes")
	var scroll: ScrollContainer = battle._recipe_book_panel.find_children("*", "ScrollContainer", true, false)[0]
	scroll.scroll_vertical = 9999
	await _capture("section7-recipes-end")
	await _escape()
	var col := 4
	for key in TowerVisual.RECIPE_REGIONS:
		var cell := Vector2i(col, 8)
		MatchState.placed_runes[cell] = {"type": "recipe_tower", "recipe": key, "level": 0}
		battle._spawn_tower_node(cell, "recipe_tower", key, 0)
		if battle._tower_nodes[cell].fallback_visual:
			_fail("missing recipe art: " + key)
		col += 2
	battle._spawn_enemy("small_rat", Vector2(400, 270), 0)
	battle._spawn_enemy("big_rat", Vector2(570, 270), 0)
	battle._selected_cell = Vector2i(12, 8)
	battle._refresh_ui()
	await _capture("section7-new-art")
	battle.net_apply_tower(Vector2i(13, 5), "Альгиз", 5)
	battle._selected_cell = Vector2i(13, 5)
	battle._refresh_ui()
	await _capture("section7-aura")
	if not battle.info_label.text.contains("+30%") or battle.info_label.text.contains("Атак в секунду"):
		_fail("incorrect aura statistics")
	battle._show_god_cards_popup([
		["damage_boost", "Ярость Уруза", "+5% урона всем башням", false],
		["odin_eye", "Око Одина", "Режим «Сильнейший» даёт +25% урона", true],
		["thunder_hammer", "Молот Громовержца", "+0.5 к радиусу взрыва", true],
	])
	if battle.get_node_or_null("GodCardsOverlay") == null:
		_fail("gift overlay missing")
	await _capture("section7-gifts")
	var cards := battle.get_node("GodCardsOverlay").find_children("*", "Button", false, false)
	if cards.size() != 3:
		_fail("missing gift cards")
	for index in cards.size():
		if cards[index].get_rect() != battle.get_card_rect(index, 3):
			_fail("gift card bounds mismatch")
	await _click(cards[0])
	await get_tree().process_frame
	if battle.get_node_or_null("GodCardsOverlay") != null:
		_fail("gift click did not close overlay")
	battle._open_pause_menu()
	if battle.get_node_or_null("PauseOverlay") == null:
		_fail("pause overlay missing")
	await _capture("section7-pause")
	var pause := battle.get_node("PauseOverlay")
	await _click(_button(pause, "Настройки"))
	await _capture("section7-pause-settings")
	await _escape()
	if not get_tree().paused or not is_instance_valid(pause):
		_fail("settings must return to pause")
	await _escape()
	await get_tree().process_frame
	if battle.get_node_or_null("PauseOverlay") != null or get_tree().paused:
		_fail("pause Escape did not resume")
	battle._open_wave_builder()
	await get_tree().process_frame
	var wave_btns: Array[Node] = battle._wave_builder_panel.find_children("*", "Button", true, false)
	var first_wave_btn := wave_btns[0] as Button
	if first_wave_btn == null or first_wave_btn.icon == null:
		_fail("wave builder monster button missing icon")
	await _click(first_wave_btn)
	await _capture("section7-wave")
	await _escape()
	for mode in ["victory", "defeat", "client", "legacy"]:
		if mode != "victory":
			MatchState.reset_for_new_run()
			battle = BATTLE_SCENE.instantiate()
			add_child(battle)
			await get_tree().process_frame
		MatchState.wave_number = 9
		MatchState.completed_waves = 8
		MatchState.damage_by_source = {"Иса": 300, "Уруз": 420, "Альгиз": 280, "Совело": 27}
		MatchState.total_damage = 1027
		var silver := int(SaveManager.data.silver)
		var client: bool = mode in ["client", "legacy"]
		if client:
			NetworkManager.is_mp = true
			NetworkManager.is_host = false
			NetworkManager.mp_mode = "coop"
			var cmd := {"act": "coop_game_over", "won": false, "completed": 8, "wave": 9, "damage": 1027}
			if mode == "client":
				cmd.top_sources = [{"name": "Уруз", "damage": 420}, {"name": "Иса", "damage": 300}, {"name": "Альгиз", "damage": 280}]
			battle._mp.handle_command(cmd)
			NetworkManager.is_mp = false
		else:
			battle._on_game_over(mode == "victory")
		var summary: String = battle.get_node("Results/Summary").text
		if not summary.contains("Пройдено волн: 8") or summary.contains("Совело"):
			_fail("completed waves or ranking incorrect")
		if client and (summary.contains("серебра") or int(SaveManager.data.silver) != silver):
			_fail("host silver leaked")
		if not client and not summary.contains("+%d" % (int(SaveManager.data.silver) - silver)):
			_fail("incorrect reward")
		if summary.contains("Альгиз") != (mode != "legacy"):
			_fail("optional top_sources")
		await _capture("section7-" + mode)
		battle.queue_free()
		await get_tree().process_frame

	var menu := preload("res://scenes/main_menu/MainMenu.tscn").instantiate()
	add_child(menu)
	await _capture("section7-main")
	var old_mode := MatchState.difficulty
	await _click(menu._diff_lbl.get_parent().get_child(0))
	await _capture("section7-endless")
	if menu._menu_card.size.x > 440:
		_fail("difficulty label expands menu")
	await _click(menu._diff_lbl.get_parent().get_child(2))
	await _click(menu._diff_lbl.get_parent().get_child(2))
	await _click(menu._diff_lbl.get_parent().get_child(0))
	if MatchState.difficulty != old_mode:
		_fail("difficulty arrows")
	var original_patron := MatchState.patron_god
	await _hover(menu._patron_buttons["thor"])
	if not menu._patron_preview.text.contains("Тор") or MatchState.patron_god != original_patron:
		_fail("hover must preview without selecting")
	await _click(menu._patron_buttons["thor"])
	if MatchState.patron_god != "thor" or not menu._patron_buttons["thor"].tooltip_text.contains("Штраф"):
		_fail("patron selection")
	await _capture("section7-patron")
	SaveManager.data.settings.resolution = GameData.RESOLUTIONS.size() - 1
	await _click(_button(menu, "Настройки"))
	var settings := menu.get_node("Settings")
	await _click(settings.picker)
	await _capture("section7-resolution")
	if settings.choices.size.y != 6 * settings.ROW_H or settings.choices.scroll_vertical + settings.choices.size.y < settings.rows.size.y:
		_fail("resolution list did not show last selection")
	await _escape()
	if not is_instance_valid(settings) or settings.choices.visible:
		_fail("first Escape should close list")
	await _escape()
	if menu.has_node("Settings"):
		_fail("second Escape should close settings")

	SaveManager.data.silver = 13
	await _click(_button(menu, "Лавка"))
	await _capture("section7-shop")
	SaveManager.data.silver = 5000
	menu._open_shop()
	await get_tree().process_frame
	await get_tree().process_frame
	var price := SaveManager.get_upgrade_price(GameData.UPGRADES.keys()[0])
	await _click(_button(menu, "Купить (%d)" % price))
	await _capture("section7-bought")
	if int(SaveManager.data.silver) != 5000 - price:
		_fail("purchase price")
	await _escape()
	await _click(_button(menu, "Бестиарий"))
	await _capture("section7-book")
	await _click(menu._index.get_child(2))
	await _capture("section7-rat")
	var pinned: String = menu._entry_text.text
	menu._index.get_parent().scroll_vertical = 160
	await _hover(menu._index.get_child(6))
	if menu._bestiary_pinned_key.is_empty() or menu._entry_text.text != pinned:
		_fail("pinned entry lost")
	await _escape()
	if not menu._sub_screen.visible or not menu._bestiary_pinned_key.is_empty():
		_fail("first Escape must unpin")
	menu._open_bestiary("towers")
	if not menu._rune_lvl_bar.visible or not menu._entry_text.text.contains("Ур. 1"):
		_fail("bestiary rune level selector missing")
	await _click(menu._rune_lvl_bar.get_child(2))
	if not menu._entry_text.text.contains("Ур. 2"):
		_fail("bestiary rune level arrow did not switch stats")
	await _capture("section7-runes")
	for row in menu._index.get_children():
		if row is Button:
			row.mouse_entered.emit()
			if menu._entry_icon.texture == null:
				_fail("missing illustration: " + row.text)
			if row.text.contains("Альгиз"):
				await _capture("section7-algiz")
			if row.text.contains("Рагнарёк"):
				await _capture("section7-ragnarok")
				if not menu._entry_text.text.contains("Уруз ур. 5"):
					_fail("missing recipe level")
	menu._open_bestiary("gods")
	await _capture("section7-gods")
	if not menu._entry_icon.visible or menu._entry_icon.texture == null:
		_fail("missing patron illustration")
	await _escape()
	await _click(_button(menu, "Достижения"))
	await _capture("section7-achievements")
	if menu._modal_content.find_children("*", "ProgressBar", true, false).size() != GameData.ACHIEVEMENTS.size():
		_fail("missing achievement progress")
	await _escape()
	await _click(_button(menu, "Мультиплеер (2 игрока)"))
	await _capture("section7-lobby")
	await _click(_button(menu, "Список лобби (LAN/VPN)"))
	await _click(_button(menu, "Подключиться по IP"))
	if NetworkManager._udp_server.is_listening():
		_fail("discovery still active outside list")
	await _capture("section7-direct")
	await _click(_button(menu, "Список лобби (LAN/VPN)"))
	await _escape()
	if NetworkManager._udp_server.is_listening():
		_fail("discovery still active after Escape")
	if menu._sub_screen.visible:
		_fail("menu Escape did not return to main screen")
	menu.queue_free()
	_finish()

# Use a windowed renderer without --fixed-fps. Measure elapsed time between frames.
func _benchmark() -> void:
	for layout in ["empty", "wave", "dense"]:
		seed(42)
		MatchState.reset_for_new_run()
		var battle := BATTLE_SCENE.instantiate()
		add_child(battle)
		if layout != "empty":
			var runes := ["Уруз", "Иса", "Альгиз", "Совело"]
			for i in (16 if layout == "dense" else 4):
				battle.net_apply_tower(Vector2i(3 + i % 4, 1 + i / 4 * 2), runes[i % 4], 2)
			battle._launch_wave_now()
			battle._spawn_queue.clear()
			for i in 200:
				battle._spawn_queue.append("small_rat")
			battle._spawn_interval = 0.6
			MatchState.max_tavern_hp = 10000
			MatchState.tavern_hp = 10000
		await get_tree().create_timer(3.0).timeout
		var samples := PackedFloat64Array()
		var start := Time.get_ticks_usec()
		var last := start
		while last - start < 30000000:
			await get_tree().process_frame
			var now := Time.get_ticks_usec()
			samples.append((now - last) / 1000.0)
			last = now
		samples.sort()
		print("%s n=%d median=%.2f ms p95=%.2f ms" % [layout, samples.size(), samples[samples.size() / 2], samples[int(samples.size() * 0.95)]])
		if layout != "empty":
			if not MatchState.wave_in_progress:
				_fail("wave ended before benchmark finished")
			await _capture("section7-" + layout + "-x1")
			battle._on_speed_pressed()
			await get_tree().create_timer(12.0).timeout
			await _capture("section7-" + layout + "-x2")
		battle.queue_free()
		await get_tree().process_frame

# Launch two headless instances with -- --test --loopback-host and --loopback-client.
func _loopback(host: bool) -> void:
	# LAN discovery is unnecessary for a direct, local connection.
	NetworkManager.set_process(false)
	var peer := ENetMultiplayerPeer.new()
	peer.set_bind_ip("127.0.0.1")
	var err := peer.create_server(49867, 1) if host else peer.create_client("127.0.0.1", 49867)
	if err != OK:
		_fail("loopback connection failed: %s" % err)
		return
	multiplayer.multiplayer_peer = peer
	NetworkManager.is_host = host
	NetworkManager.mp_mode = "coop"
	var deadline := Time.get_ticks_msec() + 10000
	while not NetworkManager.peer_connected and Time.get_ticks_msec() < deadline:
		await get_tree().process_frame
	if not NetworkManager.peer_connected:
		_fail("loopback timeout")
		return
	NetworkManager.is_mp = true
	var battle := BATTLE_SCENE.instantiate()
	add_child(battle)
	var before := int(SaveManager.data.silver)
	if host:
		await get_tree().create_timer(0.5).timeout
		MatchState.completed_waves = 11
		MatchState.wave_number = 12
		MatchState.damage_by_source = {"Иса": 12, "Уруз": 70, "Альгиз": 19, "Совело": 3}
		MatchState.total_damage = 104
		battle._on_game_over(false)
		await get_tree().create_timer(0.5).timeout
	else:
		while not battle.has_node("Results") and Time.get_ticks_msec() < deadline:
			await get_tree().process_frame
	if not battle.has_node("Results"):
		_fail("no final snapshot")
	else:
		var result: String = battle.get_node("Results/Summary").text
		print(result)
		if not result.contains("Пройдено волн: 11") or not result.contains("Иса") or result.contains("Совело"):
			_fail("incorrect network leaders or waves")
		if result.contains("серебра") != host or (int(SaveManager.data.silver) > before) != host:
			_fail("network reward ownership")
	battle.queue_free()
	NetworkManager.disconnect_net()

func _button(root: Node, title: String) -> Button:
	for btn in root.find_children("*", "Button", true, false):
		if btn.text == title and btn.is_visible_in_tree():
			return btn
	_fail("missing button " + title)
	return null

func _hover(control: Control) -> void:
	var motion := InputEventMouseMotion.new()
	motion.position = control.get_global_rect().get_center()
	get_viewport().push_input(motion, true)
	await get_tree().process_frame

func _click(control: Control) -> void:
	await _hover(control)
	for pressed in [true, false]:
		var click := InputEventMouseButton.new()
		click.button_index = MOUSE_BUTTON_LEFT
		click.position = control.get_global_rect().get_center()
		click.pressed = pressed
		get_viewport().push_input(click, true)
	await get_tree().process_frame
	await get_tree().process_frame

func _escape() -> void:
	get_viewport().push_input(_escape_event(), true)
	await get_tree().process_frame
	await get_tree().process_frame

func _capture(tag: String) -> void:
	for frame in 18:
		await get_tree().process_frame
	if DisplayServer.get_name() == "headless":
		return
	await RenderingServer.frame_post_draw
	var image := get_viewport().get_texture().get_image()
	if image.save_png("res://.godot/%s-%dx%d.png" % [tag, image.get_width(), image.get_height()]) != OK:
		_fail("capture failed: %s" % tag)

func _fail(message: String) -> void:
	failures.append(message)
	push_error(message)

func _finish() -> void:
	if failures.is_empty():
		print("Section7Preview: PASS; FINAL_MARKER=SECTION7_PREVIEW_DONE")
		get_tree().quit(0)
	else:
		print("Section7Preview: FAILURES=%s" % str(failures))
		get_tree().quit(1)

func _escape_event() -> InputEventKey:
	var event := InputEventKey.new()
	event.keycode = KEY_ESCAPE
	event.pressed = true
	return event
