extends Control

const BATTLE_SCENE_PATH := "res://scenes/battle/Battle.tscn"

var _bg_rect: ColorRect
var _menu_card: PanelContainer
var _title_lbl: Label
var _main_view: Control
var _silver_label: Label
var _diff_lbl: Label
var _god_lbl: Label
var _desc_label: Label
var _patron_preview: Label

var _sub_screen: Control
var _modal_title: Label
var _modal_content: VBoxContainer
var _screen_art: TextureRect

func _ready() -> void:
	add_theme_font_override("font", UiTheme.ui_font())
	AudioManager.play_music("menu")
	_build_main_layout()
	_build_sub_screen()
	_refresh_header()

func _build_main_layout() -> void:
	_bg_rect = ColorRect.new()
	_bg_rect.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	_bg_rect.color = UiTheme.COL_BG
	add_child(_bg_rect)
	_add_art(self, "menu-hall.png", Vector2.ZERO, Vector2(1920, 1080), 0.72)

	_main_view = Control.new()
	_main_view.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	add_child(_main_view)
	_add_menu_atlas_slice(_main_view, Rect2(0, 0, 1254, 763), Vector2(63, 17), Vector2(476, 286))

	var silver_box := PanelContainer.new()
	silver_box.position = Vector2(1644, 28)
	UiTheme.style_panel(silver_box, UiTheme.COL_PANEL_DARK, UiTheme.COL_GOLD, 8)
	_main_view.add_child(silver_box)

	_silver_label = Label.new()
	_silver_label.add_theme_font_size_override("font_size", 22)
	_silver_label.modulate = UiTheme.COL_GOLD
	silver_box.add_child(_silver_label)

	_title_lbl = Label.new()
	_title_lbl.text = "ALE & RUNES"
	_title_lbl.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_title_lbl.position = Vector2(0, 75)
	_title_lbl.size = Vector2(1920, 64)
	_title_lbl.add_theme_font_size_override("font_size", 52)
	_title_lbl.modulate = UiTheme.COL_GOLD
	_title_lbl.visible = false
	_main_view.add_child(_title_lbl)

	var sub := Label.new()
	sub.text = "Защити таверну от тварей"
	sub.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	sub.position = Vector2(0, 145)
	sub.size = Vector2(1920, 36)
	sub.add_theme_font_size_override("font_size", 22)
	sub.modulate = UiTheme.COL_DIM
	sub.visible = false
	_main_view.add_child(sub)

	_menu_card = PanelContainer.new()
	_menu_card.position = Vector2(88, 326)
	_menu_card.size = Vector2(426, 650)
	UiTheme.style_panel(_menu_card, Color(0, 0, 0, 0), Color(0, 0, 0, 0), 0)
	_main_view.add_child(_menu_card)

	var vbox := VBoxContainer.new()
	vbox.alignment = BoxContainer.ALIGNMENT_CENTER
	vbox.add_theme_constant_override("separation", 12)
	_menu_card.add_child(vbox)

	_add_menu_btn(vbox, "Начать забег", _on_start_run, true)
	_add_menu_btn(vbox, "Мультиплеер (2 игрока)", func(): _open_multiplayer("create"))
	_diff_lbl = _add_selector_row(vbox, func(dir: int): _step_difficulty(dir))
	_god_lbl = _add_selector_row(vbox, func(dir: int): _step_patron(dir))

	_add_menu_btn(vbox, "Лавка", _open_shop)
	_add_menu_btn(vbox, "Бестиарий", func(): _open_bestiary("monsters"))
	_add_menu_btn(vbox, "Достижения", _open_achievements)
	_add_menu_btn(vbox, "Настройки", _open_settings)
	_add_menu_btn(vbox, "Выход", func(): get_tree().quit())

	_desc_label = Label.new()
	_desc_label.position = Vector2(45, 942)
	_desc_label.size = Vector2(510, 70)
	_desc_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_desc_label.add_theme_font_size_override("font_size", 19)
	_desc_label.modulate = UiTheme.COL_TEXT
	_main_view.add_child(_desc_label)

	var patron_panel := PanelContainer.new()
	patron_panel.position = Vector2(1202, 802)
	patron_panel.size = Vector2(580, 220)
	UiTheme.style_panel(patron_panel, Color(0.07, 0.10, 0.13, 0.90), UiTheme.COL_GOLD, 10)
	_main_view.add_child(patron_panel)
	var patron_box := VBoxContainer.new()
	patron_box.add_theme_constant_override("separation", 8)
	patron_panel.add_child(patron_box)
	_patron_preview = Label.new()
	_patron_preview.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_patron_preview.add_theme_font_size_override("font_size", 19)
	patron_box.add_child(_patron_preview)
	var patron_row := HBoxContainer.new()
	patron_row.alignment = BoxContainer.ALIGNMENT_CENTER
	patron_row.add_theme_constant_override("separation", 8)
	patron_box.add_child(patron_row)
	var god_index := 0
	for god_key: String in GameData.PATRON_GODS.keys():
		var god: Dictionary = GameData.PATRON_GODS[god_key]
		var god_btn := Button.new()
		god_btn.text = "×" if god_key == "none" else ""
		god_btn.tooltip_text = str(god.get("name", god_key))
		god_btn.custom_minimum_size = Vector2(58, 52)
		god_btn.add_theme_font_size_override("font_size", 24)
		god_btn.add_theme_color_override("font_color", god.get("color", UiTheme.COL_TEXT))
		god_btn.add_theme_color_override("font_hover_color", Color.WHITE)
		UiTheme.style_button(god_btn, god_key == MatchState.patron_god)
		if god_key != "none":
			var god_icon := TextureRect.new()
			god_icon.position = Vector2(8, 5)
			god_icon.size = Vector2(42, 42)
			god_icon.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
			god_icon.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
			god_icon.mouse_filter = Control.MOUSE_FILTER_IGNORE
			god_icon.texture = _load_divine_icon(god_index)
			god_btn.add_child(god_icon)
			god_index += 1
		var selected_key := god_key
		god_btn.pressed.connect(func():
			MatchState.patron_god = selected_key
			AudioManager.play_sfx("click", 80, 0.4)
			_refresh_header()
		)
		patron_row.add_child(god_btn)

