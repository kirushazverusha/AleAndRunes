class_name BattleOverlays
extends RefCounted

static func open_wave_preview(parent: Control, plan: Dictionary) -> Control:
	var existing := parent.get_node_or_null("WavePreviewOverlay")
	if existing != null:
		return existing
	var overlay := ColorRect.new()
	overlay.name = "WavePreviewOverlay"
	overlay.color = Color(0.02, 0.04, 0.07, 0.88)
	overlay.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	overlay.z_index = 80
	parent.add_child(overlay)
	var panel := PanelContainer.new()
	panel.position = Vector2(510, 150)
	panel.size = Vector2(900, 780)
	UiTheme.style_carved_panel(panel)
	overlay.add_child(panel)
	var content := VBoxContainer.new()
	content.add_theme_constant_override("separation", 18)
	panel.add_child(content)
	var title := Label.new()
	title.text = "СЛЕДУЮЩАЯ ВОЛНА · %d" % int(plan.wave)
	title.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	title.add_theme_font_size_override("font_size", 30)
	title.modulate = UiTheme.COL_GOLD
	content.add_child(title)
	var weather: Dictionary = GameData.WEATHER_EVENTS.get(str(plan.weather), {})
	var event := Label.new()
	event.text = "%s\n%s" % [str(weather.get("name", "Без события")), str(weather.get("desc", ""))]
	event.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	event.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	event.modulate = Color("#9bcad2")
	content.add_child(event)
	var scroll := ScrollContainer.new()
	scroll.size_flags_vertical = Control.SIZE_EXPAND_FILL
	scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	content.add_child(scroll)
	var list := VBoxContainer.new()
	list.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	list.add_theme_constant_override("separation", 8)
	scroll.add_child(list)
	var counts := {}
	for key: String in plan.queue:
		counts[key] = int(counts.get(key, 0)) + 1
	for key: String in counts:
		var row := HBoxContainer.new()
		row.add_theme_constant_override("separation", 18)
		list.add_child(row)
		var icon := TextureRect.new()
		icon.custom_minimum_size = Vector2(64, 64)
		icon.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
		icon.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
		icon.texture = EnemyVisual.icon_for(key)
		row.add_child(icon)
		var caption := Label.new()
		caption.text = "%s   × %d" % [str(GameData.enemy_types.get(key, {}).get("name", key)), int(counts[key])]
		caption.add_theme_font_size_override("font_size", 23)
		caption.modulate = UiTheme.COL_GOLD if key in GameData.boss_types else UiTheme.COL_TEXT
		row.add_child(caption)
	var close := Button.new()
	close.text = "К подготовке [ESC]"
	close.custom_minimum_size.y = 56
	UiTheme.style_menu_button(close, true)
	var shortcut := Shortcut.new()
	var escape := InputEventKey.new()
	escape.keycode = KEY_ESCAPE
	shortcut.events = [escape]
	close.shortcut = shortcut
	close.pressed.connect(overlay.queue_free)
	content.add_child(close)
	return overlay


