class_name BattleOverlays
extends RefCounted


static func open_recipe_book(parent: Control, placed_runes: Dictionary, hand_runes: Array[Dictionary]) -> Panel:
	var overlay := Panel.new()
	overlay.name = "RecipeBookOverlay"
	overlay.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	UiTheme.style_panel(overlay, Color(0.04, 0.07, 0.11, 0.94), Color.TRANSPARENT, 0)
	parent.add_child(overlay)

	var title := Label.new()
	title.text = "КНИГА РУН И РЕЦЕПТОВ"
	title.position = Vector2(0, 30)
	title.size = Vector2(1920, 46)
	title.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	title.add_theme_font_size_override("font_size", 32)
	title.modulate = Color("#dab770")
	overlay.add_child(title)

	var scroll := ScrollContainer.new()
	scroll.position = Vector2(260, 95)
	scroll.size = Vector2(1400, 880)
	scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	overlay.add_child(scroll)

	var vbox := VBoxContainer.new()
	vbox.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	vbox.add_theme_constant_override("separation", 10)
	scroll.add_child(vbox)

	for rkey: String in GameData.RECIPES.keys():
		# Карточка показывает текущие значения забега (карты и покровитель
		# уже применены к MatchState.recipe_stats), а не исходный справочник.
		var rec: Dictionary = MatchState.recipe_stats.get(rkey, GameData.RECIPES[rkey])
		var unlocked: bool = SaveManager.is_recipe_unlocked(rkey)
		var can_build: bool = unlocked and not RuneManager.get_recipe_cells(rkey, placed_runes).is_empty()

		var row := PanelContainer.new()
		# Ten rows and nine gaps fit the viewport at either end of the list.
		row.custom_minimum_size = Vector2(1360, 79)
		row.add_theme_stylebox_override("panel", UiTheme.make_box(Color("#142432"), UiTheme.COL_GOLD if can_build else Color("#314458"), 1, 6, 8))
		vbox.add_child(row)

		var hbox := HBoxContainer.new()
		hbox.add_theme_constant_override("separation", 18)
		row.add_child(hbox)

		var rec_icon := TextureRect.new()
		rec_icon.custom_minimum_size = Vector2(54, 54)
		rec_icon.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
		rec_icon.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
		rec_icon.texture = TowerVisual.icon_for_recipe(rkey) if unlocked else null
		hbox.add_child(rec_icon)

		var name_lbl := Label.new()
		name_lbl.custom_minimum_size = Vector2(260, 50)
		name_lbl.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
		name_lbl.add_theme_font_size_override("font_size", 20)
		name_lbl.text = rec.get("name", rkey) if unlocked else "ЗАБЛОКИРОВАНО"
		name_lbl.modulate = rec.get("color", Color.WHITE) if unlocked else Color("#c86464")
		hbox.add_child(name_lbl)

		var info_lbl := Label.new()
		info_lbl.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		info_lbl.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		info_lbl.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
		info_lbl.add_theme_font_size_override("font_size", 17)
		if not unlocked:
			info_lbl.text = "Откройте соответствующее достижение, чтобы изучить этот рецепт"
		else:
			var ing_str: String = _format_ingredients(rec, placed_runes, hand_runes)
			var dmg_txt: String = "Урон/с: %s" % str(rec.get("damage", 0)) if rec.get("attack_mode") == "aura" else "Урон: %s" % str(rec.get("damage", 0))
			info_lbl.text = "%s   ·   Радиус: %s\n%s" % [dmg_txt, str(rec.get("range", 0)), ing_str]
		hbox.add_child(info_lbl)

		var status_lbl := Label.new()
		status_lbl.custom_minimum_size = Vector2(120, 50)
		status_lbl.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
		status_lbl.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
		status_lbl.add_theme_font_size_override("font_size", 18)
		status_lbl.text = "ГОТОВО" if can_build else ("не готово" if unlocked else "закрыто")
		status_lbl.modulate = Color("#8ce696") if can_build else Color("#96a0aa")
		hbox.add_child(status_lbl)

	var close_btn := Button.new()
	close_btn.text = "Закрыть [ESC / R]"
	close_btn.position = Vector2(1920 * 0.5 - 120, 995)
	close_btn.size = Vector2(240, 50)
	close_btn.add_theme_font_size_override("font_size", 20)
	close_btn.pressed.connect(overlay.queue_free)
	overlay.add_child(close_btn)
	return overlay