func _add_menu_atlas_slice(parent: Node, region: Rect2, pos: Vector2, dimensions: Vector2) -> TextureRect:
	var art := TextureRect.new()
	art.position = pos
	art.size = dimensions
	art.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	art.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT
	art.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var path := "res://assets/images/menu-art.png"
	if ResourceLoader.exists(path):
		var atlas := AtlasTexture.new()
		atlas.atlas = load(path)
		atlas.region = region
		art.texture = atlas
	parent.add_child(art)
	return art

func _add_art(parent: Node, filename: String, pos: Vector2, dimensions: Vector2, opacity: float = 1.0) -> TextureRect:
	var art := TextureRect.new()
	art.position = pos
	art.size = dimensions
	art.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	art.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_COVERED
	art.mouse_filter = Control.MOUSE_FILTER_IGNORE
	art.modulate.a = opacity
	var path := "res://assets/images/" + filename
	if ResourceLoader.exists(path):
		art.texture = load(path)
	parent.add_child(art)
	return art

func _add_menu_btn(parent: Control, text: String, callback: Callable, accent := false) -> Button:
	var btn := Button.new()
	btn.text = text
	btn.custom_minimum_size = Vector2(410, 56)
	btn.add_theme_font_size_override("font_size", 22)
	UiTheme.style_menu_button(btn, accent)
	btn.pressed.connect(func():
		AudioManager.play_sfx("click", 80, 0.4)
		callback.call()
	)
	parent.add_child(btn)
	return btn
func _add_selector_row(parent: Control, on_step: Callable) -> Label:
	var row := HBoxContainer.new()
	row.custom_minimum_size = Vector2(410, 56)
	row.add_theme_constant_override("separation", 8)
	parent.add_child(row)

	var prev_btn := Button.new()
	prev_btn.text = "◀"
	prev_btn.custom_minimum_size = Vector2(52, 56)
	UiTheme.style_button(prev_btn)
	prev_btn.pressed.connect(func():
		AudioManager.play_sfx("click", 80, 0.4)
		on_step.call(-1)
	)
	row.add_child(prev_btn)

	var lbl := Label.new()
	lbl.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	lbl.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	lbl.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	lbl.add_theme_font_size_override("font_size", 20)
	row.add_child(lbl)

	var next_btn := Button.new()
	next_btn.text = "▶"
	next_btn.custom_minimum_size = Vector2(52, 56)
	UiTheme.style_button(next_btn)
	next_btn.pressed.connect(func():
		AudioManager.play_sfx("click", 80, 0.4)
		on_step.call(1)
	)
	row.add_child(next_btn)
	return lbl