static func open_recipe_book(parent: Control, placed_runes: Dictionary, hand_runes: Array = [], pinned := "", on_pin := Callable()) -> Panel:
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

	var pins := ButtonGroup.new()
	pins.allow_unpress = true
	var keys: Array[String] = GameData.get_sorted_recipe_keys()
	if not pinned.is_empty() and pinned in keys:
		var chain: Array[String] = [pinned]
		var idx: int = keys.find(pinned) + 1
		while idx < keys.size() and pinned in GameData.get_recipe_parent_keys(keys[idx]):
			chain.append(keys[idx])
			idx += 1
		for k in chain:
			keys.erase(k)
		for i in range(chain.size() - 1, -1, -1):
			keys.push_front(chain[i])
	for rkey: String in keys:
		var rec: Dictionary = MatchState.recipe_stats.get(rkey, GameData.RECIPES[rkey])
		if bool(rec.get("secret", false)) and not SaveManager.is_secret_recipe_discovered(rkey):
			continue
		var unlocked: bool = SaveManager.is_recipe_unlocked(rkey)
		var can_build: bool = unlocked and not RuneManager.get_recipe_cells(rkey, placed_runes).is_empty()

		var is_evolution: bool = not GameData.get_recipe_parent_keys(rkey).is_empty()
		var row_holder := HBoxContainer.new()
		row_holder.add_theme_constant_override("separation", 0)
		vbox.add_child(row_holder)
		if is_evolution:
			var indent := Control.new()
			indent.custom_minimum_size = Vector2(36, 0)
			row_holder.add_child(indent)

		var row := PanelContainer.new()
		row.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		row.custom_minimum_size = Vector2(1324 if is_evolution else 1360, 79)
		row.add_theme_stylebox_override("panel", UiTheme.make_box(Color("#142432"), UiTheme.COL_GOLD if can_build else Color("#314458"), 1, 6, 8))
		row_holder.add_child(row)


		var hbox := HBoxContainer.new()
		hbox.add_theme_constant_override("separation", 18)
		row.add_child(hbox)

		var rec_icon := TextureRect.new()
		rec_icon.custom_minimum_size = Vector2(54, 54)
		rec_icon.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
		rec_icon.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
		rec_icon.texture = TowerVisual.icon_for_recipe(rkey) if unlocked else null
		hbox.add_child(rec_icon)

		var tier_prefix: String = "[Т%d] " % int(rec.get("tier", 2))
		var name_lbl := Label.new()
		name_lbl.custom_minimum_size = Vector2(260, 50)
		name_lbl.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
		name_lbl.add_theme_font_size_override("font_size", 20)
		name_lbl.text = (tier_prefix + str(rec.get("name", rkey))) if unlocked else "ЗАБЛОКИРОВАНО"
		name_lbl.modulate = rec.get("color", Color.WHITE) if unlocked else Color("#c86464")
		hbox.add_child(name_lbl)

		var info_lbl := RichTextLabel.new()
		info_lbl.bbcode_enabled = true
		info_lbl.fit_content = true
		info_lbl.scroll_active = false
		info_lbl.mouse_filter = Control.MOUSE_FILTER_IGNORE
		info_lbl.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		info_lbl.size_flags_vertical = Control.SIZE_SHRINK_CENTER
		info_lbl.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		info_lbl.add_theme_font_size_override("normal_font_size", 17)
		info_lbl.add_theme_color_override("default_color", UiTheme.COL_TEXT)
		if not unlocked:
			if GameData.UNLOCKABLE_RECIPES.has(rkey):
				var achievement: Dictionary = GameData.ACHIEVEMENTS[GameData.UNLOCKABLE_RECIPES[rkey]]
				info_lbl.text = "Достижение «%s» · %s" % [achievement.name, achievement.desc]
			else:
				info_lbl.text = "Доступно в текущем забеге"
		else:
			var ing_str: String = GameData.format_recipe_ingredients_bbcode(rkey, placed_runes, true)
			var dmg_val := float(rec.get("damage", 0.0))
			var dmg_txt: String = "Поддержка" if dmg_val <= 0.0 else ("Урон/с: %s" % str(dmg_val) if rec.get("attack_mode") == "aura" else "Урон: %s" % str(dmg_val))
			var hint := GameData.get_recipe_hint(rkey, placed_runes, hand_runes, MatchState.max_towers)
			var eff_lines := GameData.describe_recipe_effects(rec)
			var eff_str := "\n[color=#b8d8e8]" + " · ".join(eff_lines) + "[/color]" if not eff_lines.is_empty() else ""
			info_lbl.text = "%s   ·   Радиус: %s\nСборка: %s%s\n%s" % [dmg_txt, str(rec.get("range", 0)), ing_str, eff_str, hint]
		hbox.add_child(info_lbl)

		var status_lbl := Label.new()
		status_lbl.custom_minimum_size = Vector2(58, 50)
		status_lbl.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
		status_lbl.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
		status_lbl.add_theme_font_size_override("font_size", 20)
		if unlocked:
			var prog: Vector2i = GameData.get_recipe_field_progress(rkey, placed_runes)
			status_lbl.text = "%d/%d" % [prog.x, prog.y]
			status_lbl.modulate = Color("#8ce696") if prog.x >= prog.y and prog.y > 0 else Color("#96a0aa")
		else:
			status_lbl.text = ""
		hbox.add_child(status_lbl)
		if unlocked and on_pin.is_valid():
			var pin := Button.new()
			pin.name = "Pin_" + rkey
			pin.custom_minimum_size = Vector2(150, 44)
			pin.size_flags_vertical = Control.SIZE_SHRINK_CENTER
			pin.toggle_mode = true
			pin.button_group = pins
			pin.text = "Закрепить"
			pin.tooltip_text = "Показывать прогресс и следующий шаг внизу поля"
			UiTheme.style_button(pin)
			pin.toggled.connect(func(active: bool):
				pin.text = "Открепить" if active else "Закрепить"
				UiTheme.style_button(pin, active)
			)
			pin.button_pressed = rkey == pinned
			pin.pressed.connect(func(): on_pin.call(rkey if pin.button_pressed else ""))
			hbox.add_child(pin)

	var close_btn := Button.new()
	close_btn.text = "Закрыть [ESC / R]"
	close_btn.position = Vector2(1920 * 0.5 - 120, 995)
	close_btn.size = Vector2(240, 50)
	close_btn.add_theme_font_size_override("font_size", 20)
	close_btn.pressed.connect(overlay.queue_free)
	overlay.add_child(close_btn)
	return overlay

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

