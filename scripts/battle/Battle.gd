extends Control

const ENEMY_SCENE := preload("res://scenes/entities/Enemy.tscn")
const TOWER_SCENE := preload("res://scenes/entities/Tower.tscn")
const PROJECTILE_SCENE := preload("res://scenes/entities/Projectile.tscn")
const FLOATING_TEXT_SCENE := preload("res://scenes/entities/FloatingText.tscn")
const VersusOverlay := preload("res://scripts/ui/VersusOverlay.gd")


const FIELD_POS := Vector2(148.0, 58.0)
const CELL := 77

@onready var field_container: Node2D = $FieldContainer
@onready var enemies_layer: Node2D = $FieldContainer/EnemiesLayer
@onready var towers_layer: Node2D = $FieldContainer/TowersLayer
@onready var projectiles_layer: Node2D = $FieldContainer/ProjectilesLayer
@onready var fx_layer: Node2D = $FieldContainer/FxLayer

@onready var wave_label: Label = $HudTop/WaveLabel
@onready var tavern_hp_label: Label = $HudTop/TavernHpLabel
@onready var speed_btn: Button = $HudTop/SpeedBtn
@onready var start_btn: Button = $HudTop/StartBtn
@onready var hand_box: VBoxContainer = $HandPanel/HandBox
@onready var hand_status: Label = $HandPanel/StatusLabel
@onready var stats_label: Label = $RightPanel/StatsLabel
@onready var info_panel: PanelContainer = $RightPanel/InfoPanel
@onready var info_label: Label = $RightPanel/InfoPanel/VBox/InfoLabel
@onready var target_btn: Button = $RightPanel/InfoPanel/VBox/TargetBtn
@onready var craft_box: VBoxContainer = $RightPanel/InfoPanel/VBox/CraftBox
@onready var delete_btn: Button = $RightPanel/InfoPanel/VBox/DeleteBtn
@onready var message_label: Label = $MessageLabel

var _spawn_queue: Array[String] = []
var _spawn_timer: float = 0.0
var _spawn_interval: float = 1.0
var _weather_timer: float = 0.0
var _selected_cell := Vector2i(-1, -1)
var _tower_nodes: Dictionary = {}   # Vector2i -> Tower
var _wall_nodes: Dictionary = {}    # Vector2i -> Node2D
var _path_line: Line2D
var _hover_range_circle: Node2D
var _recipe_book_panel: Panel
var _debug_tower_panel: Panel
var _wave_builder_panel: Panel
var _debug_menu_box: PanelContainer
var _debug_picked_tower: Dictionary = {}
var _debug_override_wave: Array[String] = []
var _reroll_btn: Button

var _mp_local_ready: bool = false
var _mp_peer_ready: bool = false
var _versus_budget: int = 85
var _versus_send_queue: Array[String] = []
var _versus_incoming_queue: Array[String] = []
var _enemy_tavern_hp: int = 100
var _enemy_hp_label: Label
var _versus_timer_label: Label
var _versus_prep_timer: float = -1.0
var _versus_btn: Button
var _versus_panel: Panel


func _ready() -> void:
	field_container.position = FIELD_POS
	start_btn.pressed.connect(_on_start_wave_pressed)
	speed_btn.pressed.connect(_on_speed_pressed)
	target_btn.pressed.connect(_on_cycle_target_pressed)
	delete_btn.pressed.connect(_on_delete_obj_pressed)

	MatchState.tavern_damaged.connect(_on_tavern_damaged)
	MatchState.game_over.connect(_on_game_over)

	if MatchState.hand_runes.is_empty():
		MatchState.reset_for_new_run()
		var bonuses: Dictionary = SaveManager.get_upgrade_bonuses()
		var extra: int = int(bonuses.get("extra_rune", 0))
		var luck: int = int(bonuses.get("rune_luck", 0))
		MatchState.hand_runes = RuneManager.generate_hand(1, extra, luck)

	UiTheme.style_panel($HudTop, UiTheme.COL_PANEL_DARK, UiTheme.COL_BORDER, 0)
	UiTheme.style_panel($HandPanel, UiTheme.COL_PANEL, UiTheme.COL_BORDER, 0)
	UiTheme.style_panel($RightPanel, UiTheme.COL_PANEL, UiTheme.COL_BORDER, 0)
	UiTheme.style_panel(info_panel, UiTheme.COL_PANEL_DARK, UiTheme.COL_GOLD, 8)
	UiTheme.style_button(start_btn, true)
	UiTheme.style_button(speed_btn)
	UiTheme.style_button(target_btn)
	UiTheme.style_button(delete_btn)

	var menu_btn := Button.new()
	menu_btn.text = "Меню [ESC]"
	menu_btn.position = Vector2(12, 8)
	menu_btn.size = Vector2(115, 34)
	UiTheme.style_button(menu_btn)
	menu_btn.pressed.connect(_open_pause_menu)
	$HudTop.add_child(menu_btn)

	var recipes_btn := Button.new()
	recipes_btn.text = "Рецепты [R]"
	recipes_btn.position = Vector2(138, 8)
	recipes_btn.size = Vector2(125, 34)
	UiTheme.style_button(recipes_btn)
	recipes_btn.pressed.connect(_toggle_recipe_book)
	$HudTop.add_child(recipes_btn)

	var debug_btn := Button.new()
	debug_btn.text = "Дебаг"
	debug_btn.position = Vector2(274, 8)
	debug_btn.size = Vector2(95, 34)
	UiTheme.style_button(debug_btn)
	debug_btn.pressed.connect(func(): _debug_menu_box.visible = not _debug_menu_box.visible)
	$HudTop.add_child(debug_btn)

	_build_debug_dropdown()

	_reroll_btn = Button.new()
	_reroll_btn.position = Vector2(10, 870)
	_reroll_btn.size = Vector2(120, 36)
	_reroll_btn.text = "Перековать"
	UiTheme.style_button(_reroll_btn)
	_reroll_btn.pressed.connect(_on_reroll_pressed)
	$HandPanel.add_child(_reroll_btn)

	if NetworkManager.is_mp:
		NetworkManager.command_received.connect(_on_net_command)
		NetworkManager.state_sync_received.connect(_on_net_state_sync)
		if NetworkManager.mp_mode == "versus":
			_versus_btn = Button.new()
			_versus_btn.text = "Орда [V] (%d)" % _versus_budget
			_versus_btn.position = Vector2(380, 8)
			_versus_btn.size = Vector2(150, 34)
			UiTheme.style_button(_versus_btn, true)
			_versus_btn.pressed.connect(_toggle_versus_builder)
			$HudTop.add_child(_versus_btn)

			_enemy_hp_label = Label.new()
			_enemy_hp_label.position = Vector2(545, 12)
			_enemy_hp_label.modulate = Color("#ff8c78")
			$HudTop.add_child(_enemy_hp_label)

			_versus_timer_label = Label.new()
			_versus_timer_label.position = Vector2(905, 12)
			_versus_timer_label.modulate = Color("#ffe16e")
			_versus_timer_label.visible = false
			$HudTop.add_child(_versus_timer_label)


	AudioManager.play_music("battle")
	_draw_grid_markers()
	_refresh_ui()


