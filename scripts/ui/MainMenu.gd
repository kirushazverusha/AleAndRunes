extends Control

const BATTLE_SCENE_PATH := "res://scenes/battle/Battle.tscn"
const MENU_TRANSITION_MS := 240
const PATRON_ICONS := {"odin": 7, "thor": 15, "freya": 3, "loki": 12}

var _bg_rect: ColorRect
var _menu_card: PanelContainer
var _main_view: Control
var _start_btn: Button
var _silver_label: Label
var _diff_lbl: Label
var _god_lbl: Label
var _desc_label: Label
var _patron_preview: Label

var _sub_screen: Control
var _modal_title: Label
var _modal_content: VBoxContainer
var _screen_art: TextureRect
var _modal_frame: PanelContainer
var _transition: Tween
var _index: VBoxContainer
var _entry_icon: TextureRect
var _entry_text: RichTextLabel
var _rune_lvl_bar: HBoxContainer
var _rune_lvl_lbl: Label
var _bestiary_rune_key := ""
var _bestiary_rune_lvl := 1
var _pinned_button: Button
var _patron_buttons := {}


const ABILITIES := {
	"fast": "быстрый бег", "evasive": "уклонение", "tank": "живучесть", "armor": "броня",
	"enrage": "ярость", "boss": "босс", "flying": "полёт", "regen": "регенерация",
	"hex": "проклятие", "wooden_shield": "деревянный щит", "split_rats": "крысиная стая",
	"stun_immune": "защита от оглушения", "slow_immune": "защита от замедления",
	"periodic_shield": "периодический щит", "poison_resist": "сопротивление яду",
	"phys_resist_25": "сопротивление физическому урону 25%",
	"magic_resist_25": "сопротивление магии 25%", "projectile_dodge_25": "уклонение от снарядов 25%",
	"nix_bond": "связь Никса", "aegir_tide": "прилив Эгира", "lindworm_scales": "чешуя Линдорма"
}
var _bestiary_pinned_key := ""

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

	_menu_card = PanelContainer.new()
	_menu_card.position = Vector2(88, 326)
	_menu_card.size = Vector2(426, 650)
	UiTheme.style_panel(_menu_card, Color(0, 0, 0, 0), Color(0, 0, 0, 0), 0)
	_main_view.add_child(_menu_card)

	var vbox := VBoxContainer.new()
	vbox.alignment = BoxContainer.ALIGNMENT_CENTER
	vbox.add_theme_constant_override("separation", 12)
	_menu_card.add_child(vbox)

	_start_btn = _add_menu_btn(vbox, "Начать забег", _on_start_run, true)
	_add_menu_btn(vbox, "Мультиплеер (2 игрока)", func(): _open_multiplayer("create"))
	_diff_lbl = _add_selector_row(vbox, func(dir: int): _step_difficulty(dir))
	_god_lbl = _add_selector_row(vbox, func(dir: int): _step_patron(dir))

	_add_menu_btn(vbox, "Лавка", _open_shop)
	_add_menu_btn(vbox, "Бестиарий", func(): _open_bestiary("monsters"))
	_add_menu_btn(vbox, "Достижения", _open_achievements)
	_add_menu_btn(vbox, "Настройки", _open_settings)
	_add_menu_btn(vbox, "Выход", func(): get_tree().quit())

	_desc_label = Label.new()
	_desc_label.position = Vector2(45, 990)
	_desc_label.size = Vector2(510, 70)
	_desc_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_desc_label.add_theme_font_size_override("font_size", 19)
	_desc_label.modulate = UiTheme.COL_TEXT
	_main_view.add_child(_desc_label)

	var patron_panel := PanelContainer.new()
	patron_panel.position = Vector2(1202, 802)
	patron_panel.size = Vector2(580, 220)
	UiTheme.style_carved_panel(patron_panel)
	_main_view.add_child(patron_panel)
	var patron_box := VBoxContainer.new()
	patron_box.alignment = BoxContainer.ALIGNMENT_CENTER
	patron_box.add_theme_constant_override("separation", 8)
	patron_panel.add_child(patron_box)
	_patron_preview = Label.new()
	_patron_preview.custom_minimum_size.y = 90
	_patron_preview.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	_patron_preview.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_patron_preview.add_theme_font_size_override("font_size", 19)
	patron_box.add_child(_patron_preview)
	var patron_row := HBoxContainer.new()
	patron_row.alignment = BoxContainer.ALIGNMENT_CENTER
	patron_row.add_theme_constant_override("separation", 8)
	patron_box.add_child(patron_row)
	for god_key: String in GameData.PATRON_GODS.keys():
		var god: Dictionary = GameData.PATRON_GODS[god_key]
		var god_btn := Button.new()
		god_btn.text = "×" if god_key == "none" else ""
		god_btn.tooltip_text = str(god.get("name", god_key))
		if god_key != "none":
			god_btn.tooltip_text = "%s\nУсловие: %s\nШтраф: %s" % [god.get("name", god_key), god.get("bonus_text", ""), god.get("malus_text", "")]
		god_btn.custom_minimum_size = Vector2(78, 68)
		god_btn.add_theme_font_size_override("font_size", 24)
		god_btn.add_theme_color_override("font_color", god.get("color", UiTheme.COL_TEXT))
		god_btn.add_theme_color_override("font_hover_color", Color.WHITE)
		UiTheme.style_button(god_btn, god_key == MatchState.patron_god)
		if god_key != "none":
			var god_icon := TextureRect.new()
			god_icon.position = Vector2(9, 4)
			god_icon.size = Vector2(60, 60)
			god_icon.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
			god_icon.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
			god_icon.mouse_filter = Control.MOUSE_FILTER_IGNORE
			god_icon.texture = _load_divine_icon(PATRON_ICONS[god_key])
			god_btn.add_child(god_icon)
		_patron_buttons[god_key] = god_btn
		var selected_key := god_key
		god_btn.mouse_entered.connect(func(): _preview_patron(selected_key))
		god_btn.mouse_exited.connect(func(): _preview_patron(MatchState.patron_god))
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
	btn.add_theme_color_override("font_outline_color", Color("#160d08"))
	btn.add_theme_constant_override("outline_size", 6)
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
	var diff_unlocked: bool = SaveManager.is_difficulty_unlocked(MatchState.difficulty)
	var req_waves: int = int(d_cfg.get("unlock_waves", 0))
	var cur_waves: int = SaveManager.get_total_waves_passed()
	var d_name: String = str(d_cfg.get("name", "Обычный"))
	_diff_lbl.text = d_name if diff_unlocked else "🔒 %s (%d/%d)" % [d_name, mini(cur_waves, req_waves), req_waves]
	_diff_lbl.modulate = UiTheme.COL_TEXT if diff_unlocked else Color("#9aa4b0")
	_diff_lbl.tooltip_text = str(d_cfg.get("desc", ""))
	if is_instance_valid(_start_btn):
		_start_btn.disabled = not diff_unlocked
		_start_btn.text = "Начать забег" if diff_unlocked else "Пройдите %d волн (%d/%d)" % [req_waves, mini(cur_waves, req_waves), req_waves]
	for key in _patron_buttons:
		UiTheme.style_button(_patron_buttons[key], key == MatchState.patron_god)
	var g_cfg: Dictionary = GameData.PATRON_GODS.get(MatchState.patron_god, {})
	_god_lbl.text = "Без покровителя" if MatchState.patron_god == "none" else "Покровитель: %s" % g_cfg.name
	_god_lbl.modulate = g_cfg.get("color", UiTheme.COL_TEXT)
	_preview_patron(MatchState.patron_god)
	_desc_label.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	if diff_unlocked:
		_desc_label.text = str(d_cfg.get("desc", ""))
	else:
		_desc_label.text = "%s\nОткрывается после %d пройденных волн (%d / %d)" % [str(d_cfg.get("desc", "")), req_waves, mini(cur_waves, req_waves), req_waves]
	MenuVisualDirector.apply_theme(_bg_rect, _menu_card, null, MatchState.difficulty, MatchState.patron_god)