static func create_debug_dropdown(parent: Control, items: Array[Array]) -> PanelContainer:
	var box := PanelContainer.new()
	box.position = Vector2(250, 52)
	box.visible = false
	box.z_index = 20
	parent.add_child(box)

	var vbox := VBoxContainer.new()
	vbox.add_theme_constant_override("separation", 4)
	box.add_child(vbox)

	for item: Array in items:
		var btn := Button.new()
		btn.text = str(item[0])
		btn.custom_minimum_size = Vector2(240, 36)
		btn.pressed.connect(item[1])
		vbox.add_child(btn)
	return box

static func open_god_cards_popup(parent: Control, chosen: Array, on_card_chosen: Callable) -> Panel:
	var overlay := Panel.new()
	overlay.name = "GodCardsOverlay"
	overlay.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	UiTheme.style_panel(overlay, Color(0.04, 0.07, 0.11, 0.92), Color.TRANSPARENT, 0)
	parent.add_child(overlay)

	var title := Label.new()
	title.text = "ВЫБЕРИ ДАР БОГОВ"
	title.position = Vector2(0, 260)
	title.size = Vector2(1920, 50)
	title.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	title.add_theme_font_size_override("font_size", 34)
	title.modulate = Color("#dab770")
	overlay.add_child(title)

	var width: float = 340.0
	var gap: float = 30.0
	var total: float = float(chosen.size()) * width + float(maxi(chosen.size() - 1, 0)) * gap

	for card_index: int in chosen.size():
		var card: Array = chosen[card_index]
		var rect := Rect2(Vector2(960.0 - total * 0.5 + float(card_index) * (width + gap), 350.0), Vector2(width, 346.0))
		var btn := Button.new()
		btn.position = rect.position
		btn.size = rect.size
		var is_rare := bool(card[3])
		UiTheme.style_button(btn, is_rare)

		var icon := TextureRect.new()
		icon.position = Vector2(rect.size.x / 2.0 - 68.0, 20.0)
		icon.size = Vector2(136, 136)
		icon.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
		icon.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
		icon.mouse_filter = Control.MOUSE_FILTER_IGNORE
		icon.texture = _load_gift_icon(str(card[0]))
		btn.add_child(icon)

		var caption := Label.new()
		caption.position = Vector2(16, 166)
		caption.size = Vector2(rect.size.x - 32.0, 152.0)
		caption.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		caption.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		caption.add_theme_font_size_override("font_size", 21)
		caption.modulate = UiTheme.COL_GOLD if is_rare else UiTheme.COL_TEXT
		caption.text = "%s%s\n\n%s" % ["★ РЕДКИЙ ДАР\n" if is_rare else "", str(card[1]), str(card[2])]
		btn.add_child(caption)

		var cid: String = str(card[0])
		btn.pressed.connect(func() -> void: on_card_chosen.call(cid))
		overlay.add_child(btn)

	return overlay