func _draw_grid_markers() -> void:
	var field_w: float = GameData.GRID_COLS * CELL
	var field_h: float = GameData.GRID_ROWS * CELL

	if ResourceLoader.exists("res://assets/images/map-background.png"):
		var map_spr := Sprite2D.new()
		map_spr.texture = load("res://assets/images/map-background.png")
		map_spr.centered = false
		var tsize := map_spr.texture.get_size()
		map_spr.scale = Vector2(field_w / maxf(1.0, tsize.x), field_h / maxf(1.0, tsize.y))
		map_spr.z_index = -10
		field_container.add_child(map_spr)
	else:
		var bg := ColorRect.new()
		bg.size = Vector2(field_w, field_h)
		bg.color = Color("#1b2738")
		bg.z_index = -10
		bg.mouse_filter = Control.MOUSE_FILTER_IGNORE
		field_container.add_child(bg)

	# Сетка каменных плит 19x13
	for gx in range(GameData.GRID_COLS + 1):
		var vline := Line2D.new()
		vline.points = PackedVector2Array([Vector2(gx * CELL, 0), Vector2(gx * CELL, field_h)])
		vline.width = 1.0
		vline.default_color = Color(0.55, 0.65, 0.72, 0.22)
		vline.z_index = -8
		field_container.add_child(vline)
	for gy in range(GameData.GRID_ROWS + 1):
		var hline := Line2D.new()
		hline.points = PackedVector2Array([Vector2(0, gy * CELL), Vector2(field_w, gy * CELL)])
		hline.width = 1.0
		hline.default_color = Color(0.55, 0.65, 0.72, 0.22)
		hline.z_index = -8
		field_container.add_child(hline)

	# Нить маршрута врагов
	_path_line = Line2D.new()
	_path_line.width = 3.0
	_path_line.default_color = Color(0.38, 0.78, 0.85, 0.42)
	_path_line.z_index = -6
	field_container.add_child(_path_line)

	# Круг предпросмотра радиуса при наведении мыши
	_hover_range_circle = Node2D.new()
	_hover_range_circle.z_index = 5
	field_container.add_child(_hover_range_circle)

	_add_landmark_visual(GameData.SPAWN_CELL, "spawn-portal.png", Color("#2ebeff"), "ВХОД")
	_add_landmark_visual(GameData.TAVERN_CELL, "tavern-v2.png", Color("#ffa440"), "ТАВЕРНА")
	for i in range(GameData.CHECKPOINTS.size() - 1):
		_add_cell_marker(GameData.CHECKPOINTS[i], Color(0.25, 0.65, 0.7, 0.45), str(i + 1))

	_update_path_preview()

func _add_landmark_visual(cell: Vector2i, tex_name: String, fallback_col: Color, title: String) -> void:
	var path := "res://assets/images/" + tex_name
	if ResourceLoader.exists(path):
		var spr := Sprite2D.new()
		spr.texture = load(path)
		spr.position = Vector2(cell.x * CELL + CELL * 0.5, cell.y * CELL + CELL * 0.5)
		var tsize := spr.texture.get_size()
		spr.scale = Vector2(float(CELL) / maxf(1.0, tsize.x), float(CELL) / maxf(1.0, tsize.y))
		spr.z_index = -4
		field_container.add_child(spr)
	else:
		_add_cell_marker(cell, fallback_col, title)

func _update_path_preview() -> void:
	if _path_line == null:
		return
	var full_pts := PackedVector2Array()
	var waypoints: Array[Vector2i] = [GameData.SPAWN_CELL]
	waypoints.append_array(GameData.CHECKPOINTS)
	for i in range(waypoints.size() - 1):
		var seg := Pathfinder.get_segment_points(waypoints[i], waypoints[i + 1], MatchState.placed_runes, false)
		for p in seg:
			full_pts.append(p)
	_path_line.points = full_pts


func _add_cell_marker(cell: Vector2i, col: Color, title: String) -> void:
	var rect := ColorRect.new()
	rect.position = Vector2(cell.x * CELL + 4, cell.y * CELL + 4)
	rect.size = Vector2(CELL - 8, CELL - 8)
	rect.color = col
	rect.z_index = -5
	rect.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var lbl := Label.new()
	lbl.text = title
	lbl.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	lbl.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	lbl.size = rect.size
	lbl.mouse_filter = Control.MOUSE_FILTER_IGNORE
	rect.add_child(lbl)
	field_container.add_child(rect)

func _process(delta: float) -> void:
	if not MatchState.wave_in_progress:
		if NetworkManager.is_mp and NetworkManager.mp_mode == "versus" and _versus_prep_timer > 0.0:
			if _mp_local_ready or _mp_peer_ready:
				_versus_prep_timer = maxf(0.0, _versus_prep_timer - delta)
				_update_versus_timer_ui()
				if _versus_prep_timer <= 0.0:
					_force_versus_wave_start()
			else:
				_update_versus_timer_ui()
		return


	var dt := delta * MatchState.game_speed
	if MatchState.active_weather == "storm":
		_weather_timer -= dt
		if _weather_timer <= 0.0:
			_weather_timer = 4.0
			_trigger_storm_lightning()

	if not _spawn_queue.is_empty():
		_spawn_timer -= dt
		if _spawn_timer <= 0.0:
			var etype: String = _spawn_queue.pop_front()
			var start_pos := Vector2(GameData.SPAWN_CELL.x * CELL + CELL * 0.5, GameData.SPAWN_CELL.y * CELL + CELL * 0.5)
			_spawn_enemy(etype, start_pos, 0)
			_spawn_timer = _spawn_interval

	if _spawn_queue.is_empty() and enemies_layer.get_child_count() == 0:
		_on_wave_finished()
func _build_debug_dropdown() -> void:
	_debug_menu_box = PanelContainer.new()
	_debug_menu_box.position = Vector2(250, 52)
	_debug_menu_box.visible = false
	_debug_menu_box.z_index = 20
	add_child(_debug_menu_box)

	var vbox := VBoxContainer.new()
	vbox.add_theme_constant_override("separation", 4)
	_debug_menu_box.add_child(vbox)

	var b1 := Button.new()
	b1.text = "Поставить башню  [D]"
	b1.custom_minimum_size = Vector2(240, 36)
	b1.pressed.connect(_toggle_debug_towers)
	vbox.add_child(b1)

	var b2 := Button.new()
	b2.text = "Открыть карты  [C]"
	b2.custom_minimum_size = Vector2(240, 36)
	b2.pressed.connect(_toggle_debug_cards)
	vbox.add_child(b2)

	var b3 := Button.new()
	b3.text = "Создать волну"
	b3.custom_minimum_size = Vector2(240, 36)
	b3.pressed.connect(func():
		_debug_menu_box.visible = false
		_open_wave_builder()
	)
	vbox.add_child(b3)

func _toggle_recipe_book() -> void:
	if is_instance_valid(_recipe_book_panel):
		_recipe_book_panel.queue_free()
		_recipe_book_panel = null
	else:
		_recipe_book_panel = BattleOverlays.open_recipe_book(self, MatchState.placed_runes, MatchState.hand_runes)