func _refresh_header() -> void:
	_silver_label.text = "Серебро: %d" % int(SaveManager.data.get("silver", 0))
	var d_cfg: Dictionary = GameData.DIFFICULTY_MODES.get(MatchState.difficulty, {})
	_diff_lbl.text = "Режим: %s" % d_cfg.get("name", "Обычный")
	var g_cfg: Dictionary = GameData.PATRON_GODS.get(MatchState.patron_god, {})
	_god_lbl.text = "Бог: %s" % g_cfg.get("name", "Без покровителя")
	_god_lbl.modulate = g_cfg.get("color", UiTheme.COL_TEXT)
	if is_instance_valid(_patron_preview):
		_patron_preview.text = "ПОКРОВИТЕЛЬ  ·  %s\n%s" % [g_cfg.get("name", "Без покровителя"), g_cfg.get("bonus_text", "")]
		_patron_preview.modulate = g_cfg.get("color", UiTheme.COL_TEXT)

	var lines: Array[String] = [str(d_cfg.get("desc", ""))]
	if MatchState.patron_god != "none":
		lines.append("%s: +%s | -%s" % [g_cfg.get("name", ""), g_cfg.get("bonus_text", ""), g_cfg.get("malus_text", "")])
	_desc_label.text = "\n".join(lines)
	MenuVisualDirector.apply_theme(_bg_rect, _menu_card, _title_lbl, MatchState.difficulty, MatchState.patron_god)

func _on_start_run() -> void:
	NetworkManager.disconnect_net()
	_launch_battle_scene()

func _launch_battle_scene() -> void:
	SaveManager.evaluate_achievements()
	MatchState.reset_for_new_run()
	var bonuses: Dictionary = SaveManager.get_upgrade_bonuses()
	var allowed := SaveManager.get_unlocked_runes_list()
	MatchState.hand_runes = RuneManager.generate_hand(1, int(bonuses.get("extra_rune", 0)), int(bonuses.get("rune_luck", 0)), allowed)
	get_tree().change_scene_to_file(BATTLE_SCENE_PATH)

func _step_difficulty(dir: int) -> void:
	var keys: Array = GameData.DIFFICULTY_MODES.keys()
	var idx: int = posmod(keys.find(MatchState.difficulty) + dir, keys.size())
	MatchState.difficulty = str(keys[idx])
	_refresh_header()

func _step_patron(dir: int) -> void:
	var keys: Array = GameData.PATRON_GODS.keys()
	var idx: int = posmod(keys.find(MatchState.patron_god) + dir, keys.size())
	MatchState.patron_god = str(keys[idx])
	_refresh_header()

func _make_card_style(bg_col: Color, border_col: Color, border_w: int = 2) -> StyleBoxFlat:
	var sb := StyleBoxFlat.new()
	sb.bg_color = bg_col
	sb.border_color = border_col
	sb.set_border_width_all(border_w)
	sb.set_corner_radius_all(8)
	sb.set_content_margin_all(12)
	return sb

func _load_icon_texture(candidates: Array[String]) -> Texture2D:
	for path in candidates:
		if ResourceLoader.exists(path):
			return load(path)
	return null

func _load_shop_icon(key: String) -> Texture2D:
	var keys := ["strong_tavern", "ases_endurance", "ancestors_wrath", "rune_wisdom", "stone_masonry", "rune_bastion", "rich_hand", "coin", "purse"]
	var index := keys.find(key)
	if index < 0 or not ResourceLoader.exists("res://assets/images/shop-icons.png"):
		return null
	var atlas := load("res://assets/images/shop-icons.png") as Texture2D
	var col := index % 3
	var row := index / 3
	var y_starts := [0, 398, 829]
	var y_ends := [395, 823, 1254]
	var tile_w := atlas.get_width() / 3.0
	var tex := AtlasTexture.new()
	tex.atlas = atlas
	tex.region = Rect2(col * tile_w, y_starts[row], tile_w, y_ends[row] - y_starts[row])
	return tex

func _load_divine_icon(index: int) -> Texture2D:
	var path := "res://assets/images/divine-gifts.png"
	if not ResourceLoader.exists(path):
		return null
	var atlas := load(path) as Texture2D
	var side := atlas.get_width() / 4.0
	var tex := AtlasTexture.new()
	tex.atlas = atlas
	tex.region = Rect2((index % 4) * side, (index / 4) * side, side, side)
	return tex

func _load_monster_icon(mkey: String) -> Texture2D:
	var animated := EnemyVisual.texture_for(mkey, 0, "idle")
	if animated != null:
		return animated
	var single := _load_icon_texture([
		"res://assets/images/%s-v2.png" % mkey,
		"res://assets/images/%s.png" % mkey,
	])
	if single != null:
		return single

	for suffix in ["-sheet-v2.png", "-sheet.png"]:
		var sheet_path := "res://assets/images/%s%s" % [mkey, suffix]
		if ResourceLoader.exists(sheet_path):
			var sheet_tex := load(sheet_path) as Texture2D
			if sheet_tex != null:
				var atlas := AtlasTexture.new()
				atlas.atlas = sheet_tex
				var tsize := sheet_tex.get_size()
				atlas.region = Rect2(0.0, 0.0, tsize.x / 4.0, tsize.y / 4.0)
				return atlas
	# В Pygame для крыс используется нарисованный силуэт. В Godot оставляем
	# читаемую костяную иконку вместо пустой карточки до появления PNG крысы.
	if mkey in ["small_rat", "big_rat"] and ResourceLoader.exists("res://assets/images/skeleton-sheet.png"):
		var fallback := AtlasTexture.new()
		fallback.atlas = load("res://assets/images/skeleton-sheet.png")
		var size := fallback.atlas.get_size()
		fallback.region = Rect2(0, 0, size.x / 4.0, size.y / 4.0)
		return fallback
	return null