static func _load_gift_icon(card_id: String) -> Texture2D:
	var path := "res://assets/images/divine-gifts.png"
	if not ResourceLoader.exists(path):
		return null
	var idx: int = -1
	for c: Dictionary in GameData.GOD_CARDS:
		if str(c.get("id", "")) == card_id:
			idx = int(c.get("atlas_idx", -1))
			break
	if idx < 0 or idx >= 16:
		return null
	var atlas := load(path) as Texture2D
	var side: float = atlas.get_width() / 4.0
	var tex := AtlasTexture.new()
	tex.atlas = atlas
	tex.region = Rect2(float(idx % 4) * side, float(idx / 4) * side, side, side)
	return tex

static func open_results_screen(parent: Control, won: bool, waves_passed: int, total_damage: float, local_reward: bool, earned: int, top_sources: Array, on_back: Callable) -> Panel:
	var end_panel := Panel.new()
	end_panel.name = "Results"
	end_panel.z_index = 90
	end_panel.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	parent.add_child(end_panel)

	var result_art := TextureRect.new()
	var landscape := AtlasTexture.new()
	landscape.atlas = preload("res://assets/images/run-results.png")
	var half: float = landscape.atlas.get_height() / 2.0
	landscape.region = Rect2(0, 0 if won else half, landscape.atlas.get_width(), half)
	result_art.texture = landscape
	result_art.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	result_art.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	result_art.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_COVERED
	result_art.mouse_filter = Control.MOUSE_FILTER_IGNORE
	end_panel.add_child(result_art)

	var gradient := Gradient.new()
	gradient.colors = PackedColorArray([Color("#080f1af0"), Color("#080f1ac0"), Color("#080f1a00")])
	gradient.offsets = PackedFloat32Array([0.0, 0.30, 0.65])
	var veil := TextureRect.new()
	var ramp := GradientTexture2D.new()
	ramp.gradient = gradient
	ramp.fill_to = Vector2.RIGHT
	veil.texture = ramp
	veil.size = Vector2(1920, 1080)
	end_panel.add_child(veil)

	var title := Label.new()
	title.text = "ПОБЕДА" if won else "ПОРАЖЕНИЕ"
	title.position = Vector2(140, 210)
	title.add_theme_font_size_override("font_size", 62)
	title.modulate = UiTheme.COL_GOLD
	end_panel.add_child(title)

	var lbl := Label.new()
	lbl.name = "Summary"
	lbl.position = Vector2(144, 324)
	lbl.add_theme_font_size_override("font_size", 29)
	lbl.add_theme_constant_override("line_spacing", 9)
	lbl.text = "Пройдено волн: %d\nНанесено урона: %d" % [waves_passed, int(total_damage)]
	if local_reward:
		lbl.text += "\nПолучено серебра: +%d" % earned
	if not top_sources.is_empty():
		lbl.text += "\n\nЛидеры по урону"
	for source in top_sources:
		lbl.text += "\n%s  ·  %d" % [source["name"], source["damage"]]
	end_panel.add_child(lbl)

	var back_btn := Button.new()
	back_btn.text = "В главное меню"
	UiTheme.style_button(back_btn, true)
	back_btn.position = Vector2(144, 780)
	var shortcut := Shortcut.new()
	var escape := InputEventKey.new()
	escape.keycode = KEY_ESCAPE
	shortcut.events = [escape]
	back_btn.shortcut = shortcut
	back_btn.size = Vector2(280, 56)
	back_btn.add_theme_font_size_override("font_size", 22)
	back_btn.pressed.connect(on_back)
	end_panel.add_child(back_btn)
	return end_panel