func _preview_patron(key: String) -> void:
	var god: Dictionary = GameData.PATRON_GODS.get(key, GameData.PATRON_GODS.none)
	_patron_preview.text = "%s\n%s\n%s" % [god.name, god.bonus_text, god.malus_text]
	_patron_preview.modulate = god.color

func _on_start_run() -> void:
	if not SaveManager.is_difficulty_unlocked(MatchState.difficulty):
		return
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



func _load_shop_icon(key: String) -> Texture2D:
	var keys := ["strong_tavern", "ases_endurance", "ancestors_wrath", "rune_wisdom", "stone_masonry", "rune_bastion", "rich_hand", "coin", "purse"]
	var index := keys.find(key)
	if index < 0 or not ResourceLoader.exists("res://assets/images/shop-icons.png"):
		return null
	var atlas := load("res://assets/images/shop-icons.png") as Texture2D
	var col := index % 3
	var row := floori(index / 3.0)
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
	tex.region = Rect2((index % 4) * side, floori(index / 4.0) * side, side, side)
	return tex

func _build_sub_screen() -> void:
	_sub_screen = Control.new()
	_sub_screen.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	_sub_screen.visible = false
	add_child(_sub_screen)
	_screen_art = _add_art(_sub_screen, "menu-hall.png", Vector2.ZERO, Vector2(1920, 1080), 0.45)
	_screen_art.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_COVERED

	_modal_title = Label.new()
	_modal_title.position = Vector2(0, 32)
	_modal_title.size = Vector2(1920, 50)
	_modal_title.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_modal_title.add_theme_font_size_override("font_size", 36)
	_modal_title.modulate = UiTheme.COL_GOLD
	_sub_screen.add_child(_modal_title)

	var frame := PanelContainer.new()
	_modal_frame = frame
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
	UiTheme.style_button(close_btn)
	close_btn.pressed.connect(_close_sub_screen)
	_sub_screen.add_child(close_btn)