func _build_sub_screen() -> void:
	_sub_screen = Control.new()
	_sub_screen.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	_sub_screen.visible = false
	add_child(_sub_screen)
	_screen_art = _add_art(_sub_screen, "menu-hall.png", Vector2.ZERO, Vector2(1920, 1080), 0.45)
	_add_art(_sub_screen, "menu-frame.png", Vector2(120, 80), Vector2(1680, 920), 0.92)

	_modal_title = Label.new()
	_modal_title.position = Vector2(0, 32)
	_modal_title.size = Vector2(1920, 50)
	_modal_title.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_modal_title.add_theme_font_size_override("font_size", 36)
	_modal_title.modulate = UiTheme.COL_GOLD
	_sub_screen.add_child(_modal_title)

	var frame := PanelContainer.new()
	frame.position = Vector2(180, 100)
	frame.size = Vector2(1560, 870)
	UiTheme.style_panel(frame, Color(0.03, 0.05, 0.08, 0.84), Color("#a97d46"), 4)
	_sub_screen.add_child(frame)

	var scroll := ScrollContainer.new()
	scroll.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	scroll.size_flags_vertical = Control.SIZE_EXPAND_FILL
	frame.add_child(scroll)

	_modal_content = VBoxContainer.new()
	_modal_content.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_modal_content.add_theme_constant_override("separation", 12)
	scroll.add_child(_modal_content)

	var close_btn := Button.new()
	close_btn.text = "Назад в меню [ESC]"
	close_btn.position = Vector2(1920 * 0.5 - 140, 995)
	close_btn.size = Vector2(280, 52)
	close_btn.add_theme_font_size_override("font_size", 21)
	UiTheme.style_menu_button(close_btn)
	close_btn.pressed.connect(_close_sub_screen)
	_sub_screen.add_child(close_btn)

func _close_sub_screen() -> void:
	AudioManager.play_sfx("click", 80, 0.4)
	if NetworkManager.is_mp:
		NetworkManager.disconnect_net()
	_sub_screen.visible = false
	_main_view.visible = true
	_refresh_header()

func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventKey and event.pressed and event.keycode == KEY_ESCAPE and _sub_screen.visible:
		_close_sub_screen()

func _clear_modal(title: String) -> void:
	_modal_title.text = title
	for ch in _modal_content.get_children():
		ch.queue_free()
	_main_view.visible = false
	_sub_screen.visible = true