func _toggle_debug_towers() -> void:
	if is_instance_valid(_debug_tower_panel):
		_debug_tower_panel.queue_free()
		_debug_tower_panel = null
		_debug_picked_tower.clear()
	else:
		_debug_tower_panel = BattleOverlays.open_debug_tower_picker(self, func(spec: Dictionary):
			_debug_picked_tower = spec
			_show_msg("Кликните по стене для установки башни")
		)

func _toggle_debug_cards() -> void:
	var existing := get_node_or_null("GodCardsOverlay")
	if existing:
		existing.queue_free()
	else:
		_show_god_cards_popup()

func _open_wave_builder() -> void:
	if is_instance_valid(_wave_builder_panel):
		_wave_builder_panel.queue_free()
	_wave_builder_panel = BattleOverlays.open_wave_builder(self, _debug_override_wave, func(new_wave: Array[String]):
		_debug_override_wave = new_wave.duplicate()
		if not _debug_override_wave.is_empty():
			_show_msg("Кастомная волна готова (%d врагов)" % _debug_override_wave.size())
	)

func _on_reroll_pressed() -> void:
	if MatchState.reroll_used or MatchState.selected_rune_index < 0:
		return
	var allowed := SaveManager.get_unlocked_runes_list()
	if RuneManager.reroll_hand_rune(MatchState.hand_runes, MatchState.selected_rune_index, allowed):
		MatchState.reroll_used = true
		AudioManager.play_sfx("coin", 0, 0.5)
		_refresh_ui()

func _open_pause_menu() -> void:
	if get_node_or_null("PauseOverlay") != null:
		return
	process_mode = Node.PROCESS_MODE_ALWAYS
	get_tree().paused = true


	var overlay := Panel.new()
	overlay.name = "PauseOverlay"
	overlay.process_mode = Node.PROCESS_MODE_ALWAYS
	overlay.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	UiTheme.style_panel(overlay, Color(0.05, 0.07, 0.11, 0.85), Color.TRANSPARENT, 0)
	add_child(overlay)

	var box := PanelContainer.new()
	box.position = Vector2(1920 * 0.5 - 200, 1080 * 0.5 - 230)
	box.size = Vector2(400, 460)
	UiTheme.style_panel(box, UiTheme.COL_PANEL_DARK, UiTheme.COL_GOLD, 12)
	overlay.add_child(box)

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

	var add_pbtn := func(txt: String, cb: Callable, acc := false):
		var b := Button.new()
		b.text = txt
		b.custom_minimum_size = Vector2(340, 52)
		b.add_theme_font_size_override("font_size", 21)
		UiTheme.style_button(b, acc)
		b.pressed.connect(func():
			AudioManager.play_sfx("click", 80, 0.4)
			cb.call()
		)
		vbox.add_child(b)

	add_pbtn.call("Продолжить [ESC]", func():
		get_tree().paused = false
		process_mode = Node.PROCESS_MODE_INHERIT
		overlay.queue_free()
	, true)
	add_pbtn.call("Начать заново", func():
		get_tree().paused = false
		MatchState.reset_for_new_run()
		var bonuses: Dictionary = SaveManager.get_upgrade_bonuses()
		MatchState.hand_runes = RuneManager.generate_hand(1, int(bonuses.get("extra_rune", 0)), int(bonuses.get("rune_luck", 0)), SaveManager.get_unlocked_runes_list())
		get_tree().reload_current_scene()
	)
	add_pbtn.call("Главное меню", func():
		get_tree().paused = false
		get_tree().change_scene_to_file("res://scenes/main_menu/MainMenu.tscn")
	)
	add_pbtn.call("Выход из игры", func():
		get_tree().quit()
	)


func _input(event: InputEvent) -> void:
	if event is InputEventKey and event.pressed:
		if event.keycode == KEY_ESCAPE:
			var pause_ov := get_node_or_null("PauseOverlay")
			if pause_ov:
				get_tree().paused = false
				process_mode = Node.PROCESS_MODE_INHERIT
				pause_ov.queue_free()
				return
			if _debug_menu_box.visible:
				_debug_menu_box.visible = false
				return
			if is_instance_valid(_debug_tower_panel):
				_toggle_debug_towers()
				return
			if is_instance_valid(_recipe_book_panel):
				_toggle_recipe_book()
				return
			if is_instance_valid(_wave_builder_panel):
				_wave_builder_panel.queue_free()
				return
			var cards_ov := get_node_or_null("GodCardsOverlay")
			if cards_ov:
				cards_ov.queue_free()
				return
			_open_pause_menu()
			return

		elif event.keycode == KEY_R:
			_toggle_recipe_book()
		elif event.keycode == KEY_D:
			_toggle_debug_towers()
		elif event.keycode == KEY_C:
			_toggle_debug_cards()
		elif event.keycode == KEY_V:
			_toggle_versus_builder()
		elif event.keycode == KEY_SPACE:
			_on_start_wave_pressed()
		elif event.keycode == KEY_F:
			_on_speed_pressed()

		elif event.keycode >= KEY_1 and event.keycode <= KEY_5:
			var idx: int = int(event.keycode) - int(KEY_1)
			if idx < MatchState.hand_runes.size():
				MatchState.selected_rune_index = -1 if MatchState.selected_rune_index == idx else idx
				_refresh_ui()

	if event is InputEventMouseButton and event.pressed:
		var mb := event as InputEventMouseButton
		var local_pos: Vector2 = mb.position - FIELD_POS
		var gx := int(floorf(local_pos.x / CELL))
		var gy := int(floorf(local_pos.y / CELL))
		if gx < 0 or gx >= GameData.GRID_COLS or gy < 0 or gy >= GameData.GRID_ROWS:
			return
		var cell := Vector2i(gx, gy)
		if mb.button_index == MOUSE_BUTTON_RIGHT:
			_try_place_wall(cell)
		elif mb.button_index == MOUSE_BUTTON_LEFT:
			_on_field_left_click(cell)

func _try_place_wall(cell: Vector2i) -> void:
	if MatchState.walls_placed >= MatchState.max_walls:
		_show_msg("Лимит стен на волну исчерпан!")
		return
	if MatchState.placed_runes.has(cell) or cell == GameData.SPAWN_CELL or cell in GameData.CHECKPOINTS:
		return
	if not Pathfinder.is_path_valid(MatchState.placed_runes, cell):
		_show_msg("Путь заблокирован!")
		return

	MatchState.placed_runes[cell] = {"type": "wall", "rune": "стена", "level": 0}
	MatchState.walls_placed += 1
	AudioManager.play_sfx("place", 80, 0.42)
	if NetworkManager.is_mp and NetworkManager.mp_mode == "coop":
		NetworkManager.send_command({"act": "wall", "x": cell.x, "y": cell.y})

	_wall_nodes[cell] = _spawn_wall_visual(cell)
	_update_path_preview()

	for node in enemies_layer.get_children():
		if node is Enemy:
			node.recalculate_path()
	_refresh_ui()