static func _format_ingredients(rec: Dictionary, placed_runes: Dictionary, hand_runes: Array[Dictionary]) -> String:
	var parts: Array[String] = []
	if rec.has("ingredients"):
		for item in rec["ingredients"]:
			if item[0] == "recipe":
				var rname: String = GameData.RECIPES.get(item[1], {}).get("name", item[1])
				var on_f := _count_field_recipe(placed_runes, item[1])
				parts.append("%s (поле %d/1)" % [rname, on_f])
			else:
				var on_f := _count_field_rune(placed_runes, item[1], int(item[2]))
				var in_h := _count_hand_rune(hand_runes, item[1], int(item[2]))
				parts.append("%s ур.%d (поле %d, рука %d)" % [item[1], int(item[2]), on_f, in_h])
		return ", ".join(parts)

	var lvl: int = int(rec.get("rune_level", 1))
	var req := {}
	for rt in rec.get("rune_types", []):
		req[rt] = int(req.get(rt, 0)) + 1
	for rt: String in req.keys():
		var on_f := _count_field_rune(placed_runes, rt, lvl)
		var in_h := _count_hand_rune(hand_runes, rt, lvl)
		parts.append("%s ур.%d (%d/%d, рука %d)" % [rt, lvl, on_f, int(req[rt]), in_h])
	return ", ".join(parts)

static func _count_field_rune(placed: Dictionary, rname: String, lvl: int) -> int:
	var c := 0
	for d in placed.values():
		if d.get("type") == "tower" and d.get("rune") == rname and int(d.get("level", 1)) == lvl:
			c += 1
	return c

static func _count_field_recipe(placed: Dictionary, rkey: String) -> int:
	var c := 0
	for d in placed.values():
		if d.get("type") == "recipe_tower" and d.get("recipe") == rkey:
			c += 1
	return c

static func _count_hand_rune(hand: Array[Dictionary], rname: String, lvl: int) -> int:
	var c := 0
	for r in hand:
		if r.get("type") == rname and int(r.get("level", 1)) == lvl:
			c += 1
	return c

static func open_debug_tower_picker(parent: Control, on_picked: Callable) -> Panel:
	var panel := Panel.new()
	panel.name = "DebugTowerPanel"
	panel.position = Vector2(150, 60)
	panel.size = Vector2(310, 620)
	parent.add_child(panel)

	var title := Label.new()
	title.text = "DEBUG: ВЫБОР БАШНИ [D]"
	title.position = Vector2(12, 10)
	title.add_theme_font_size_override("font_size", 18)
	title.modulate = Color("#ff7878")
	panel.add_child(title)

	var scroll := ScrollContainer.new()
	scroll.position = Vector2(10, 44)
	scroll.size = Vector2(290, 520)
	panel.add_child(scroll)

	var vbox := VBoxContainer.new()
	vbox.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	vbox.add_theme_constant_override("separation", 4)
	scroll.add_child(vbox)

	for rname: String in GameData.RUNES_CONFIG.keys():
		for lvl in range(1, 6):
			var btn := TowerVisual.create_rune_button(rname, lvl, false, true)
			var spec := {"kind": "rune", "rune": rname, "level": lvl}
			btn.pressed.connect(func(): on_picked.call(spec))
			vbox.add_child(btn)

	for rkey: String in GameData.RECIPES.keys():
		var rec: Dictionary = MatchState.recipe_stats.get(rkey, GameData.RECIPES[rkey])
		var btn := Button.new()
		btn.text = rec.get("name", rkey)
		btn.modulate = rec.get("color", Color.WHITE)
		btn.custom_minimum_size = Vector2(265, 42)
		var r_icon := TowerVisual.icon_for_recipe(rkey)
		if r_icon != null:
			btn.icon = r_icon
			btn.expand_icon = true
		var spec := {"kind": "recipe", "rkey": rkey}
		btn.pressed.connect(func(): on_picked.call(spec))
		vbox.add_child(btn)

	var close_btn := Button.new()
	close_btn.text = "Закрыть [ESC / D]"
	close_btn.position = Vector2(10, 574)
	close_btn.size = Vector2(290, 36)
	close_btn.pressed.connect(panel.queue_free)
	panel.add_child(close_btn)
	return panel

static func open_debug_event_picker(parent: Control, on_picked: Callable) -> Panel:
	var panel := Panel.new()
	panel.name = "DebugEventPanel"
	panel.position = Vector2(150, 60)
	panel.size = Vector2(360, 520)
	UiTheme.style_carved_panel(panel)
	parent.add_child(panel)

	var title := Label.new()
	title.text = "DEBUG: ВЫЗОВ СОБЫТИЯ [E]"
	title.position = Vector2(16, 12)
	title.add_theme_font_size_override("font_size", 18)
	title.modulate = Color("#ff7878")
	panel.add_child(title)

	var scroll := ScrollContainer.new()
	scroll.position = Vector2(14, 46)
	scroll.size = Vector2(332, 412)
	scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	panel.add_child(scroll)

	var vbox := VBoxContainer.new()
	vbox.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	vbox.add_theme_constant_override("separation", 6)
	scroll.add_child(vbox)

	var clear_btn := Button.new()
	clear_btn.text = "Отменить событие"
	clear_btn.custom_minimum_size = Vector2(310, 44)
	UiTheme.style_button(clear_btn)
	clear_btn.pressed.connect(func() -> void: on_picked.call(""))
	vbox.add_child(clear_btn)

	for ekey: String in GameData.WEATHER_EVENTS.keys():
		var ev: Dictionary = GameData.WEATHER_EVENTS[ekey]
		var btn := Button.new()
		btn.text = str(ev.get("name", ekey))
		btn.tooltip_text = str(ev.get("desc", ""))
		btn.custom_minimum_size = Vector2(310, 48)
		UiTheme.style_button(btn, str(MatchState.active_weather) == ekey)
		var key: String = ekey
		btn.pressed.connect(func() -> void: on_picked.call(key))
		vbox.add_child(btn)

	var close_btn := Button.new()
	close_btn.text = "Закрыть [ESC / E]"
	close_btn.position = Vector2(14, 468)
	close_btn.size = Vector2(332, 38)
	UiTheme.style_button(close_btn)
	close_btn.pressed.connect(panel.queue_free)
	panel.add_child(close_btn)
	return panel