func _close_sub_screen() -> void:
	AudioManager.play_sfx("click", 80, 0.4)
	if NetworkManager.is_mp:
		NetworkManager.disconnect_net()
	NetworkManager.stop_discovery()
	_bestiary_pinned_key = ""
	_main_view.visible = true
	_transition_to(_main_view, _sub_screen)
	_refresh_header()

func _transition_to(incoming: Control, outgoing: Control) -> void:
	if _transition:
		_transition.kill()
	outgoing.hide()
	incoming.show()
	incoming.modulate.a = 0.0
	_transition = create_tween()
	_transition.tween_property(incoming, "modulate:a", 1.0, MENU_TRANSITION_MS / 1000.0)

func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventKey and event.pressed and not event.echo and event.keycode == KEY_ESCAPE and _sub_screen.visible:
		get_viewport().set_input_as_handled()
		if not _bestiary_pinned_key.is_empty():
			_unpin()
			return
		_close_sub_screen()

func _clear_modal(title: String) -> void:
	_modal_title.text = title
	_modal_content.add_theme_constant_override("separation", 12)
	_modal_title.add_theme_color_override("font_outline_color", Color("#160f0b"))
	_modal_title.add_theme_constant_override("outline_size", 7)
	_modal_frame.position = Vector2(180, 100)
	_modal_frame.size = Vector2(1560, 870)
	for ch in _modal_content.get_children():
		ch.queue_free()
	_bestiary_pinned_key = ""
	_modal_frame.get_child(0).scroll_vertical = 0
	UiTheme.style_carved_panel(_modal_frame)
	_screen_art.modulate.a = 0.85
	if not _sub_screen.visible:
		_transition_to(_sub_screen, _main_view)