func _open_shop() -> void:
	_clear_modal("ЛАВКА   |   Серебро: %d" % int(SaveManager.data.get("silver", 0)))
	_screen_art.texture = load("res://assets/images/shop-hall.png")
	var upgrades: Dictionary = SaveManager.data.get("upgrades", {})

	var grid := GridContainer.new()
	grid.columns = 2
	grid.add_theme_constant_override("h_separation", 20)
	grid.add_theme_constant_override("v_separation", 14)
	_modal_content.add_child(grid)

	for ukey: String in GameData.UPGRADES.keys():
		var cfg: Dictionary = GameData.UPGRADES[ukey]
		var cur_lvl: int = int(upgrades.get(ukey, 0))
		var max_lvl: int = int(cfg["max_level"])
		var price: int = SaveManager.get_upgrade_price(ukey)

		var card := PanelContainer.new()
		card.custom_minimum_size = Vector2(720, 88)
		card.add_theme_stylebox_override("panel", _make_card_style(Color("#182230"), Color("#566d82"), 2))
		grid.add_child(card)

		var row := HBoxContainer.new()
		row.add_theme_constant_override("separation", 16)
		card.add_child(row)
		var icon := TextureRect.new()
		icon.custom_minimum_size = Vector2(72, 72)
		icon.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
		icon.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
		icon.texture = _load_shop_icon(ukey)
		row.add_child(icon)

		var info := Label.new()
		info.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		info.add_theme_font_size_override("font_size", 18)
		info.text = "%s   [%d / %d]\n%s" % [cfg["name"], cur_lvl, max_lvl, cfg["desc"]]
		row.add_child(info)

		var buy_btn := Button.new()
		buy_btn.custom_minimum_size = Vector2(180, 50)
		buy_btn.add_theme_font_size_override("font_size", 18)
		if price < 0:
			buy_btn.text = "MAX"
			buy_btn.disabled = true
		else:
			buy_btn.text = "Купить (%d)" % price
			buy_btn.disabled = int(SaveManager.data.get("silver", 0)) < price
			var k := ukey
			buy_btn.pressed.connect(func():
				if SaveManager.buy_upgrade(k):
					AudioManager.play_sfx("coin", 0, 0.6)
					_refresh_header()
					_open_shop()
			)
		row.add_child(buy_btn)

	var m_hdr := Label.new()
	m_hdr.text = "\nОткрытие новых врагов в забегах:"
	m_hdr.add_theme_font_size_override("font_size", 24)
	m_hdr.modulate = Color("#dab770")
	_modal_content.add_child(m_hdr)

	var m_grid := GridContainer.new()
	m_grid.columns = 2
	m_grid.add_theme_constant_override("h_separation", 20)
	m_grid.add_theme_constant_override("v_separation", 14)
	_modal_content.add_child(m_grid)

	for mkey: String in GameData.UNLOCKABLE_MONSTERS.keys():
		var mcfg: Dictionary = GameData.UNLOCKABLE_MONSTERS[mkey]
		var mname: String = GameData.enemy_types.get(mkey, {}).get("name", mkey)
		var unlocked: bool = SaveManager.is_monster_unlocked(mkey)
		var price: int = int(mcfg["price"])

		var card := PanelContainer.new()
		card.custom_minimum_size = Vector2(720, 84)
		card.add_theme_stylebox_override("panel", _make_card_style(Color("#1c2b26") if unlocked else Color("#182230"), Color("#78e68c") if unlocked else Color("#566d82"), 2))
		m_grid.add_child(card)

		var mrow := HBoxContainer.new()
		mrow.add_theme_constant_override("separation", 16)
		card.add_child(mrow)
		var monster_icon := TextureRect.new()
		monster_icon.custom_minimum_size = Vector2(68, 68)
		monster_icon.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
		monster_icon.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
		monster_icon.texture = _load_monster_icon(mkey)
		mrow.add_child(monster_icon)

		var minfo := Label.new()
		minfo.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		minfo.add_theme_font_size_override("font_size", 18)
		minfo.text = "%s\n%s" % [mname, mcfg["hint"]]
		mrow.add_child(minfo)

		var mbtn := Button.new()
		mbtn.custom_minimum_size = Vector2(180, 48)
		mbtn.add_theme_font_size_override("font_size", 17)
		if unlocked:
			mbtn.text = "ОТКРЫТО"
			mbtn.disabled = true
		else:
			mbtn.text = "Открыть (%d)" % price
			mbtn.disabled = int(SaveManager.data.get("silver", 0)) < price
			var mk := mkey
			mbtn.pressed.connect(func():
				if SaveManager.buy_monster_unlock(mk):
					AudioManager.play_sfx("coin", 0, 0.6)
					_refresh_header()
					_open_shop()
			)
		mrow.add_child(mbtn)

func _open_bestiary(tab: String) -> void:
	_clear_modal("БЕСТИАРИЙ")
	_screen_art.texture = load("res://assets/images/bestiary-book.png")

	var tabs_bar := HBoxContainer.new()
	tabs_bar.alignment = BoxContainer.ALIGNMENT_CENTER
	tabs_bar.add_theme_constant_override("separation", 16)
	_modal_content.add_child(tabs_bar)

	for pair in [["Монстры", "monsters"], ["Башни и Рецепты", "towers"], ["Боги", "gods"]]:
		var tbtn := Button.new()
		tbtn.text = pair[0]
		tbtn.custom_minimum_size = Vector2(230, 46)
		tbtn.add_theme_font_size_override("font_size", 19)
		if tab == pair[1]:
			tbtn.modulate = Color("#dab770")
		var tkey: String = pair[1]
		tbtn.pressed.connect(func():
			AudioManager.play_sfx("click", 80, 0.4)
			_open_bestiary(tkey)
		)
		tabs_bar.add_child(tbtn)

	if tab == "monsters":
		var regular: Array[Dictionary] = []
		var bosses: Array[Dictionary] = []
		for key: String in GameData.enemy_types.keys():
			var d: Dictionary = GameData.enemy_types[key].duplicate()
			d["key"] = key
			if d.get("is_boss", false) or key in GameData.boss_types:
				bosses.append(d)
			else:
				regular.append(d)

		regular.sort_custom(func(a, b): return float(a.get("hp", 0)) < float(b.get("hp", 0)))
		bosses.sort_custom(func(a, b): return float(a.get("hp", 0)) < float(b.get("hp", 0)))

		_add_bestiary_cards_grid("Обычные монстры", regular, "monster")
		_add_bestiary_cards_grid("Боссы", bosses, "monster")

	elif tab == "towers":
		var runes_list: Array[Dictionary] = []
		for rname: String in GameData.RUNES_CONFIG.keys():
			var d: Dictionary = GameData.RUNES_CONFIG[rname].duplicate()
			d["key"] = rname
			d["name"] = "Руна: " + rname
			runes_list.append(d)
		_add_bestiary_cards_grid("Руны (ур. 1–5)", runes_list, "rune")

		var rec_list: Array[Dictionary] = []
		for rkey: String in GameData.RECIPES.keys():
			var d: Dictionary = GameData.RECIPES[rkey].duplicate()
			d["key"] = rkey
			rec_list.append(d)
		_add_bestiary_cards_grid("Рецепты башен", rec_list, "recipe")

	elif tab == "gods":
		var gods_grid := GridContainer.new()
		gods_grid.columns = 2
		gods_grid.add_theme_constant_override("h_separation", 20)
		gods_grid.add_theme_constant_override("v_separation", 16)
		_modal_content.add_child(gods_grid)

		for gkey: String in GameData.PATRON_GODS.keys():
			if gkey == "none":
				continue
			var g: Dictionary = GameData.PATRON_GODS[gkey]
			var card := PanelContainer.new()
			card.custom_minimum_size = Vector2(720, 110)
			card.add_theme_stylebox_override("panel", _make_card_style(Color("#182230"), g.get("color", Color("#dab770")), 2))
			gods_grid.add_child(card)

			var lbl := Label.new()
			lbl.add_theme_font_size_override("font_size", 19)
			lbl.text = "%s\n+ %s\n- %s" % [g["name"], g["bonus_text"], g["malus_text"]]
			card.add_child(lbl)