static func open_wave_builder(parent: Control, initial_wave: Array[String], on_apply: Callable) -> Panel:
	var custom_wave: Array[String] = initial_wave.duplicate()

	var overlay := Panel.new()
	overlay.name = "WaveBuilderOverlay"
	overlay.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	parent.add_child(overlay)
	var book := TextureRect.new()
	book.texture = preload("res://assets/images/bestiary-book.png")
	book.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	book.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	book.mouse_filter = Control.MOUSE_FILTER_IGNORE
	overlay.add_child(book)

	var title := Label.new()
	title.text = "КОНСТРУКТОР ВОЛНЫ"
	title.position = Vector2(160, 105)
	title.size = Vector2(680, 48)
	title.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	title.add_theme_font_size_override("font_size", 32)
	title.modulate = Color("#482811")
	overlay.add_child(title)

	var summary_lbl := Label.new()
	summary_lbl.position = Vector2(1070, 110)
	summary_lbl.size = Vector2(640, 800)
	summary_lbl.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	summary_lbl.modulate = Color("#482811")
	summary_lbl.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	summary_lbl.add_theme_font_size_override("font_size", 25)
	overlay.add_child(summary_lbl)

	var update_summary := func():
		if custom_wave.is_empty():
			summary_lbl.text = "Нажмите на противников слева, чтобы добавить их в следующую волну"
			return
		var counts := {}
		for k in custom_wave:
			counts[k] = int(counts.get(k, 0)) + 1
		var parts: Array[String] = []
		for k: String in counts.keys():
			var mname: String = GameData.enemy_types.get(k, {}).get("name", k)
			parts.append("%s ×%d" % [mname, int(counts[k])])
		summary_lbl.text = "Состав волны (%d)\n\n%s" % [custom_wave.size(), "\n".join(parts)]
	update_summary.call()

	var scroll := ScrollContainer.new()
	scroll.position = Vector2(176, 175)
	scroll.size = Vector2(700, 734)
	overlay.add_child(scroll)

	var grid := GridContainer.new()
	grid.columns = 2
	grid.add_theme_constant_override("h_separation", 16)
	grid.add_theme_constant_override("v_separation", 14)
	scroll.add_child(grid)

	for mkey: String in GameData.enemy_types.keys():
		var mdata: Dictionary = GameData.enemy_types[mkey]
		var btn := Button.new()
		btn.custom_minimum_size = Vector2(324, 76)
		UiTheme.style_button(btn)
		btn.add_theme_font_size_override("font_size", 18)
		var m_icon := EnemyVisual.icon_for(mkey)
		if m_icon != null:
			btn.icon = m_icon
			btn.expand_icon = true
		btn.text = "%s\nHP: %s | Скор: %s" % [mdata.get("name", mkey), str(mdata.get("hp", 0)), str(mdata.get("speed", 0))]
		var mk := mkey

		btn.pressed.connect(func():
			custom_wave.append(mk)
			update_summary.call()
		)
		grid.add_child(btn)

	var hbox := HBoxContainer.new()
	hbox.position = Vector2(1920 * 0.5 - 320, 995)
	hbox.size = Vector2(640, 50)
	hbox.alignment = BoxContainer.ALIGNMENT_CENTER
	hbox.add_theme_constant_override("separation", 20)
	overlay.add_child(hbox)

	var apply_btn := Button.new()
	apply_btn.text = "Применить волну"
	apply_btn.custom_minimum_size = Vector2(200, 48)
	UiTheme.style_button(apply_btn, true)
	apply_btn.pressed.connect(func():
		on_apply.call(custom_wave)
		overlay.queue_free()
	)
	hbox.add_child(apply_btn)

	var clear_btn := Button.new()
	clear_btn.text = "Очистить"
	clear_btn.custom_minimum_size = Vector2(180, 48)
	UiTheme.style_button(clear_btn)
	clear_btn.pressed.connect(func():
		custom_wave.clear()
		update_summary.call()
	)
	hbox.add_child(clear_btn)

	var cancel_btn := Button.new()
	cancel_btn.text = "Отмена [ESC]"
	cancel_btn.custom_minimum_size = Vector2(180, 48)
	UiTheme.style_button(cancel_btn)
	cancel_btn.pressed.connect(overlay.queue_free)
	hbox.add_child(cancel_btn)
	return overlay