func _open_shop(purchased := "") -> void:
	_clear_modal("ЛАВКА   |   Серебро: %d" % int(SaveManager.data.get("silver", 0)))
	_screen_art.texture = load("res://assets/images/shop-hall.png")
	_screen_art.modulate.a = 1.0
	_modal_frame.add_theme_stylebox_override("panel", StyleBoxEmpty.new())
	var upgrades: Dictionary = SaveManager.data.get("upgrades", {})
	var columns := HBoxContainer.new()
	columns.add_theme_constant_override("separation", 24)
	_modal_content.add_child(columns)
	var grid := VBoxContainer.new()
	grid.custom_minimum_size.x = 902
	grid.add_theme_constant_override("separation", 12)
	columns.add_child(grid)
	var m_grid := VBoxContainer.new()
	m_grid.alignment = BoxContainer.ALIGNMENT_END
	m_grid.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	m_grid.add_theme_constant_override("separation", 16)
	columns.add_child(m_grid)
	for column in [grid, m_grid]:
		var heading := Label.new()
		heading.text = "Постоянные улучшения" if column == grid else "Новые противники"
		heading.modulate = UiTheme.COL_GOLD
		heading.add_theme_color_override("font_outline_color", Color.BLACK)
		heading.add_theme_constant_override("outline_size", 6)
		heading.add_theme_font_size_override("font_size", 25)
		column.add_child(heading)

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
		info.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		info.text = "%s   [%d / %d]\n%s" % [cfg["name"], cur_lvl, max_lvl, cfg["desc"]]
		if purchased == ukey:
			info.text = "✓ Куплено  ·  " + info.text
			info.modulate = Color("#9ff0ae")
		row.add_child(info)

		var buy_btn := Button.new()
		buy_btn.custom_minimum_size = Vector2(180, 50)
		buy_btn.add_theme_font_size_override("font_size", 18)
		if price < 0:
			buy_btn.text = "Максимум"
			buy_btn.disabled = true
		else:
			buy_btn.text = "Купить (%d)" % price
			var silver := int(SaveManager.data.get("silver", 0))
			buy_btn.disabled = silver < price
			if buy_btn.disabled:
				buy_btn.text = "Не хватает (%d)" % (price - silver)
				buy_btn.tooltip_text = "Нужно ещё %d серебра" % (price - silver)
			var k := ukey
			buy_btn.pressed.connect(func():
				if SaveManager.buy_upgrade(k):

					AudioManager.play_sfx("coin", 0, 0.6)
					_refresh_header()
					_open_shop(k)
			)
		UiTheme.style_button(buy_btn, not buy_btn.disabled)
		row.add_child(buy_btn)

	for mkey: String in GameData.UNLOCKABLE_MONSTERS.keys():
		var mcfg: Dictionary = GameData.UNLOCKABLE_MONSTERS[mkey]
		var mname: String = GameData.enemy_types.get(mkey, {}).get("name", mkey)
		var unlocked: bool = SaveManager.is_monster_unlocked(mkey)
		var price: int = int(mcfg["price"])

		var card := PanelContainer.new()
		card.custom_minimum_size = Vector2(540, 142)
		card.add_theme_stylebox_override("panel", _make_card_style(Color("#1c2b26") if unlocked else Color("#182230"), Color("#78e68c") if unlocked else Color("#566d82"), 2))
		m_grid.add_child(card)

		var mrow := HBoxContainer.new()
		mrow.add_theme_constant_override("separation", 16)
		card.add_child(mrow)
		var monster_icon := TextureRect.new()
		monster_icon.custom_minimum_size = Vector2(68, 68)
		monster_icon.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
		monster_icon.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
		monster_icon.texture = EnemyVisual.icon_for(mkey)
		mrow.add_child(monster_icon)

		var minfo := Label.new()
		minfo.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		minfo.add_theme_font_size_override("font_size", 18)
		minfo.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		minfo.text = "%s\n%s" % [mname, mcfg["hint"]]
		if purchased == mkey:
			minfo.text = "✓ Открыто  ·  " + minfo.text
			minfo.modulate = Color("#9ff0ae")
		mrow.add_child(minfo)

		var mbtn := Button.new()
		mbtn.custom_minimum_size = Vector2(180, 48)
		mbtn.add_theme_font_size_override("font_size", 17)
		if unlocked:
			mbtn.text = "ОТКРЫТО"
			mbtn.disabled = true
		else:
			mbtn.text = "Открыть (%d)" % price
			var silver := int(SaveManager.data.get("silver", 0))
			mbtn.disabled = silver < price
			if mbtn.disabled:
				mbtn.text = "Не хватает (%d)" % (price - silver)
				mbtn.tooltip_text = "Нужно ещё %d серебра" % (price - silver)
			var mk := mkey
			mbtn.pressed.connect(func():
				if SaveManager.buy_monster_unlock(mk):

					AudioManager.play_sfx("coin", 0, 0.6)
					_refresh_header()
					_open_shop(mk)
			)
		UiTheme.style_button(mbtn, not mbtn.disabled)
		mrow.add_child(mbtn)