func _add_bestiary_cards_grid(sec_title: String, list: Array[Dictionary], kind: String) -> void:
	var hdr := Label.new()
	hdr.text = "\n" + sec_title
	hdr.add_theme_font_size_override("font_size", 24)
	hdr.modulate = Color("#dab770")
	_modal_content.add_child(hdr)

	var grid := GridContainer.new()
	grid.columns = 4
	grid.add_theme_constant_override("h_separation", 16)
	grid.add_theme_constant_override("v_separation", 14)
	_modal_content.add_child(grid)

	for item in list:
		var key: String = str(item.get("key", ""))
		var border_col: Color = item.get("color", Color("#64829c")) if typeof(item.get("color")) == TYPE_COLOR else Color("#64829c")

		var card := PanelContainer.new()
		card.custom_minimum_size = Vector2(355, 118)
		card.add_theme_stylebox_override("panel", _make_card_style(Color("#182230"), border_col, 2))
		grid.add_child(card)

		var hbox := HBoxContainer.new()
		hbox.add_theme_constant_override("separation", 14)
		card.add_child(hbox)

		var tex: Texture2D = null
		if kind == "monster":
			tex = _load_monster_icon(key)
		elif kind == "rune":
			tex = TowerVisual.rune_texture(str(item.get("kind", "uruz")), 1)
		else:
			tex = _load_icon_texture(["res://assets/images/tower-%s.png" % key])


		var icon := TextureRect.new()
		icon.custom_minimum_size = Vector2(68, 68)
		icon.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
		icon.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
		icon.texture = tex
		hbox.add_child(icon)

		var info := Label.new()
		info.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		info.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		info.add_theme_font_size_override("font_size", 15)

		if kind == "monster":
			var ab_arr: Array = item.get("abilities", [])
			var ab_str := ", ".join(PackedStringArray(ab_arr)) if not ab_arr.is_empty() else "нет"
			info.text = "%s\nHP: %s | Ск: %s | Награда: %s\nАбилки: %s" % [
				item.get("name", key), str(item.get("hp", 0)), str(item.get("speed", 0)), str(item.get("reward", 0)), ab_str
			]
		elif kind == "rune":
			var st1: Dictionary = item["levels"][1]
			info.text = "%s\nУр.1: урон %s | рад. %s\n%s" % [
				item.get("name", key), str(st1.get("damage", "—")), str(st1.get("range", 0)), item.get("effect_desc", "")
			]
			for level in range(2, 6):
				var stats: Dictionary = item["levels"][level]
				info.text += "\nУр.%d: урон %s | рад. %s | атак/с %s" % [level, str(stats.get("damage", "—")), str(stats.get("range", 0)), str(stats.get("attack_speed", "—"))]
		else:
			var runes_str := ", ".join(PackedStringArray(item.get("rune_types", [])))
			info.text = "%s\nУрон: %s | Рад: %s\nСборка: %s" % [
				item.get("name", key), str(item.get("damage", 0)), str(item.get("range", 0)), runes_str
			]
		hbox.add_child(info)

