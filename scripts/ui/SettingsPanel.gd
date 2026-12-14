extends Control

signal imported

const ROW_H := 44
const VISIBLE_ROWS := 6
const CONTROL_BINDINGS: Array[Array] = [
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

var picker := Button.new()
var choices := ScrollContainer.new()
var rows := VBoxContainer.new()
var allow_import := false
var _controls_open := false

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
	content.add_theme_constant_override("separation", 18)
	frame.add_child(content)

	var title := Label.new()
	title.text = "НАСТРОЙКИ"
	title.modulate = UiTheme.COL_GOLD
	title.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	title.add_theme_font_size_override("font_size", 32)
	content.add_child(title)

	var controls_toggle_btn := Button.new()
	controls_toggle_btn.text = "Управление"
	controls_toggle_btn.custom_minimum_size = Vector2(280, 46)
	controls_toggle_btn.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	controls_toggle_btn.add_theme_font_size_override("font_size", 20)
	UiTheme.style_button(controls_toggle_btn)
	content.add_child(controls_toggle_btn)

	var settings_scroll := ScrollContainer.new()
	settings_scroll.size_flags_vertical = Control.SIZE_EXPAND_FILL
	settings_scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	content.add_child(settings_scroll)

	var settings_box := VBoxContainer.new()
	settings_box.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	settings_box.size_flags_vertical = Control.SIZE_EXPAND_FILL
	settings_box.alignment = BoxContainer.ALIGNMENT_CENTER
	settings_box.add_theme_constant_override("separation", 20)
	settings_scroll.add_child(settings_box)

	picker.name = "Resolution"
	picker.custom_minimum_size.y = 48
	UiTheme.style_button(picker)
	picker.pressed.connect(_toggle_choices)
	settings_box.add_child(picker)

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

	_add_slider_setting(settings_box, "Громкость музыки", AudioManager.music_volume, func(val: float) -> void:
		AudioManager.set_music_volume(val)
		SaveManager.data["settings"]["music_volume"] = val
		SaveManager.save_game()
	)
	_add_slider_setting(settings_box, "Громкость звуков", AudioManager.sfx_volume, func(val: float) -> void:
		AudioManager.sfx_volume = val
		SaveManager.data["settings"]["sfx_volume"] = val
		SaveManager.save_game()
	)
	_add_action_button(settings_box, "Переключить полный экран", func(_btn: Button) -> void:
		var is_fs := DisplayServer.window_get_mode() == DisplayServer.WINDOW_MODE_FULLSCREEN
		SaveManager.data["settings"]["fullscreen"] = not is_fs
		SaveManager.apply_display_settings()
		SaveManager.save_game()
	)

	if allow_import:
		_add_action_button(settings_box, "Импортировать прогресс Pygame (save.json)", func(btn: Button) -> void:
			var dialog := FileDialog.new()
			dialog.access = FileDialog.ACCESS_FILESYSTEM
			dialog.file_mode = FileDialog.FILE_MODE_OPEN_FILE
			dialog.add_filter("*.json", "Сохранение Pygame")
			add_child(dialog)
			dialog.file_selected.connect(func(path: String):
				var success := SaveManager.import_pygame_save(path)
				btn.text = "Прогресс импортирован" if success else "Не удалось прочитать сохранение"
				if success:
					imported.emit()
				dialog.queue_free()
			)
			dialog.canceled.connect(dialog.queue_free)
			dialog.popup_centered(Vector2i(850, 600))
		)

	var controls_panel := _build_controls_view()
	controls_panel.visible = false
	content.add_child(controls_panel)

	controls_toggle_btn.pressed.connect(func() -> void:
		AudioManager.play_sfx("click", 80, 0.4)
		choices.hide()
		_controls_open = not _controls_open
		settings_scroll.visible = not _controls_open
		controls_panel.visible = _controls_open
		title.text = "УПРАВЛЕНИЕ" if _controls_open else "НАСТРОЙКИ"
		controls_toggle_btn.text = "◀ К настройкам" if _controls_open else "Управление"
		UiTheme.style_button(controls_toggle_btn, _controls_open)
	)

	var back := Button.new()
	back.text = "Назад [Esc]"
	back.custom_minimum_size.y = 52
	back.add_theme_font_size_override("font_size", 21)
	UiTheme.style_button(back, true)
	back.pressed.connect(queue_free)
	content.add_child(back)

func _add_slider_setting(parent: Control, label_prefix: String, initial_val: float, on_changed: Callable) -> void:
	var lbl := Label.new()
	lbl.text = "%s: %d%%" % [label_prefix, int(initial_val * 100)]
	lbl.add_theme_font_size_override("font_size", 21)
	parent.add_child(lbl)

	var slider := HSlider.new()
	slider.min_value = 0.0
	slider.max_value = 1.0
	slider.step = 0.05
	slider.value = initial_val
	slider.custom_minimum_size = Vector2(450, 32)
	slider.value_changed.connect(func(val: float) -> void:
		lbl.text = "%s: %d%%" % [label_prefix, int(val * 100)]
		on_changed.call(val)
	)
	parent.add_child(slider)

func _add_action_button(parent: Control, caption: String, on_pressed: Callable) -> Button:
	var btn := Button.new()
	btn.text = caption
	btn.custom_minimum_size = Vector2(360, 48)
	btn.add_theme_font_size_override("font_size", 21)
	UiTheme.style_button(btn)
	btn.pressed.connect(func() -> void:
		AudioManager.play_sfx("click", 80, 0.4)
		on_pressed.call(btn)
	)
	parent.add_child(btn)
	return btn

func _build_controls_view() -> PanelContainer:
	var panel := PanelContainer.new()
	panel.size_flags_vertical = Control.SIZE_EXPAND_FILL
	UiTheme.style_panel(panel, Color(0.06, 0.09, 0.14, 0.85), UiTheme.COL_BORDER, 8)

	var scroll := ScrollContainer.new()
	scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	panel.add_child(scroll)

	var list := VBoxContainer.new()
	list.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	list.add_theme_constant_override("separation", 12)
	scroll.add_child(list)

	for pair: Array in CONTROL_BINDINGS:
		var line := HBoxContainer.new()
		line.add_theme_constant_override("separation", 14)
		list.add_child(line)

		var key_lbl := Label.new()
		key_lbl.text = str(pair[0])
		key_lbl.custom_minimum_size.x = 240
		key_lbl.add_theme_font_size_override("font_size", 19)
		key_lbl.modulate = UiTheme.COL_GOLD
		line.add_child(key_lbl)

		var desc_lbl := Label.new()
		desc_lbl.text = str(pair[1])
		desc_lbl.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		desc_lbl.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		desc_lbl.add_theme_font_size_override("font_size", 19)
		desc_lbl.modulate = UiTheme.COL_TEXT
		line.add_child(desc_lbl)

	return panel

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