func _open_bestiary(tab: String) -> void:
	_clear_modal("БЕСТИАРИЙ")
	_screen_art.texture = preload("res://assets/images/bestiary-book.png")
	_screen_art.modulate.a = 1.0
	_modal_frame.add_theme_stylebox_override("panel", StyleBoxEmpty.new())
	_modal_title.add_theme_color_override("font_outline_color", Color("#291406"))
	_modal_title.add_theme_constant_override("outline_size", 9)

	var tabs_bar := HBoxContainer.new()
	tabs_bar.alignment = BoxContainer.ALIGNMENT_CENTER
	tabs_bar.add_theme_constant_override("separation", 16)
	_modal_content.add_child(tabs_bar)

	for pair in [["Монстры", "monsters"], ["Башни и рецепты", "towers"], ["Карты", "cards"], ["События и боги", "gods"]]:
		var tbtn := Button.new()
		tbtn.text = pair[0]
		tbtn.custom_minimum_size = Vector2(230, 46)
		tbtn.add_theme_font_size_override("font_size", 19)
		UiTheme.style_button(tbtn, tab == pair[1])
		var tkey: String = pair[1]
		tbtn.pressed.connect(func():
			AudioManager.play_sfx("click", 80, 0.4)
			_open_bestiary(tkey)
		)
		tabs_bar.add_child(tbtn)

	var pages := HBoxContainer.new()
	pages.add_theme_constant_override("separation", 180)
	_modal_content.add_child(pages)
	pages.alignment = BoxContainer.ALIGNMENT_CENTER
	var scroll := ScrollContainer.new()
	scroll.custom_minimum_size = Vector2(630, 710)
	scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	pages.add_child(scroll)
	_index = VBoxContainer.new()
	_index.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	scroll.add_child(_index)
	var detail := VBoxContainer.new()
	detail.custom_minimum_size.x = 630
	detail.add_theme_constant_override("separation", 30)
	detail.alignment = BoxContainer.ALIGNMENT_CENTER
	pages.add_child(detail)
	_entry_icon = TextureRect.new()
	_entry_icon.custom_minimum_size = Vector2(260, 260)
	_entry_icon.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	_entry_icon.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	detail.add_child(_entry_icon)

	_rune_lvl_bar = HBoxContainer.new()
	_rune_lvl_bar.alignment = BoxContainer.ALIGNMENT_CENTER
	_rune_lvl_bar.add_theme_constant_override("separation", 16)
	_rune_lvl_bar.visible = false
	detail.add_child(_rune_lvl_bar)

	var prev_lvl_btn := Button.new()
	prev_lvl_btn.text = "◀"
	prev_lvl_btn.custom_minimum_size = Vector2(48, 42)
	UiTheme.style_button(prev_lvl_btn)
	prev_lvl_btn.pressed.connect(func(): _step_bestiary_rune_level(-1))
	_rune_lvl_bar.add_child(prev_lvl_btn)

	_rune_lvl_lbl = Label.new()
	_rune_lvl_lbl.custom_minimum_size = Vector2(140, 42)
	_rune_lvl_lbl.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_rune_lvl_lbl.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	_rune_lvl_lbl.add_theme_font_size_override("font_size", 22)
	_rune_lvl_lbl.add_theme_color_override("font_color", Color("#422210"))
	_rune_lvl_bar.add_child(_rune_lvl_lbl)

	var next_lvl_btn := Button.new()
	next_lvl_btn.text = "▶"
	next_lvl_btn.custom_minimum_size = Vector2(48, 42)
	UiTheme.style_button(next_lvl_btn)
	next_lvl_btn.pressed.connect(func(): _step_bestiary_rune_level(1))
	_rune_lvl_bar.add_child(next_lvl_btn)

	_entry_text = RichTextLabel.new()
	_entry_text.bbcode_enabled = true
	_entry_text.fit_content = true
	_entry_text.scroll_active = false
	_entry_text.custom_minimum_size.x = 630
	_entry_text.add_theme_font_size_override("normal_font_size", 24)
	_entry_text.add_theme_color_override("default_color", Color("#422210"))
	_entry_text.add_theme_color_override("font_outline_color", Color("#1e0e05"))
	_entry_text.add_theme_constant_override("outline_size", 3)
	_entry_text.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_entry_text.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	detail.add_child(_entry_text)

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

		_add_entries("Обычные монстры", regular, "monster")
		_add_entries("Боссы", bosses, "monster")

	elif tab == "towers":
		var runes_list: Array[Dictionary] = []
		for rname: String in GameData.RUNES_CONFIG.keys():
			var d: Dictionary = GameData.RUNES_CONFIG[rname].duplicate()
			d["key"] = rname
			d["name"] = "Руна: " + rname
			runes_list.append(d)
		_add_entries("Руны (ур. 1–5)", runes_list, "rune")

		var rec_list: Array[Dictionary] = []
		for rkey: String in GameData.RECIPES.keys():
			var d: Dictionary = GameData.RECIPES[rkey].duplicate()
			d["key"] = rkey
			rec_list.append(d)
		_add_entries("Рецепты башен", rec_list, "recipe")

	elif tab == "cards":
		var common_cards: Array[Dictionary] = []
		var rare_cards: Array[Dictionary] = []
		for c: Dictionary in GameData.GOD_CARDS:
			var d := c.duplicate()
			d["key"] = c["id"]
			if bool(c.get("rare", false)):
				rare_cards.append(d)
			else:
				common_cards.append(d)
		_add_entries("Обычные дары", common_cards, "card")
		_add_entries("Редкие дары", rare_cards, "card")

	elif tab == "gods":
		var gods: Array[Dictionary] = []
		for key in GameData.PATRON_GODS:
			if key != "none":
				var god: Dictionary = GameData.PATRON_GODS[key].duplicate()
				god["key"] = key
				gods.append(god)
		_add_entries("Покровители", gods, "god")

		var events_list: Array[Dictionary] = []
		for ekey: String in GameData.WEATHER_EVENTS.keys():
			var ev: Dictionary = GameData.WEATHER_EVENTS[ekey].duplicate()
			ev["key"] = ekey
			events_list.append(ev)
		_add_entries("События волн (шанс 10%)", events_list, "event")