func _on_field_left_click(cell: Vector2i) -> void:
	var has_obj := MatchState.placed_runes.has(cell)
	var obj: Dictionary = MatchState.placed_runes.get(cell, {})

	# Установка башни из Дебаг-панели [D]
	if not _debug_picked_tower.is_empty():
		if not has_obj or obj.get("type") != "wall":
			_show_msg("Сначала поставь стену (ПКМ)!")
			return
		_wall_nodes[cell].queue_free()
		_wall_nodes.erase(cell)
		if _debug_picked_tower["kind"] == "rune":
			MatchState.placed_runes[cell] = {"type": "tower", "rune": _debug_picked_tower["rune"], "level": _debug_picked_tower["level"]}
			_spawn_tower_node(cell, "tower", _debug_picked_tower["rune"], _debug_picked_tower["level"])
		else:
			MatchState.placed_runes[cell] = {"type": "recipe_tower", "recipe": _debug_picked_tower["rkey"], "rune": "", "level": 0}
			_spawn_tower_node(cell, "recipe_tower", _debug_picked_tower["rkey"], 1)
		MatchState.tower_placed = true
		_debug_picked_tower.clear()
		AudioManager.play_sfx("place", 80, 0.42)
		_refresh_ui()
		return

	if MatchState.selected_rune_index >= 0 and MatchState.selected_rune_index < MatchState.hand_runes.size():
		if has_obj and obj.get("type") in ["tower", "recipe_tower"]:
			_show_msg("Здесь уже стоит башня!")
			_selected_cell = cell
			MatchState.selected_rune_index = -1
			_refresh_ui()
			return

		var start_limit := GameData.STARTING_TOWERS_LIMIT * (2 if (NetworkManager.is_mp and NetworkManager.mp_mode == "coop") else 1)
		var can_start := (MatchState.wave_number == 0 and _tower_nodes.size() < start_limit)
		if (not MatchState.tower_placed or can_start) and has_obj and obj.get("type") == "wall":
			if _tower_nodes.size() >= MatchState.max_towers:
				_show_msg("Достигнут лимит башен!")
				return
			var rune: Dictionary = MatchState.hand_runes.pop_at(MatchState.selected_rune_index)
			_wall_nodes[cell].queue_free()
			_wall_nodes.erase(cell)

			MatchState.placed_runes[cell] = {"type": "tower", "rune": rune["type"], "level": rune["level"]}
			MatchState.tower_placed = true
			MatchState.selected_rune_index = -1
			_spawn_tower_node(cell, "tower", rune["type"], rune["level"])
			AudioManager.play_sfx("place", 80, 0.42)
			if NetworkManager.is_mp and NetworkManager.mp_mode == "coop":
				NetworkManager.send_command({"act": "tower", "x": cell.x, "y": cell.y, "rune": rune["type"], "lvl": rune["level"]})
			_refresh_ui()
			return
		elif not has_obj:
			_show_msg("Сначала поставь стену (ПКМ)!")
			return

	_selected_cell = cell if has_obj else Vector2i(-1, -1)
	_refresh_ui()

func _spawn_tower_node(cell: Vector2i, ttype: String, key: String, lvl: int) -> void:
	var t := TOWER_SCENE.instantiate() as Tower
	t.position = Vector2(cell.x * CELL + CELL * 0.5, cell.y * CELL + CELL * 0.5)
	towers_layer.add_child(t)
	if ttype == "tower":
		t.setup_rune(cell, key, lvl)
	else:
		t.setup_recipe(cell, key)
	t.shoot_requested.connect(_on_tower_shoot)
	t.aura_damage_dealt.connect(_on_aura_damage)
	_tower_nodes[cell] = t

func _spawn_wall_visual(cell: Vector2i) -> Node2D:
	var holder := Node2D.new()
	holder.position = Vector2(cell.x * CELL + CELL * 0.5, cell.y * CELL + CELL * 0.5)
	towers_layer.add_child(holder)

	var tex_path := "res://assets/images/wall-moss-v2.png"
	if not ResourceLoader.exists(tex_path):
		tex_path = "res://assets/images/wall.png"

	if ResourceLoader.exists(tex_path):
		var spr := Sprite2D.new()
		spr.texture = load(tex_path)
		var tsize := spr.texture.get_size()
		spr.scale = Vector2(float(CELL) / maxf(1.0, tsize.x), float(CELL) / maxf(1.0, tsize.y))
		holder.add_child(spr)
	else:
		var rect := ColorRect.new()
		rect.position = Vector2(-CELL * 0.5 + 6, -CELL * 0.5 + 6)
		rect.size = Vector2(CELL - 12, CELL - 12)
		rect.color = Color("#6e6e78")
		rect.mouse_filter = Control.MOUSE_FILTER_IGNORE
		holder.add_child(rect)
	return holder

func _on_tower_shoot(start_pos: Vector2, tgt: Enemy, dmg: float, src_type: String, src_key: String, school: String, stats: Dictionary) -> void:
	var p := PROJECTILE_SCENE.instantiate() as Projectile
	projectiles_layer.add_child(p)
	p.setup(start_pos, tgt, dmg, src_type, src_key, school, stats)
	p.hit_enemy.connect(_on_projectile_hit)
	p.splash_triggered.connect(_on_splash)
	p.lightning_triggered.connect(_on_lightning)

func _on_lightning(points: PackedVector2Array, col: Color) -> void:
	var jagged := PackedVector2Array()
	for i in range(points.size()):
		var local_p := points[i] - FIELD_POS
		if i > 0:
			var prev_p := points[i - 1] - FIELD_POS
			var mid := (prev_p + local_p) * 0.5 + Vector2(randf_range(-14.0, 14.0), randf_range(-14.0, 14.0))
			jagged.append(mid)
		jagged.append(local_p)

	var line := Line2D.new()
	line.points = jagged
	line.width = 3.5
	line.default_color = col
	fx_layer.add_child(line)

	var tw := create_tween()
	tw.tween_property(line, "modulate:a", 0.0, 0.22)
	tw.tween_callback(line.queue_free)


func _on_projectile_hit(enemy: Enemy, dealt: float, src_type: String, src_key: String) -> void:
	_record_damage(dealt, src_type, src_key, enemy.global_position)

func _on_aura_damage(_enemy: Enemy, dealt: float, src_type: String, src_key: String) -> void:
	_record_damage(dealt, src_type, src_key, Vector2.ZERO)

func _on_splash(pos: Vector2, radius_cells: float, dmg: float, recipe_key: String, exclude: Enemy, school: String) -> void:
	var r_px := radius_cells * CELL
	var ring := Line2D.new()
	ring.position = pos - FIELD_POS
	ring.width = 3.0
	ring.default_color = GameData.RECIPES.get(recipe_key, {}).get("color", Color("#ffbe5a"))
	var pts := PackedVector2Array()
	for i in range(33):
		var ang := i * TAU / 32.0
		pts.append(Vector2(cos(ang), sin(ang)) * r_px)
	ring.points = pts
	fx_layer.add_child(ring)
	var tw := create_tween()
	tw.tween_property(ring, "modulate:a", 0.0, 0.25)
	tw.tween_callback(ring.queue_free)

	for node in enemies_layer.get_children():
		var e := node as Enemy
		if e and e.alive and e != exclude and e.global_position.distance_to(pos) <= r_px:
			var dealt := e.take_damage(dmg * 0.5, school, "splash")
			if dealt > 0.0:
				_record_damage(dealt, "recipe", recipe_key, Vector2.ZERO)