func _open_achievements() -> void:
	_screen_art.texture = load("res://assets/images/run-results.png")
	SaveManager.evaluate_achievements()
	_clear_modal("ДОСТИЖЕНИЯ")
	var done_list: Array = SaveManager.data.get("unlocked_achievements", [])

	var grid := GridContainer.new()
	grid.columns = 2
	grid.add_theme_constant_override("h_separation", 20)
	grid.add_theme_constant_override("v_separation", 14)
	_modal_content.add_child(grid)

	for ach_id: String in GameData.ACHIEVEMENTS.keys():
		var cfg: Dictionary = GameData.ACHIEVEMENTS[ach_id]
		var is_done: bool = ach_id in done_list
		var cur: int = mini(int(cfg["target"]), SaveManager.get_achievement_progress(ach_id))

		var card := PanelContainer.new()
		card.custom_minimum_size = Vector2(720, 92)
		card.add_theme_stylebox_override("panel", _make_card_style(Color("#1c2b26") if is_done else Color("#182230"), Color("#78e68c") if is_done else Color("#566d82"), 2))
		grid.add_child(card)

		var lbl := Label.new()
		lbl.add_theme_font_size_override("font_size", 17)
		lbl.modulate = Color("#aaffb9") if is_done else Color("#d2dce6")
		lbl.text = "%s%s — %s\nНаграда: %s   |   Прогресс: %d / %d" % [
			"✓ " if is_done else "",
			cfg["name"], cfg["desc"], cfg["reward_text"], cur, int(cfg["target"])
		]
		card.add_child(lbl)

func _open_settings() -> void:
	_screen_art.texture = load("res://assets/images/menu-hall.png")
	_clear_modal("НАСТРОЙКИ")
	var resolution_picker := OptionButton.new()
	for resolution in GameData.RESOLUTIONS:
		resolution_picker.add_item(str(resolution[0]))
	resolution_picker.select(clampi(int(SaveManager.data["settings"].get("resolution", 4)), 0, GameData.RESOLUTIONS.size() - 1))
	resolution_picker.item_selected.connect(func(index: int):
		SaveManager.data["settings"]["resolution"] = index
		SaveManager.apply_display_settings()
		SaveManager.save_game()
	)
	_modal_content.add_child(resolution_picker)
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
			_refresh_header()
			dialog.queue_free()
		)
		dialog.canceled.connect(dialog.queue_free)
		dialog.popup_centered(Vector2i(850, 600))
	)
	_modal_content.add_child(import_btn)

	var music_lbl := Label.new()
	music_lbl.text = "Громкость музыки: %d%%" % int(AudioManager.music_volume * 100)
	music_lbl.add_theme_font_size_override("font_size", 20)
	_modal_content.add_child(music_lbl)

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
	_modal_content.add_child(music_slider)

	var sfx_lbl := Label.new()
	sfx_lbl.text = "Громкость звуков: %d%%" % int(AudioManager.sfx_volume * 100)
	sfx_lbl.add_theme_font_size_override("font_size", 20)
	_modal_content.add_child(sfx_lbl)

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
	_modal_content.add_child(sfx_slider)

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
	_modal_content.add_child(fs_btn)
var _mp_ip_edit: LineEdit
var _mp_status_lbl: Label
var _mp_start_btn: Button
var _mp_lobbies_box: VBoxContainer

