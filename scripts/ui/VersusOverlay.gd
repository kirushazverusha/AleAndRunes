class_name VersusOverlay
extends RefCounted

const MONSTER_COSTS := {
	"small_rat": 10, "draugr": 15, "wolf": 18, "aptergang": 22,
	"fossegrim": 25, "warg": 30, "berserker": 35, "einherjar": 35,
	"big_rat": 40, "haugbui": 45, "seer": 50, "troll": 65,
	"nix": 75, "valkyrie": 80, "fenrir_spawn": 85, "lindworm": 110, "jotun": 130,
}

static func open_builder(parent: Control, budget: int, current_queue: Array[String], on_confirm: Callable) -> Panel:
	var cur_budget: int = budget
	var queue: Array[String] = current_queue.duplicate()

	var overlay := Panel.new()
	overlay.name = "VersusBuilderOverlay"
	overlay.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	UiTheme.style_panel(overlay, Color(0.05, 0.08, 0.13, 0.94), UiTheme.COL_BORDER, 0)
	parent.add_child(overlay)

	var title := Label.new()
	title.text = "ОТПРАВИТЬ ОРДУ СОПЕРНИКУ [V]"
	title.position = Vector2(0, 35)
	title.size = Vector2(1920, 46)
	title.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	title.add_theme_font_size_override("font_size", 32)
	title.modulate = UiTheme.COL_GOLD
	overlay.add_child(title)

	var info_lbl := Label.new()
	info_lbl.position = Vector2(0, 92)
	info_lbl.size = Vector2(1920, 36)
	info_lbl.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	info_lbl.add_theme_font_size_override("font_size", 20)
	info_lbl.modulate = Color("#96e6af")
	overlay.add_child(info_lbl)

	var update_info := func():
		info_lbl.text = "Очки найма: %d   |   В отряде для врага: %d монстров" % [cur_budget, queue.size()]
	update_info.call()

	var scroll := ScrollContainer.new()
	scroll.position = Vector2(260, 150)
	scroll.size = Vector2(1400, 800)
	overlay.add_child(scroll)

	var grid := GridContainer.new()
	grid.columns = 4
	grid.add_theme_constant_override("h_separation", 16)
	grid.add_theme_constant_override("v_separation", 14)
	scroll.add_child(grid)

	for mkey: String in MONSTER_COSTS.keys():
		var cost: int = int(MONSTER_COSTS[mkey])
		var mname: String = GameData.enemy_types.get(mkey, {}).get("name", mkey)
		var btn := Button.new()
		btn.custom_minimum_size = Vector2(335, 74)
		btn.add_theme_font_size_override("font_size", 18)
		UiTheme.style_button(btn)
		btn.text = "%s\nЦена: %d" % [mname, cost]
		var mk := mkey
		btn.pressed.connect(func():
			if cur_budget >= cost:
				cur_budget -= cost
				queue.append(mk)
				AudioManager.play_sfx("coin", 60, 0.45)
				update_info.call()
		)
		grid.add_child(btn)

	var hbox := HBoxContainer.new()
	hbox.position = Vector2(1920 * 0.5 - 260, 985)
	hbox.size = Vector2(520, 52)
	hbox.alignment = BoxContainer.ALIGNMENT_CENTER
	hbox.add_theme_constant_override("separation", 24)
	overlay.add_child(hbox)

	var reset_btn := Button.new()
	reset_btn.text = "Сбросить отряд"
	reset_btn.custom_minimum_size = Vector2(220, 48)
	UiTheme.style_button(reset_btn)
	reset_btn.pressed.connect(func():
		for k in queue:
			cur_budget += int(MONSTER_COSTS.get(k, 0))
		queue.clear()
		update_info.call()
	)
	hbox.add_child(reset_btn)

	var done_btn := Button.new()
	done_btn.text = "Готово [V]"
	done_btn.custom_minimum_size = Vector2(220, 48)
	UiTheme.style_button(done_btn, true)
	done_btn.pressed.connect(func():
		on_confirm.call(cur_budget, queue.duplicate())
		overlay.queue_free()
	)
	hbox.add_child(done_btn)

	return overlay
