class_name PauseMenu
extends Control

signal resumed
signal restart_requested
signal main_menu_requested

func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	z_index = 100

	var bg := Panel.new()
	bg.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	UiTheme.style_panel(bg, Color(0.05, 0.07, 0.11, 0.85), Color.TRANSPARENT, 0)
	add_child(bg)
	var frame := TextureRect.new()
	frame.position = Vector2(590, 190)
	frame.size = Vector2(740, 700)
	frame.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	frame.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	frame.mouse_filter = Control.MOUSE_FILTER_IGNORE
	frame.modulate = Color(1, 1, 1, 0.88)
	frame.texture = load("res://assets/images/menu-frame.png")
	add_child(frame)

	var box := PanelContainer.new()
	box.position = Vector2(1920 * 0.5 - 200, 1080 * 0.5 - 230)
	box.size = Vector2(400, 460)
	UiTheme.style_panel(box, UiTheme.COL_PANEL_DARK, UiTheme.COL_GOLD, 12)
	add_child(box)

	var vbox := VBoxContainer.new()
	vbox.alignment = BoxContainer.ALIGNMENT_CENTER
	vbox.add_theme_constant_override("separation", 14)
	box.add_child(vbox)

	var title := Label.new()
	title.text = "ПАУЗА"
	title.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	title.add_theme_font_size_override("font_size", 34)
	title.modulate = UiTheme.COL_GOLD
	vbox.add_child(title)

	_add_btn(vbox, "Продолжить [ESC]", close_pause, true)
	if not NetworkManager.is_mp:
		_add_btn(vbox, "Начать заново", func():
			get_tree().paused = false
			emit_signal("restart_requested")
		)
	_add_btn(vbox, "Главное меню", func():
		get_tree().paused = false
		emit_signal("main_menu_requested")
	)
	_add_btn(vbox, "Выход из игры", func(): get_tree().quit())

func _add_btn(parent: Control, txt: String, cb: Callable, accent := false) -> void:
	var b := Button.new()
	b.text = txt
	b.custom_minimum_size = Vector2(340, 52)
	b.add_theme_font_size_override("font_size", 21)
	UiTheme.style_menu_button(b, accent)
	b.pressed.connect(func():
		AudioManager.play_sfx("click", 80, 0.4)
		cb.call()
	)
	parent.add_child(b)

func close_pause() -> void:
	get_tree().paused = false
	emit_signal("resumed")
	queue_free()

func _input(event: InputEvent) -> void:
	if event is InputEventKey and event.pressed and not event.echo and event.keycode == KEY_ESCAPE:
		get_viewport().set_input_as_handled()
		close_pause()