func _style_index_row(row: Button, pinned: bool) -> void:
	var ink := Color("#45200e")
	var normal := UiTheme.make_box(Color("#8c49132b") if pinned else Color("#00000000"), Color("#89491288") if pinned else Color("#00000000"), 1, 4, 6)
	var hover := UiTheme.make_box(Color("#8c491244"), Color("#89491288"), 1, 4, 6)
	row.add_theme_stylebox_override("normal", normal)
	row.add_theme_stylebox_override("hover", hover)
	row.add_theme_stylebox_override("pressed", hover)
	row.add_theme_stylebox_override("focus", hover)
	row.add_theme_color_override("font_color", ink)
	row.add_theme_color_override("font_hover_color", ink)
	row.add_theme_color_override("font_pressed_color", ink)
	row.add_theme_color_override("font_focus_color", ink)
	row.alignment = HORIZONTAL_ALIGNMENT_LEFT
	row.text = ("◆   " if pinned else "     ") + str(row.get_meta("title", row.text))

func _unpin() -> void:
	_bestiary_pinned_key = ""
	if is_instance_valid(_pinned_button):
		_style_index_row(_pinned_button, false)
		_pinned_button.release_focus()
	_pinned_button = null
func _step_bestiary_rune_level(dir: int) -> void:
	if _bestiary_rune_key.is_empty():
		return
	AudioManager.play_sfx("click", 80, 0.4)
	_bestiary_rune_lvl = posmod(_bestiary_rune_lvl - 1 + dir, 5) + 1
	_show_bestiary_rune(_bestiary_rune_key, _bestiary_rune_lvl)

func _show_bestiary_rune(rune_key: String, lvl: int) -> void:
	_bestiary_rune_key = rune_key
	_bestiary_rune_lvl = clampi(lvl, 1, 5)
	var cfg: Dictionary = GameData.RUNES_CONFIG.get(rune_key, {})
	var stats: Dictionary = cfg.get("levels", {}).get(_bestiary_rune_lvl, {})
	var tex := TowerVisual.icon_for_rune(rune_key, _bestiary_rune_lvl)
	_entry_icon.texture = tex
	_entry_icon.visible = tex != null
	if is_instance_valid(_rune_lvl_bar):
		_rune_lvl_bar.visible = true
		_rune_lvl_lbl.text = "Уровень %d / 5" % _bestiary_rune_lvl
	var mode_str := "аура" if str(cfg.get("attack_mode", "projectile")) == "aura" else "снаряд"
	var spd_str := "постоянно" if mode_str == "аура" else str(stats.get("attack_speed", "—"))
	var rune_hex := GameData.get_tower_color("rune", rune_key).to_html(false)
	_entry_text.text = "Руна: [color=#%s]%s[/color] (Ур. %d)%s\nУрон: %s  |  Радиус: %s\nСкорость атаки: %s  |  Тип: %s\n\n%s" % [
		rune_hex, rune_key, _bestiary_rune_lvl, _bestiary_element_line("rune", rune_key), str(stats.get("damage", "—")), str(stats.get("range", 0)), spd_str, mode_str, cfg.get("effect_desc", "")
	]

func _bestiary_element_line(kind: String, key: String) -> String:
	if not SaveManager.is_difficulty_unlocked("elemental"):
		return ""
	return "\nСтихия: " + GameData.format_tower_element_bbcode(kind, key)


func _format_recipe_effects(rec: Dictionary) -> String:
	var eff_val: Variant = rec.get("effect", "")
	var effs: Array = eff_val if eff_val is Array else [eff_val]
	var parts := PackedStringArray()
	for eff in effs:
		match str(eff):
			"splash":
				parts.append("Взрыв: %d%% урона в радиусе %s" % [roundi(float(rec.get("splash_factor", 0.5)) * 100), rec.get("splash_radius", 1.5)])
			"fracture":
				parts.append(GameData.fracture_description(rec))
			"stun":
				parts.append("Оглушение на %sс (шанс %d%%)" % [str(snappedf(float(rec.get("stun_duration", 60)) / 60.0, 0.05)), int(roundf(float(rec.get("stun_chance", 1.0)) * 100.0))])
			"slow":
				parts.append("Замедление на %d%% (%sс)" % [int(roundf((1.0 - float(rec.get("slow_factor", 0.5))) * 100.0)), str(snappedf(float(rec.get("slow_duration", 120)) / 60.0, 0.1))])
			"aura_slow":
				parts.append("Аура замедления на %d%%" % int(roundf((1.0 - float(rec.get("aura_slow_factor", 0.55))) * 100.0)))
			"aura_speed":
				parts.append("Аура скорости атаки союзникам +%d%%" % int(roundf(float(rec.get("aura_attack_speed", 0.3)) * 100.0)))
			"aura_damage":
				parts.append("Постоянная аура урона по области")
			"poison":
				parts.append("Яд %s урона/с на %sс" % [str(rec.get("poison_dps", 10)), str(snappedf(float(rec.get("poison_duration", 180)) / 60.0, 0.1))])
			"crit":
				parts.append("Крит %d%% (×%s)" % [int(roundf(float(rec.get("crit_chance", 0.2)) * 100.0)), str(rec.get("crit_mult", 2.0))])
			"execute":
				parts.append("Добивание врагов <%d%% HP (×%s)" % [int(roundf(float(rec.get("execute_threshold", 0.35)) * 100.0)), str(rec.get("execute_multiplier", 2.0))])
			"mark":
				parts.append("Метка +%d%% входящего урона (%sс)" % [int(roundf((float(rec.get("mark_damage_factor", 1.2)) - 1.0) * 100.0)), str(snappedf(float(rec.get("mark_duration", 180)) / 60.0, 0.1))])
			"armor_pierce":
				parts.append("Пробивание %d%% брони и щитов" % int(roundf(float(rec.get("armor_pierce", 1.0)) * 100.0)))
			"chain_lightning":
				parts.append("Цепная молния до %d целей (рад. %s)" % [int(rec.get("chain_count", 3)), str(rec.get("chain_range", 2.0))])
	return "\n".join(parts) if not parts.is_empty() else "Базовая атака"