func _record_damage(amount: float, src_type: String, src_key: String, popup_pos: Vector2) -> void:
	MatchState.total_damage += amount
	var disp: String = src_key if src_type == "rune" else str(GameData.RECIPES.get(src_key, {}).get("name", src_key))
	MatchState.damage_by_source[disp] = MatchState.damage_by_source.get(disp, 0.0) + amount
	if popup_pos != Vector2.ZERO:
		var ft := FLOATING_TEXT_SCENE.instantiate() as FloatingText
		fx_layer.add_child(ft)
		ft.setup(popup_pos + Vector2(0, -20), str(int(roundf(amount))), Color("#ffdc64"))
	_update_stats_panel()
func _trigger_storm_lightning() -> void:
	var alive_enemies: Array[Enemy] = []
	for node in enemies_layer.get_children():
		var e := node as Enemy
		if e and e.alive:
			alive_enemies.append(e)
	if alive_enemies.is_empty():
		return
	var victim: Enemy = alive_enemies.pick_random()
	var dealt := victim.take_damage(45.0, "magic", "direct")
	if dealt > 0.0:
		_on_lightning(PackedVector2Array([victim.global_position + Vector2(0, -140), victim.global_position]), Color("#ffe16e"))
		var ft := FLOATING_TEXT_SCENE.instantiate() as FloatingText
		fx_layer.add_child(ft)
		ft.setup(victim.global_position + Vector2(0, -25), str(int(roundf(dealt))), Color("#ffe16e"))

func _on_start_wave_pressed() -> void:
	if MatchState.wave_in_progress or not MatchState.tower_placed:
		return
	var endless: bool = GameData.DIFFICULTY_MODES.get(MatchState.difficulty, {}).get("endless", false)
	if not endless and MatchState.wave_number >= GameData.MAX_WAVES:
		return

	if NetworkManager.is_mp:
		_mp_local_ready = not _mp_local_ready
		var payload_queue: Array = []
		if _mp_local_ready:
			payload_queue = _versus_send_queue.duplicate()
			if NetworkManager.mp_mode == "versus" and _versus_prep_timer < 0.0:
				_versus_prep_timer = 60.0 + 5.0 * float(MatchState.wave_number + 1)
		NetworkManager.send_command({"act": "ready", "val": _mp_local_ready, "send_queue": payload_queue})
		_refresh_ui()
		if not (_mp_local_ready and _mp_peer_ready):
			return


	_launch_wave_now()

func _force_versus_wave_start() -> void:
	if MatchState.wave_in_progress:
		return
	if not MatchState.tower_placed and not MatchState.hand_runes.is_empty():
		var target_wall := Vector2i(-1, -1)
		for c: Vector2i in MatchState.placed_runes.keys():
			if MatchState.placed_runes[c].get("type") == "wall":
				target_wall = c
				break
		if target_wall.x < 0:
			for gx in range(1, GameData.GRID_COLS - 1):
				for gy in range(1, GameData.GRID_ROWS - 1):
					var cand := Vector2i(gx, gy)
					if not MatchState.placed_runes.has(cand) and cand != GameData.SPAWN_CELL and cand not in GameData.CHECKPOINTS and Pathfinder.is_path_valid(MatchState.placed_runes, cand):
						target_wall = cand
						break
				if target_wall.x >= 0:
					break
		if target_wall.x >= 0:
			if _wall_nodes.has(target_wall):
				_wall_nodes[target_wall].queue_free()
				_wall_nodes.erase(target_wall)
			var rune: Dictionary = MatchState.hand_runes.pop_front()
			MatchState.placed_runes[target_wall] = {"type": "tower", "rune": rune["type"], "level": rune["level"]}
			MatchState.tower_placed = true
			_spawn_tower_node(target_wall, "tower", rune["type"], rune["level"])
	if NetworkManager.is_mp and not _versus_send_queue.is_empty():
		NetworkManager.send_command({"act": "ready", "val": true, "send_queue": _versus_send_queue.duplicate()})
	_launch_wave_now()


func _update_versus_timer_ui() -> void:
	if not is_instance_valid(_versus_timer_label):
		return
	if _versus_prep_timer <= 0.0 or MatchState.wave_in_progress:
		_versus_timer_label.visible = false
		return
	_versus_timer_label.visible = true
	var secs := int(ceilf(_versus_prep_timer))
	var paused_tag := "" if (_mp_local_ready or _mp_peer_ready) else " (ПАУЗА)"
	_versus_timer_label.text = "Таймер: %02d:%02d%s" % [secs / 60, secs % 60, paused_tag]

func _launch_wave_now() -> void:
	_mp_local_ready = false
	_mp_peer_ready = false
	_versus_send_queue.clear()
	_versus_prep_timer = -1.0
	if is_instance_valid(_versus_timer_label):
		_versus_timer_label.visible = false
	MatchState.wave_number += 1
	MatchState.active_weather = null
	if randf() < GameData.WEATHER_CHANCE:
		var wkeys: Array = GameData.WEATHER_EVENTS.keys()
		MatchState.active_weather = str(wkeys.pick_random())
		_weather_timer = 4.0

	var allowed_m := SaveManager.get_unlocked_monsters_list()
	if not _versus_incoming_queue.is_empty():
		_spawn_queue = _versus_incoming_queue.duplicate()
		_versus_incoming_queue.clear()
	else:
		_spawn_queue = WaveBuilder.build_wave_queue(MatchState.wave_number, _debug_override_wave, allowed_m)
	_debug_override_wave.clear()
	_spawn_timer = 0.0
	_spawn_interval = 0.6 if MatchState.wave_number == 2 else 1.0
	MatchState.wave_in_progress = true
	MatchState.selected_rune_index = -1

	var has_boss := false
	for k in _spawn_queue:
		if k in GameData.boss_types:
			has_boss = true
			break
	AudioManager.play_music("boss" if has_boss else "battle")
	AudioManager.play_sfx("wave_start", 0, 0.55)
	_show_msg("Волна %d" % MatchState.wave_number)
	_refresh_ui()

func _spawn_enemy(etype: String, pos: Vector2, cp_idx: int) -> void:
	var e := ENEMY_SCENE.instantiate() as Enemy
	enemies_layer.add_child(e)
	e.setup(etype, MatchState.wave_number, pos, cp_idx)
	e.reached_tavern.connect(_on_enemy_reached_tavern)
	e.spawn_minion_requested.connect(func(mk, mpos, mcp): _spawn_enemy(mk, mpos, mcp))

func _on_enemy_reached_tavern(_e: Enemy) -> void:
	AudioManager.play_sfx("tavern_hit", 100, 0.9)
	MatchState.damage_tavern(GameData.TAVERN_DAMAGE_PER_ENEMY)
	_refresh_ui()

