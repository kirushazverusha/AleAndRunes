class_name BossFx
extends RefCounted

const TITLE_DURATION := 1.45

static func show_intro(parent: Control, boss_key: String) -> void:
	for node_name in ["BossIntro", "BossIntroDim"]:
		var previous := parent.get_node_or_null(node_name)
		if previous != null:
			previous.free()
	var dim := ColorRect.new()
	dim.name = "BossIntroDim"
	dim.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	dim.color = Color(0.01, 0.02, 0.04, 0.0)
	dim.mouse_filter = Control.MOUSE_FILTER_IGNORE
	dim.z_index = 79
	parent.add_child(dim)
	var banner := PanelContainer.new()
	banner.name = "BossIntro"
	banner.position = Vector2(510, 250)
	banner.size = Vector2(900, 260)
	banner.z_index = 80
	var accent: Color = {"hel": Color("#bb72e8"), "dragon": Color("#e56b3f"), "aegir": Color("#46c9d4")}.get(boss_key, Color("#d24d54"))
	UiTheme.style_panel(banner, Color(0.06, 0.04, 0.06, 0.94), accent, 12)
	parent.add_child(banner)
	var row := HBoxContainer.new()
	row.alignment = BoxContainer.ALIGNMENT_CENTER
	row.add_theme_constant_override("separation", 24)
	banner.add_child(row)
	var art := TextureRect.new()
	art.custom_minimum_size = Vector2(180, 180)
	art.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	art.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	art.texture = EnemyVisual.texture_for(boss_key, 0, "idle")
	row.add_child(art)
	var text_box := VBoxContainer.new()
	text_box.alignment = BoxContainer.ALIGNMENT_CENTER
	row.add_child(text_box)
	var title := Label.new()
	title.text = "БОСС ВЫШЕЛ НА ПОЛЕ"
	title.add_theme_font_size_override("font_size", 26)
	title.modulate = accent
	text_box.add_child(title)
	var name := Label.new()
	name.text = str(GameData.enemy_types.get(boss_key, {}).get("name", boss_key))
	name.add_theme_font_size_override("font_size", 34)
	name.modulate = Color("#ffd9a1")
	text_box.add_child(name)
	banner.modulate.a = 0.0
	var tw := parent.create_tween()
	tw.tween_property(dim, "color:a", 0.22, 0.18)
	tw.tween_property(banner, "modulate:a", 1.0, 0.18)
	tw.tween_interval(TITLE_DURATION)
	tw.parallel().tween_property(dim, "color:a", 0.0, 0.28)
	tw.tween_property(banner, "modulate:a", 0.0, 0.28)
	tw.tween_callback(func():
		banner.queue_free()
		dim.queue_free()
	)