func _show_entry(tex: Texture2D, description: String) -> void:
	_bestiary_rune_key = ""
	if is_instance_valid(_rune_lvl_bar):
		_rune_lvl_bar.visible = false
	_entry_icon.texture = tex
	_entry_icon.visible = tex != null
	_entry_text.text = description

func _add_entries(sec_title: String, list: Array[Dictionary], kind: String) -> void:
	var hdr := Label.new()
	hdr.text = sec_title
	hdr.add_theme_font_size_override("font_size", 26)
	hdr.add_theme_color_override("font_color", Color("#512810"))
	_index.add_child(hdr)
	for item in list:
		var key := str(item.key)
		var tex: Texture2D
		var description := ""
		if kind == "monster":
			tex = EnemyVisual.icon_for(key)
			var ab_arr: Array = item.get("abilities", [])
			var names := PackedStringArray()
			for ability in ab_arr:
				names.append(ABILITIES.get(ability, ability))
			var ab_str := ", ".join(names) if not names.is_empty() else "нет"
			description = "%s\nЗдоровье: %s  ·  Скорость: %s\nНаграда: %s\nСпособности: %s" % [
				item.name, String.num(item.hp, 2), String.num(item.speed, 2), String.num(item.reward, 2), ab_str
			]
		elif kind == "card":
			tex = _load_divine_icon(int(item.get("atlas_idx", 0)))
			var rarity := "★ Редкий дар богов" if bool(item.get("rare", false)) else "Обычный дар богов"
			description = "%s\n%s\n\nЭффект:\n%s" % [item.get("name", key), rarity, item.get("desc", "")]
		elif kind == "event":
			description = "Событие: %s\n\n%s" % [item.get("name", key), item.get("desc", "")]
		elif kind == "god":
			tex = _load_divine_icon(PATRON_ICONS[key])
			description = "%s\n\n%s\n%s" % [item.name, item.bonus_text, item.malus_text]
		elif kind == "rune":
			tex = TowerVisual.icon_for_rune(key, 1)
			description = "%s\n%s" % [item.name, item.effect_desc]
		elif kind == "recipe":
			tex = TowerVisual.icon_for_recipe(key)
			var formula_bbcode: String = GameData.format_recipe_ingredients_bbcode(key)
			var rec_hex := GameData.get_tower_color("recipe", key).to_html(false)
			var damage_label := "Урон/с" if item.get("attack_mode") == "aura" else "Урон"
			var spd_str := "постоянно" if item.get("attack_mode") == "aura" else str(item.get("attack_speed", "—"))
			var abilities_str := _format_recipe_effects(item)
			description = "[color=#%s]%s[/color]%s\n%s: %s  ·  Радиус: %s  ·  Скор.: %s\nСборка: %s\n\nСпособности:\n%s" % [
				rec_hex, item.get("name", key), _bestiary_element_line("recipe", key), damage_label, str(item.get("damage", 0)), str(item.get("range", 0)), spd_str, formula_bbcode, abilities_str
			]



		var row := Button.new()
		row.set_meta("title", str(item.get("name", key)))
		row.custom_minimum_size.y = 48
		row.add_theme_font_size_override("font_size", 23)
		_style_index_row(row, false)
		_index.add_child(row)
		var show_fn := func():
			if kind == "rune":
				_show_bestiary_rune(key, 1)
			else:
				_show_entry(tex, description)
		if _entry_text.text.is_empty():
			show_fn.call()
		row.mouse_entered.connect(func():
			if _bestiary_pinned_key.is_empty():
				show_fn.call()
		)
		row.pressed.connect(func():
			var was_pinned := _bestiary_pinned_key == key
			_unpin()
			show_fn.call()
			if not was_pinned:
				_bestiary_pinned_key = key
				_pinned_button = row
				_style_index_row(row, true)
		)