func _on_wave_finished() -> void:
	MatchState.wave_in_progress = false
	var endless: bool = GameData.DIFFICULTY_MODES.get(MatchState.difficulty, {}).get("endless", false)
	if not endless and MatchState.wave_number >= GameData.MAX_WAVES:
		_on_game_over(true)
		return

	AudioManager.play_sfx("coin", 0, 0.6)
	var w_cfg: Dictionary = GameData.WEATHER_EVENTS.get(str(MatchState.active_weather), {})
	if MatchState.tavern_regen > 0 and not w_cfg.get("disable_regen", false):
		MatchState.tavern_hp = mini(MatchState.max_tavern_hp, MatchState.tavern_hp + MatchState.tavern_regen)
	MatchState.active_weather = null

	SaveManager.evaluate_achievements(MatchState.wave_number, MatchState.total_damage)
	var b: Dictionary = SaveManager.get_upgrade_bonuses()
	var allowed_r := SaveManager.get_unlocked_runes_list()
	MatchState.hand_runes = RuneManager.generate_hand(
		MatchState.wave_number,
		int(b.get("extra_rune", 0)),
		int(b.get("rune_luck", 0)) + MatchState.bonus_rune_luck,
		allowed_r
	)

	if NetworkManager.is_mp and NetworkManager.mp_mode == "versus":
		_versus_budget += 45 + MatchState.wave_number * 10
	MatchState.selected_rune_index = -1
	MatchState.walls_placed = 0
	MatchState.tower_placed = false
	MatchState.reroll_used = false
	_refresh_ui()


	if MatchState.wave_number % 10 == 5:
		_show_god_cards_popup()


func _on_speed_pressed() -> void:
	MatchState.speed_level_index = (MatchState.speed_level_index + 1) % GameData.SPEED_LEVELS.size()
	MatchState.game_speed = GameData.SPEED_LEVELS[MatchState.speed_level_index]
	speed_btn.text = "x%d" % int(MatchState.game_speed)

func _on_cycle_target_pressed() -> void:
	if not _tower_nodes.has(_selected_cell):
		return
	var t: Tower = _tower_nodes[_selected_cell]
	var idx := GameData.TARGET_MODES.find(t.target_mode)
	t.target_mode = GameData.TARGET_MODES[(idx + 1) % GameData.TARGET_MODES.size()]
	_refresh_ui()

func _on_delete_obj_pressed() -> void:
	if not MatchState.placed_runes.has(_selected_cell):
		return
	var data: Dictionary = MatchState.placed_runes[_selected_cell]
	if data["type"] == "wall":
		_wall_nodes[_selected_cell].queue_free()
		_wall_nodes.erase(_selected_cell)
		MatchState.walls_placed = maxi(0, MatchState.walls_placed - 1)
	else:
		_tower_nodes[_selected_cell].queue_free()
		_tower_nodes.erase(_selected_cell)
		if _tower_nodes.is_empty():
			MatchState.tower_placed = false
	if NetworkManager.is_mp and NetworkManager.mp_mode == "coop":
		NetworkManager.send_command({"act": "delete", "x": _selected_cell.x, "y": _selected_cell.y})
	MatchState.placed_runes.erase(_selected_cell)
	_update_path_preview()
	_selected_cell = Vector2i(-1, -1)
	_refresh_ui()


func _merge_selected_runes(cells: Array[Vector2i]) -> void:
	if cells.size() < 2:
		return
	_apply_rune_merge(cells[0], cells[1])
	if NetworkManager.is_mp and NetworkManager.mp_mode == "coop":
		NetworkManager.send_command({"act": "merge", "tx": cells[0].x, "ty": cells[0].y, "sx": cells[1].x, "sy": cells[1].y})
	AudioManager.play_sfx("coin", 0, 0.6)
	_refresh_ui()

func _apply_rune_merge(target_c: Vector2i, second_c: Vector2i) -> void:
	if not MatchState.placed_runes.has(target_c) or not MatchState.placed_runes.has(second_c):
		return
	var data: Dictionary = MatchState.placed_runes[target_c]
	if data.get("type") != "tower":
		return
	var next_lvl := int(data["level"]) + 1
	data["level"] = next_lvl
	if _tower_nodes.has(target_c):
		_tower_nodes[target_c].setup_rune(target_c, data["rune"], next_lvl)

	if _tower_nodes.has(second_c):
		_tower_nodes[second_c].queue_free()
		_tower_nodes.erase(second_c)
	if _wall_nodes.has(second_c):
		_wall_nodes[second_c].queue_free()
		_wall_nodes.erase(second_c)
	MatchState.placed_runes[second_c] = {"type": "wall", "rune": "стена", "level": 0}
	_wall_nodes[second_c] = _spawn_wall_visual(second_c)


func _craft_recipe(rkey: String) -> void:
	var cells := RuneManager.get_recipe_cells(rkey, MatchState.placed_runes, _selected_cell)
	if cells.is_empty():
		return
	_apply_recipe_craft(rkey, cells, _selected_cell)
	if NetworkManager.is_mp and NetworkManager.mp_mode == "coop":
		var cells_arr := []
		for c in cells:
			cells_arr.append([c.x, c.y])
		NetworkManager.send_command({"act": "craft", "rkey": rkey, "cells": cells_arr, "tx": _selected_cell.x, "ty": _selected_cell.y})
	AudioManager.play_sfx("coin", 0, 0.6)
	_refresh_ui()

func _apply_recipe_craft(rkey: String, cells: Array[Vector2i], target_cell: Vector2i) -> void:
	for c in cells:
		if _tower_nodes.has(c):
			_tower_nodes[c].queue_free()
			_tower_nodes.erase(c)
		if _wall_nodes.has(c):
			_wall_nodes[c].queue_free()
			_wall_nodes.erase(c)
		if c == target_cell:
			MatchState.placed_runes[c] = {"type": "recipe_tower", "recipe": rkey, "rune": "", "level": 0}
			_spawn_tower_node(c, "recipe_tower", rkey, 1)
		else:
			MatchState.placed_runes[c] = {"type": "wall", "rune": "стена", "level": 0}
			_wall_nodes[c] = _spawn_wall_visual(c)


func _on_tavern_damaged(new_hp: int, max_hp: int) -> void:
	tavern_hp_label.text = "Таверна: %d / %d HP" % [new_hp, max_hp]
	if NetworkManager.is_mp:
		NetworkManager.send_state_sync({"tavern_hp": new_hp})


