extends Control

signal imported

const ROW_H := 44
const VISIBLE_ROWS := 6
var picker := Button.new()
var choices := ScrollContainer.new()
var rows := VBoxContainer.new()
var allow_import := false

func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	z_index = 110
	var dim := ColorRect.new()
	dim.color = Color(0.02, 0.04, 0.08, 0.78)
	dim.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	add_child(dim)
	var frame := PanelContainer.new()
	frame.position = Vector2(560, 100)
	frame.size = Vector2(800, 880)
	UiTheme.style_carved_panel(frame)
	add_child(frame)

	var content := VBoxContainer.new()
	content.alignment = BoxContainer.ALIGNMENT_CENTER
	content.add_theme_constant_override("separation", 20)
	frame.add_child(content)
	var title := Label.new()
	title.text = "НАСТРОЙКИ"
	title.modulate = UiTheme.COL_GOLD
	title.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	title.add_theme_font_size_override("font_size", 32)
	content.add_child(title)
	picker.name = "Resolution"
	picker.custom_minimum_size.y = 48
	UiTheme.style_button(picker)
	picker.pressed.connect(_toggle_choices)
	content.add_child(picker)
	choices.visible = false
	choices.size = Vector2(648, ROW_H * VISIBLE_ROWS)
	choices.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	add_child(choices)
	rows.add_theme_constant_override("separation", 0)
	rows.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	choices.add_child(rows)
	for index in GameData.RESOLUTIONS.size():
		var row := Button.new()
		row.text = str(GameData.RESOLUTIONS[index][0])
		row.custom_minimum_size.y = ROW_H
		row.pressed.connect(func():
			SaveManager.data["settings"]["resolution"] = index
			SaveManager.apply_display_settings()
			SaveManager.save_game()
			_refresh()
			choices.hide()
		)
		rows.add_child(row)
	_refresh()
	var music_lbl := Label.new()
	music_lbl.text = "Громкость музыки: %d%%" % int(AudioManager.music_volume * 100)
	music_lbl.add_theme_font_size_override("font_size", 20)
	content.add_child(music_lbl)

	var music_slider := HSlider.new()
	music_slider.min_value = 0.0
	music_slider.max_value = 1.0
	music_slider.step = 0.05
	music_slider.value = AudioManager.music_volume
	music_slider.custom_minimum_size = Vector2(450, 32)
	music_slider.value_changed.connect(func(val: float):
		AudioManager.set_music_volume(val)
		SaveManager.data["settings"]["music_volume"] = val
		SaveManager.save_game()
		music_lbl.text = "Громкость музыки: %d%%" % int(val * 100)
	)
	content.add_child(music_slider)

	var sfx_lbl := Label.new()
	sfx_lbl.text = "Громкость звуков: %d%%" % int(AudioManager.sfx_volume * 100)
	sfx_lbl.add_theme_font_size_override("font_size", 20)
	content.add_child(sfx_lbl)

	var sfx_slider := HSlider.new()
	sfx_slider.min_value = 0.0
	sfx_slider.max_value = 1.0
	sfx_slider.step = 0.05
	sfx_slider.value = AudioManager.sfx_volume
	sfx_slider.custom_minimum_size = Vector2(450, 32)
	sfx_slider.value_changed.connect(func(val: float):
		AudioManager.sfx_volume = val
		SaveManager.data["settings"]["sfx_volume"] = val
		SaveManager.save_game()
		sfx_lbl.text = "Громкость звуков: %d%%" % int(val * 100)
	)
	content.add_child(sfx_slider)

	var fs_btn := Button.new()
	fs_btn.text = "Переключить полный экран"
	fs_btn.custom_minimum_size = Vector2(320, 48)
	fs_btn.add_theme_font_size_override("font_size", 20)
	fs_btn.pressed.connect(func():
		var is_fs := DisplayServer.window_get_mode() == DisplayServer.WINDOW_MODE_FULLSCREEN
		SaveManager.data["settings"]["fullscreen"] = not is_fs
		SaveManager.apply_display_settings()
		SaveManager.save_game()
	)
	content.add_child(fs_btn)

	if allow_import:
		var import_btn := Button.new()
		import_btn.text = "Импортировать прогресс Pygame (save.json)"
		import_btn.pressed.connect(func():
			var dialog := FileDialog.new()
			dialog.access = FileDialog.ACCESS_FILESYSTEM
			dialog.file_mode = FileDialog.FILE_MODE_OPEN_FILE
			dialog.add_filter("*.json", "Сохранение Pygame")
			add_child(dialog)
			dialog.file_selected.connect(func(path: String):
				var success := SaveManager.import_pygame_save(path)
				import_btn.text = "Прогресс импортирован" if success else "Не удалось прочитать сохранение"
				if success:
					imported.emit()
				dialog.queue_free()
			)
			dialog.canceled.connect(dialog.queue_free)
			dialog.popup_centered(Vector2i(850, 600))
		)
		content.add_child(import_btn)
	var controls_title := Label.new()
	controls_title.text = "УПРАВЛЕНИЕ"
	controls_title.modulate = UiTheme.COL_GOLD
	controls_title.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	content.add_child(controls_title)

	var controls_panel := PanelContainer.new()
	controls_panel.custom_minimum_size = Vector2(720, 230)
	UiTheme.style_panel(controls_panel, Color(0.06, 0.09, 0.14, 0.85), UiTheme.COL_BORDER, 8)
	content.add_child(controls_panel)

	var controls_scroll := ScrollContainer.new()
	controls_scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	controls_panel.add_child(controls_scroll)

	var controls_list := VBoxContainer.new()
	controls_list.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	controls_list.add_theme_constant_override("separation", 6)
	controls_scroll.add_child(controls_list)

	var bindings: Array[Array] = [
		["ПКМ по клетке", "Поставить стену"],
		["ЛКМ по клетке / руне", "Поставить башню на стену или выбрать объект"],
		["Alt (удерживать)", "Показать ауры всех башен и рецептов"],
		["Пробел (Space)", "Запустить следующую волну"],
		["F", "Переключить скорость боя (x1 / x2 / x3 / x5)"],
		["1 — 9", "Выбрать руну из руки"],
		["R", "Открыть / закрыть книгу рун и рецептов"],
		["V", "Собрать орду для соперника (режим Versus)"],
		["Tab", "Посмотреть поле соперника во время волны (Versus)"],
		["Esc", "Пауза / закрыть открытое окно"],
	]
	for pair: Array in bindings:
		var line := HBoxContainer.new()
		line.add_theme_constant_override("separation", 12)
		controls_list.add_child(line)

		var key_lbl := Label.new()
		key_lbl.text = str(pair[0])
		key_lbl.custom_minimum_size.x = 240
		key_lbl.add_theme_font_size_override("font_size", 18)
		key_lbl.modulate = UiTheme.COL_GOLD
		line.add_child(key_lbl)

		var desc_lbl := Label.new()
		desc_lbl.text = str(pair[1])
		desc_lbl.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		desc_lbl.add_theme_font_size_override("font_size", 18)
		desc_lbl.modulate = UiTheme.COL_TEXT
		line.add_child(desc_lbl)

	var back := Button.new()
	back.text = "Назад [Esc]"
	back.custom_minimum_size.y = 52
	UiTheme.style_button(back, true)
	back.pressed.connect(queue_free)
	content.add_child(back)
	for control in content.get_children():
		if control == title:
			control.add_theme_font_size_override("font_size", 32)
		elif control == controls_title:
			control.add_theme_font_size_override("font_size", 24)
		elif control != controls_panel:
			control.add_theme_font_size_override("font_size", 21)

func _selected() -> int:
	return clampi(int(SaveManager.data["settings"].get("resolution", 4)), 0, rows.get_child_count() - 1)

func _refresh() -> void:
	picker.text = "Разрешение    %s    ▾" % GameData.RESOLUTIONS[_selected()][0]
	for row in rows.get_children():
		UiTheme.style_button(row, row.get_index() == _selected())

func _toggle_choices() -> void:
	choices.visible = not choices.visible
	if choices.visible:
		choices.position = picker.global_position + Vector2(0, picker.size.y)
		choices.size.x = picker.size.x
		choices.set_deferred("scroll_vertical", maxi(0, _selected() - VISIBLE_ROWS + 1) * ROW_H)

func _input(event: InputEvent) -> void:
	if event is InputEventKey and event.pressed and not event.echo and event.keycode == KEY_ESCAPE:
		get_viewport().set_input_as_handled()
		if choices.visible:
			choices.hide()
		else:
			queue_free()
	elif choices.visible and event is InputEventMouseButton and event.pressed and event.button_index == MOUSE_BUTTON_LEFT:
		if not choices.get_global_rect().has_point(event.position) and not picker.get_global_rect().has_point(event.position):
			choices.hide()
			get_viewport().set_input_as_handled()