func _open_multiplayer(tab: String) -> void:
	_screen_art.texture = load("res://assets/images/menu-hall.png")
	_clear_modal("МУЛЬТИПЛЕЕР (Ваш IP: %s)" % NetworkManager.get_local_ip())
	if not NetworkManager.lobby_updated.is_connected(_on_mp_lobby_updated):
		NetworkManager.lobby_updated.connect(_on_mp_lobby_updated)
	if not NetworkManager.lobbies_discovered.is_connected(_on_mp_lobbies_discovered):
		NetworkManager.lobbies_discovered.connect(_on_mp_lobbies_discovered)
	if not NetworkManager.game_started.is_connected(_on_mp_game_started):
		NetworkManager.game_started.connect(_on_mp_game_started)

	var tabs := HBoxContainer.new()
	tabs.alignment = BoxContainer.ALIGNMENT_CENTER
	tabs.add_theme_constant_override("separation", 16)
	_modal_content.add_child(tabs)

	for pair in [["1. Создать лобби", "create"], ["2. Список лобби (LAN/VPN)", "list"], ["3. Подключиться по IP", "direct"]]:
		var b := Button.new()
		b.text = pair[0]
		b.custom_minimum_size = Vector2(280, 48)
		b.add_theme_font_size_override("font_size", 18)
		UiTheme.style_menu_button(b, tab == pair[1])
		var tk: String = pair[1]
		b.pressed.connect(func(): _open_multiplayer(tk))
		tabs.add_child(b)

	if tab == "create":
		var mode_row := HBoxContainer.new()
		mode_row.alignment = BoxContainer.ALIGNMENT_CENTER
		mode_row.add_theme_constant_override("separation", 20)
		_modal_content.add_child(mode_row)

		for mpair in [["Режим: Общая таверна (Co-op)", "coop"], ["Режим: Две таверны (PvP)", "versus"]]:
			var mb := Button.new()
			mb.text = mpair[0]
			mb.custom_minimum_size = Vector2(340, 52)
			mb.add_theme_font_size_override("font_size", 19)
			UiTheme.style_button(mb, NetworkManager.mp_mode == mpair[1])
			var mk: String = mpair[1]
			mb.pressed.connect(func():
				NetworkManager.mp_mode = mk
				_open_multiplayer("create")
			)
			mode_row.add_child(mb)

		var host_btn := Button.new()
		host_btn.text = "Открыть лобби (Хост)"
		host_btn.custom_minimum_size = Vector2(460, 56)
		host_btn.add_theme_font_size_override("font_size", 21)
		UiTheme.style_button(host_btn)
		host_btn.pressed.connect(func(): NetworkManager.start_host(NetworkManager.mp_mode))
		_modal_content.add_child(host_btn)

		_mp_start_btn = Button.new()
		_mp_start_btn.text = "Начать сетевую игру"
		_mp_start_btn.custom_minimum_size = Vector2(460, 58)
		_mp_start_btn.add_theme_font_size_override("font_size", 22)
		_mp_start_btn.disabled = not (NetworkManager.is_host and NetworkManager.peer_connected)
		UiTheme.style_button(_mp_start_btn, true)
		_mp_start_btn.pressed.connect(func(): NetworkManager.host_launch_match())
		_modal_content.add_child(_mp_start_btn)

	elif tab == "list":
		NetworkManager.start_discovery()
		var info := Label.new()
		info.text = "Поиск открытых лобби в локальной сети или Radmin VPN / Hamachi..."
		info.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		info.add_theme_font_size_override("font_size", 18)
		_modal_content.add_child(info)

		_mp_lobbies_box = VBoxContainer.new()
		_mp_lobbies_box.add_theme_constant_override("separation", 10)
		_modal_content.add_child(_mp_lobbies_box)

	elif tab == "direct":
		var ip_row := HBoxContainer.new()
		ip_row.alignment = BoxContainer.ALIGNMENT_CENTER
		ip_row.add_theme_constant_override("separation", 16)
		_modal_content.add_child(ip_row)

		_mp_ip_edit = LineEdit.new()
		_mp_ip_edit.text = "127.0.0.1"
		_mp_ip_edit.placeholder_text = "Введите IP хоста (например 26.x.x.x)"
		_mp_ip_edit.custom_minimum_size = Vector2(360, 52)
		_mp_ip_edit.add_theme_font_size_override("font_size", 20)
		ip_row.add_child(_mp_ip_edit)

		var join_btn := Button.new()
		join_btn.text = "Подключиться"
		join_btn.custom_minimum_size = Vector2(220, 52)
		join_btn.add_theme_font_size_override("font_size", 20)
		UiTheme.style_button(join_btn, true)
		join_btn.pressed.connect(func(): NetworkManager.join_server(_mp_ip_edit.text))
		ip_row.add_child(join_btn)

	_mp_status_lbl = Label.new()
	_mp_status_lbl.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_mp_status_lbl.add_theme_font_size_override("font_size", 20)
	_mp_status_lbl.modulate = UiTheme.COL_GOLD
	_mp_status_lbl.text = NetworkManager.status_text
	_modal_content.add_child(_mp_status_lbl)

func _on_mp_lobby_updated(txt: String, connected: bool) -> void:
	if is_instance_valid(_mp_status_lbl):
		_mp_status_lbl.text = txt
	if is_instance_valid(_mp_start_btn):
		_mp_start_btn.disabled = not (NetworkManager.is_host and connected)

func _on_mp_lobbies_discovered(list: Array[Dictionary]) -> void:
	if not is_instance_valid(_mp_lobbies_box):
		return
	for ch in _mp_lobbies_box.get_children():
		ch.queue_free()
	for lob in list:
		var btn := Button.new()
		var m_lbl := "Общая таверна" if lob["mode"] == "coop" else "Две таверны (PvP)"
		btn.text = "Подключиться к %s:%d  [%s]" % [lob["ip"], int(lob["port"]), m_lbl]
		btn.custom_minimum_size = Vector2(700, 54)
		btn.add_theme_font_size_override("font_size", 19)
		UiTheme.style_button(btn, true)
		var target_ip: String = lob["ip"]
		var target_port: int = int(lob["port"])
		btn.pressed.connect(func(): NetworkManager.join_server(target_ip, target_port))
		_mp_lobbies_box.add_child(btn)

func _on_mp_game_started(_mode_name: String) -> void:
	_launch_battle_scene()