func _on_game_over(won: bool) -> void:
	if NetworkManager.is_mp and NetworkManager.mp_mode == "versus" and not won:
		NetworkManager.send_command({"act": "versus_lost"})
	AudioManager.play_sfx("win" if won else "lose", 0, 0.85)
	var waves_passed: int = maxi(0, MatchState.wave_number - (0 if won else 1))
	var bonus: int = GameData.SILVER_WIN_BONUS if won else GameData.SILVER_LOSE_BONUS
	var diff_cfg: Dictionary = GameData.DIFFICULTY_MODES.get(MatchState.difficulty, {})
	var silver_mult: float = float(diff_cfg.get("silver_mult", 1.0))
	var earned: int = int(roundf(float(waves_passed * GameData.SILVER_PER_WAVE + bonus) * silver_mult))

	SaveManager.data["silver"] = int(SaveManager.data.get("silver", 0)) + earned
	var stats: Dictionary = SaveManager.data.get("stats", {})
	stats["total_waves_passed"] = int(stats.get("total_waves_passed", 0)) + waves_passed
	stats["total_damage"] = int(stats.get("total_damage", 0)) + int(MatchState.total_damage)
	if won:
		stats["total_wins"] = int(stats.get("total_wins", 0)) + 1
	else:
		stats["total_losses"] = int(stats.get("total_losses", 0)) + 1
	SaveManager.save_game()

	var end_panel := Panel.new()
	end_panel.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	add_child(end_panel)

	var lbl := Label.new()
	lbl.position = Vector2(0, 340)
	lbl.size = Vector2(1920, 180)
	lbl.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	lbl.add_theme_font_size_override("font_size", 32)
	lbl.text = "%s\nПройдено волн: %d  |  Нанесено урона: %d\nПолучено серебра: +%d" % [
		"ПОБЕДА! ТАВЕРНА ВЫСТОЯЛА!" if won else "ПОРАЖЕНИЕ! ТАВЕРНА ПАЛА!",
		waves_passed, int(MatchState.total_damage), earned
	]
	end_panel.add_child(lbl)

	var back_btn := Button.new()
	back_btn.text = "В главное меню"
	back_btn.position = Vector2(1920 * 0.5 - 140, 560)
	back_btn.size = Vector2(280, 56)
	back_btn.add_theme_font_size_override("font_size", 22)
	back_btn.pressed.connect(func():
		get_tree().change_scene_to_file("res://scenes/main_menu/MainMenu.tscn")
	)
	end_panel.add_child(back_btn)

func _show_god_cards_popup() -> void:
	var common_pool := [
		["damage_boost", "Ярость Уруза", "+5% урона всем башням", false],
		["range_boost", "Взор Хеймдалля", "+0.25 к радиусу башен", false],
		["speed_boost", "Скорость Совело", "+6% к скорости атаки", false],
		["tavern_heal", "Милость Фрейи", "+25 HP таверны", false],
		["tavern_regen", "Стойкость Асов", "+3 HP регена после волны", false],
		["max_hp", "Щит Валгаллы", "+15 к макс. HP таверны", false],
	]
	var rare_pool := [
		["brokkr_forge", "Кузница Брока", "Уровень всех рун на поле +1", true],
		["odin_eye", "Око Одина", "Режим «Сильнейший» даёт +25% урона", true],
		["mimir_wisdom", "Мудрость Мимира", "+30% к шансу рун выше уровнем", true],
		["thor_wrath", "Гнев Тора", "+25% урона всем рецептным башням", true],
		["niflheim_breath", "Дыхание Нифльхейма", "Замедления сильнее на 15%", true],
		["jormungandr_venom", "Яд Мирового Змея", "+50% к урону и длительности яда", true],
		["loki_curse", "Проклятие Локи", "Враги выходят с Меткой (+20% урона)", true],
		["valhalla_echo", "Эхо Вальгаллы", "Ауры Альгиз сильнее в 2 раза", true],
		["berserker_rune", "Руна Берсерка", "До +40% урона при потере HP таверны", true],
		["thunder_hammer", "Молот Громовержца", "+0.5 рад. сплэша и +0.5с стана", true],
	]
	var god_cfg: Dictionary = GameData.PATRON_GODS.get(MatchState.patron_god, {})
	var rare_chance: float = 0.22 + float(god_cfg.get("rare_card_bonus", 0.0))

	var chosen := []
	for i in range(3):
		var use_rare := (not rare_pool.is_empty()) and (randf() < rare_chance or common_pool.is_empty())
		var src := rare_pool if use_rare else common_pool
		var idx := randi() % src.size()
		chosen.append(src[idx])
		src.remove_at(idx)


	var overlay := Panel.new()
	overlay.name = "GodCardsOverlay"
	overlay.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	add_child(overlay)

	var title := Label.new()
	title.text = "ВЫБЕРИ ДАР БОГОВ"
	title.position = Vector2(0, 260)
	title.size = Vector2(1920, 50)
	title.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	title.add_theme_font_size_override("font_size", 34)
	title.modulate = Color("#dab770")
	overlay.add_child(title)

	var hbox := HBoxContainer.new()
	hbox.position = Vector2(1920 * 0.5 - 390, 350)
	hbox.size = Vector2(780, 260)
	hbox.alignment = BoxContainer.ALIGNMENT_CENTER
	hbox.add_theme_constant_override("separation", 30)
	overlay.add_child(hbox)

	for card in chosen:
		var btn := Button.new()
		btn.custom_minimum_size = Vector2(240, 240)
		btn.add_theme_font_size_override("font_size", 19)
		var is_rare: bool = bool(card[3])
		btn.text = ("%s%s\n\n%s" % ["★ РЕДКИЙ ДАР\n" if is_rare else "", card[1], card[2]])
		if is_rare:
			btn.modulate = Color("#ffe16e")
		var cid: String = card[0]
		btn.pressed.connect(func():
			AudioManager.play_sfx("coin", 0, 0.6)
			MatchState.apply_card_bonus(cid)
			if cid == "brokkr_forge":
				for c: Vector2i in _tower_nodes.keys():
					if MatchState.placed_runes[c].get("type") == "tower":
						_tower_nodes[c].setup_rune(c, MatchState.placed_runes[c]["rune"], int(MatchState.placed_runes[c]["level"]))
			overlay.queue_free()
			_refresh_ui()
		)
		hbox.add_child(btn)


func _show_msg(txt: String) -> void:
	message_label.text = txt
	message_label.visible = true
	var tw := create_tween()
	tw.tween_interval(1.8)
	tw.tween_callback(func(): message_label.visible = false)

func _refresh_ui() -> void:
	wave_label.text = "Волна: %d / %d" % [MatchState.wave_number, GameData.MAX_WAVES]
	tavern_hp_label.text = "Таверна: %d / %d HP" % [MatchState.tavern_hp, MatchState.max_tavern_hp]
	start_btn.disabled = MatchState.wave_in_progress or not MatchState.tower_placed

	if NetworkManager.is_mp:
		start_btn.text = "Готов ✓" if _mp_local_ready else "Готов"
	else:
		start_btn.text = "Старт"

	if is_instance_valid(_versus_btn):
		var q_tag := " | отряд: %d" % _versus_send_queue.size() if not _versus_send_queue.is_empty() else ""
		_versus_btn.text = "Орда [V] (%d%s)" % [_versus_budget, q_tag]
		_versus_btn.disabled = MatchState.wave_in_progress or _mp_local_ready
	_update_versus_timer_ui()
	if is_instance_valid(_enemy_hp_label):
		_enemy_hp_label.text = "Соперник: %d HP" % _enemy_tavern_hp


	for child in hand_box.get_children():
		child.queue_free()
	for i in range(MatchState.hand_runes.size()):
		var r: Dictionary = MatchState.hand_runes[i]
		var r_col: Color = GameData.RUNES_CONFIG.get(r["type"], {}).get("color", UiTheme.COL_BORDER)
		var is_sel: bool = (i == MatchState.selected_rune_index)
		var btn := Button.new()
		btn.custom_minimum_size = Vector2(116, 78)
		btn.add_theme_font_size_override("font_size", 16)
		btn.text = "%s\nУр.%d" % [r["type"], r["level"]]
		btn.add_theme_stylebox_override("normal", UiTheme.make_box(Color("#2a3748") if is_sel else Color("#1c2533"), UiTheme.COL_GOLD if is_sel else r_col, 2, 8, 6))
		btn.add_theme_stylebox_override("hover", UiTheme.make_box(Color("#324256"), UiTheme.COL_GOLD, 2, 8, 6))
		var idx := i
		btn.pressed.connect(func():
			MatchState.selected_rune_index = -1 if MatchState.selected_rune_index == idx else idx
			_refresh_ui()
		)
		hand_box.add_child(btn)


	if _reroll_btn:
		_reroll_btn.disabled = MatchState.reroll_used or MatchState.selected_rune_index < 0
		_reroll_btn.text = "Перековано" if MatchState.reroll_used else "Перековать"

	hand_status.text = "Башня: %s\nНа поле: %d/%d\nСтены: %d/%d" % [
		"1/1" if MatchState.tower_placed else "0/1",
		_tower_nodes.size(), MatchState.max_towers,
		MatchState.walls_placed, MatchState.max_walls
	]

	_update_stats_panel()
	_update_info_panel()

