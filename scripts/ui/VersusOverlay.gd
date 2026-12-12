class_name VersusOverlay
extends RefCounted

static func open_builder(parent: Control, mp: MultiplayerBattleController, on_changed: Callable) -> Panel:
	var unit_buttons: Array[Dictionary] = []

	var overlay := Panel.new()
	overlay.name = "VersusBuilderOverlay"
	overlay.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	UiTheme.style_panel(overlay, Color(0.05, 0.08, 0.13, 0.94), UiTheme.COL_BORDER, 0)
	parent.add_child(overlay)

	var title := Label.new()
	title.text = "ОТПРАВИТЬ ОРДУ СОПЕРНИКУ [V]"
	title.position = Vector2(0, 28)
	title.size = Vector2(1920, 44)
	title.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	title.add_theme_font_size_override("font_size", 32)
	title.modulate = UiTheme.COL_GOLD
	overlay.add_child(title)

	var info_lbl := Label.new()
	info_lbl.position = Vector2(0, 78)
	info_lbl.size = Vector2(1920, 34)
	info_lbl.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	info_lbl.add_theme_font_size_override("font_size", 21)
	info_lbl.modulate = Color("#96e6af")
	overlay.add_child(info_lbl)

	var roster_title := Label.new()
	roster_title.text = "Выбранный отряд (нажмите на бойца, чтобы вернуть и возместить очки):"
	roster_title.position = Vector2(260, 120)
	roster_title.size = Vector2(1400, 28)
	roster_title.add_theme_font_size_override("font_size", 17)
	roster_title.modulate = UiTheme.COL_DIM
	overlay.add_child(roster_title)

	var roster_flow := HFlowContainer.new()
	roster_flow.position = Vector2(260, 152)
	roster_flow.size = Vector2(1400, 86)
	roster_flow.add_theme_constant_override("h_separation", 10)
	roster_flow.add_theme_constant_override("v_separation", 8)
	overlay.add_child(roster_flow)

	var ui_ctx := {
		"info_lbl": info_lbl,
		"roster_flow": roster_flow,
		"unit_buttons": unit_buttons,
		"mp": mp,
		"on_changed": on_changed,
	}

	var scroll := ScrollContainer.new()
	scroll.position = Vector2(260, 250)
	scroll.size = Vector2(1400, 710)
	overlay.add_child(scroll)

	var grid := GridContainer.new()
	grid.columns = 4
	grid.add_theme_constant_override("h_separation", 16)
	grid.add_theme_constant_override("v_separation", 14)
	scroll.add_child(grid)

	for mkey: String in GameData.VERSUS_MONSTER_COSTS.keys():
		var cost: int = int(GameData.VERSUS_MONSTER_COSTS[mkey])
		var mname: String = GameData.enemy_types.get(mkey, {}).get("name", mkey)
		var btn := Button.new()
		btn.custom_minimum_size = Vector2(335, 74)
		btn.add_theme_font_size_override("font_size", 18)
		UiTheme.style_button(btn)
		btn.text = "%s\nЦена: %d" % [mname, cost]
		unit_buttons.append({"btn": btn, "cost": cost})
		var mk := mkey
		btn.pressed.connect(func():
			if mp.try_hire_monster(mk):
				AudioManager.play_sfx("coin", 60, 0.45)
				_refresh_builder_ui(ui_ctx)
				on_changed.call()
		)
		grid.add_child(btn)

	_refresh_builder_ui(ui_ctx)

	var hbox := HBoxContainer.new()
	hbox.position = Vector2(1920 * 0.5 - 260, 985)
	hbox.size = Vector2(520, 52)
	hbox.alignment = BoxContainer.ALIGNMENT_CENTER
	hbox.add_theme_constant_override("separation", 24)
	overlay.add_child(hbox)

	var reset_btn := Button.new()
	reset_btn.text = "Вернуть всех"
	reset_btn.custom_minimum_size = Vector2(220, 48)
	UiTheme.style_button(reset_btn)
	reset_btn.pressed.connect(func():
		mp.refund_all()
		_refresh_builder_ui(ui_ctx)
		on_changed.call()
	)
	hbox.add_child(reset_btn)

	var done_btn := Button.new()
	done_btn.text = "Готово [V]"
	done_btn.custom_minimum_size = Vector2(220, 48)
	UiTheme.style_button(done_btn, true)
	done_btn.pressed.connect(func():
		on_changed.call()
		overlay.queue_free()
	)
	hbox.add_child(done_btn)

	return overlay

static func _refresh_builder_ui(ctx: Dictionary) -> void:
	var mp: MultiplayerBattleController = ctx["mp"]
	var info_lbl: Label = ctx["info_lbl"]
	var roster_flow: HFlowContainer = ctx["roster_flow"]
	var unit_buttons: Array = ctx["unit_buttons"]
	var on_changed: Callable = ctx["on_changed"]

	info_lbl.text = "Доступно очков: %d   |   В отряде: %d" % [
		mp.versus_budget, mp.versus_send_queue.size()
	]
	for entry in unit_buttons:
		entry["btn"].disabled = mp.versus_budget < entry["cost"]

	for ch in roster_flow.get_children():
		ch.queue_free()

	if mp.versus_send_queue.is_empty():
		var empty_lbl := Label.new()
		empty_lbl.text = "Отряд пуст — у соперника выйдет стандартная волна"
		empty_lbl.modulate = Color("#8c9aa8")
		roster_flow.add_child(empty_lbl)
		return

	var counts := {}
	for k in mp.versus_send_queue:
		counts[k] = int(counts.get(k, 0)) + 1

	for k: String in counts.keys():
		var mname: String = GameData.enemy_types.get(k, {}).get("name", k)
		var cost: int = int(GameData.VERSUS_MONSTER_COSTS.get(k, 0))
		var rbtn := Button.new()
		rbtn.text = "%s ×%d  (+%d)" % [mname, int(counts[k]), cost]
		rbtn.add_theme_font_size_override("font_size", 16)
		UiTheme.style_button(rbtn, true)
		var mk := k
		rbtn.pressed.connect(func():
			if mp.refund_monster(mk):
				AudioManager.play_sfx("click", 60, 0.4)
				_refresh_builder_ui(ctx)
				on_changed.call()
		)
		roster_flow.add_child(rbtn)