func _open_achievements() -> void:
	var dawn := AtlasTexture.new()
	dawn.atlas = preload("res://assets/images/run-results.png")
	dawn.region = Rect2(0, 0, dawn.atlas.get_width(), dawn.atlas.get_height() / 2.0)
	_screen_art.texture = dawn
	SaveManager.evaluate_achievements()
	var done_list: Array = SaveManager.data.get("unlocked_achievements", [])
	_clear_modal("ДОСТИЖЕНИЯ   ·   %d из %d" % [done_list.size(), GameData.ACHIEVEMENTS.size()])
	_modal_frame.add_theme_stylebox_override("panel", StyleBoxEmpty.new())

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
		card.custom_minimum_size = Vector2(740, 152)
		card.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		card.add_theme_stylebox_override("panel", _make_card_style(Color("#162b25f5") if is_done else Color("#101b29f5"), UiTheme.COL_GOLD if is_done else UiTheme.COL_BORDER))
		grid.add_child(card)
		var details := VBoxContainer.new()
		details.alignment = BoxContainer.ALIGNMENT_CENTER
		card.add_child(details)
		var title := Label.new()
		title.text = "%s%s    ·    %d / %d" % ["✓ " if is_done else "", cfg.name, cur, cfg.target]
		title.add_theme_font_size_override("font_size", 23)
		title.modulate = UiTheme.COL_GOLD if is_done else UiTheme.COL_TEXT
		details.add_child(title)
		var lbl := Label.new()
		lbl.add_theme_font_size_override("font_size", 19)
		lbl.text = "%s\nНаграда: %s" % [cfg.desc, cfg.reward_text]
		details.add_child(lbl)
		var progress := ProgressBar.new()
		progress.show_percentage = false
		progress.max_value = cfg.target
		progress.value = cur
		progress.custom_minimum_size.y = 7
		progress.add_theme_stylebox_override("background", UiTheme.make_box(Color("#354250"), Color.TRANSPARENT, 0, 3, 0))
		progress.add_theme_stylebox_override("fill", UiTheme.make_box(UiTheme.COL_GOLD if is_done else Color("#66c4be"), Color.TRANSPARENT, 0, 3, 0))
		details.add_child(progress)

func _open_settings() -> void:
	var settings := preload("res://scripts/ui/SettingsPanel.gd").new()
	settings.name = "Settings"
	settings.allow_import = true
	settings.imported.connect(_refresh_header)
	add_child(settings)

var _mp_ip_edit: LineEdit
var _mp_status_lbl: Label
var _mp_start_btn: Button
var _mp_lobbies_box: VBoxContainer

func _open_multiplayer(tab: String) -> void:
	if tab != "list":
		NetworkManager.stop_discovery()
	_screen_art.texture = preload("res://assets/images/tavern-clearing.png")
	_clear_modal("СЕТЕВАЯ ИГРА")
	var height := 360 if tab == "direct" else 510
	_modal_frame.position = Vector2(420, 540 - height / 2.0)
	_modal_frame.size = Vector2(1080, height)
	_modal_content.add_theme_constant_override("separation", 26)
	var address := Label.new()
	address.text = "Ваш IP   ·   %s" % NetworkManager.get_local_ip()
	address.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	address.add_theme_font_size_override("font_size", 23)
	address.modulate = UiTheme.COL_GOLD
	_modal_content.add_child(address)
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

	for pair in [["Создать лобби", "create"], ["Список лобби (LAN/VPN)", "list"], ["Подключиться по IP", "direct"]]:
		var b := Button.new()
		b.text = pair[0]
		b.custom_minimum_size = Vector2(280, 48)
		b.add_theme_font_size_override("font_size", 18)
		UiTheme.style_button(b, tab == pair[1])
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
		host_btn.text = "Открыть лобби"
		host_btn.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
		host_btn.custom_minimum_size = Vector2(460, 56)
		host_btn.add_theme_font_size_override("font_size", 21)
		UiTheme.style_menu_button(host_btn, true)
		host_btn.pressed.connect(func(): NetworkManager.start_host(NetworkManager.mp_mode))
		_modal_content.add_child(host_btn)

		_mp_start_btn = Button.new()
		_mp_start_btn.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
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