func _update_stats_panel() -> void:
	var lines: Array[String] = ["СТАТИСТИКА УРОНА\n"]
	for k in MatchState.damage_by_source.keys():
		lines.append("%s: %d" % [k, int(MatchState.damage_by_source[k])])
	lines.append("\nВсего: %d" % int(MatchState.total_damage))
	stats_label.text = "\n".join(lines)

func _update_info_panel() -> void:
	if not MatchState.placed_runes.has(_selected_cell):
		info_panel.visible = false
		return
	info_panel.visible = true
	var data: Dictionary = MatchState.placed_runes[_selected_cell]
	var ttype: String = data["type"]

	for child in craft_box.get_children():
		child.queue_free()

	if ttype == "wall":
		info_label.text = "Стена\nБлокирует путь врагам"
		target_btn.visible = false
		return

	target_btn.visible = true
	var t: Tower = _tower_nodes[_selected_cell]
	target_btn.text = "Цель: %s" % t.target_mode
	var st := t.get_stats()
	var title: String = "%s (ур.%d)" % [data["rune"], data["level"]] if ttype == "tower" else st.get("name", "")
	info_label.text = "%s\nУрон: %s | Рад: %s" % [title, str(st.get("damage", 0)), str(st.get("range", 0))]

	if ttype == "tower":
		var merge_cells := RuneManager.get_merge_cells(MatchState.placed_runes, _selected_cell)
		if merge_cells.size() >= 2:
			var mbtn := Button.new()
			mbtn.text = "▲ Слить 2 руны → ур.%d" % (int(data["level"]) + 1)
			mbtn.modulate = Color("#8ce696")
			mbtn.pressed.connect(func(): _merge_selected_runes(merge_cells))
			craft_box.add_child(mbtn)

	for rkey: String in GameData.RECIPES.keys():
		if not SaveManager.is_recipe_unlocked(rkey):
			continue
		if not RuneManager.get_recipe_cells(rkey, MatchState.placed_runes, _selected_cell).is_empty():
			var cbtn := Button.new()
			cbtn.text = "Собрать: %s" % GameData.RECIPES[rkey]["name"]
			var rk := rkey
			cbtn.pressed.connect(func(): _craft_recipe(rk))
			craft_box.add_child(cbtn)
func _toggle_versus_builder() -> void:
	if not NetworkManager.is_mp or NetworkManager.mp_mode != "versus" or MatchState.wave_in_progress or _mp_local_ready:
		return
	if is_instance_valid(_versus_panel):
		_versus_panel.queue_free()
		_versus_panel = null
	else:
		_versus_panel = VersusOverlay.open_builder(self, _versus_budget, _versus_send_queue, func(new_b: int, new_q: Array[String]):
			_versus_budget = new_b
			_versus_send_queue = new_q
			_refresh_ui()
		)


func _on_net_command(cmd: Dictionary) -> void:
	var act: String = str(cmd.get("act", ""))
	if act == "wall" and NetworkManager.mp_mode == "coop":
		var c := Vector2i(int(cmd["x"]), int(cmd["y"]))
		if not MatchState.placed_runes.has(c):
			MatchState.placed_runes[c] = {"type": "wall", "rune": "стена", "level": 0}
			_wall_nodes[c] = _spawn_wall_visual(c)
			_update_path_preview()
	elif act == "tower" and NetworkManager.mp_mode == "coop":
		var c := Vector2i(int(cmd["x"]), int(cmd["y"]))
		if _wall_nodes.has(c):
			_wall_nodes[c].queue_free()
			_wall_nodes.erase(c)
		MatchState.placed_runes[c] = {"type": "tower", "rune": str(cmd["rune"]), "level": int(cmd["lvl"])}
		_spawn_tower_node(c, "tower", str(cmd["rune"]), int(cmd["lvl"]))
		_refresh_ui()
	elif act == "craft" and NetworkManager.mp_mode == "coop":
		var target_c := Vector2i(int(cmd["tx"]), int(cmd["ty"]))
		var cells_list: Array[Vector2i] = []
		for pair in cmd.get("cells", []):
			cells_list.append(Vector2i(int(pair[0]), int(pair[1])))
		_apply_recipe_craft(str(cmd["rkey"]), cells_list, target_c)
		_refresh_ui()
	elif act == "merge" and NetworkManager.mp_mode == "coop":
		_apply_rune_merge(Vector2i(int(cmd["tx"]), int(cmd["ty"])), Vector2i(int(cmd["sx"]), int(cmd["sy"])))
		_refresh_ui()
	elif act == "delete" and NetworkManager.mp_mode == "coop":
		var c := Vector2i(int(cmd["x"]), int(cmd["y"]))
		if _wall_nodes.has(c):
			_wall_nodes[c].queue_free()
			_wall_nodes.erase(c)
		if _tower_nodes.has(c):
			_tower_nodes[c].queue_free()
			_tower_nodes.erase(c)
		MatchState.placed_runes.erase(c)
		_update_path_preview()
		_refresh_ui()
	elif act == "ready":
		_mp_peer_ready = bool(cmd.get("val", false))
		_versus_incoming_queue.clear()
		if _mp_peer_ready:
			var incoming: Array = cmd.get("send_queue", [])
			for m in incoming:
				_versus_incoming_queue.append(str(m))
			if NetworkManager.mp_mode == "versus" and _versus_prep_timer < 0.0:
				_versus_prep_timer = 60.0 + 5.0 * float(MatchState.wave_number + 1)
		_update_versus_timer_ui()
		if _mp_local_ready and _mp_peer_ready:
			_launch_wave_now()
		_refresh_ui()
	elif act == "versus_lost":
		_on_game_over(true)

func _on_net_state_sync(payload: Dictionary) -> void:
	if payload.has("tavern_hp"):
		_enemy_tavern_hp = int(payload["tavern_hp"])
		if is_instance_valid(_enemy_hp_label):
			_enemy_hp_label.text = "Соперник: %d HP" % _enemy_tavern_hp
