extends Control

const ENEMY_SCENE := preload("res://scenes/entities/Enemy.tscn")
const TOWER_SCENE := preload("res://scenes/entities/Tower.tscn")
const PROJECTILE_SCENE := preload("res://scenes/entities/Projectile.tscn")
const FLOATING_TEXT_SCENE := preload("res://scenes/entities/FloatingText.tscn")
const VersusOverlay := preload("res://scripts/ui/VersusOverlay.gd")
const BattleAtmosphere := preload("res://scripts/ui/BattleAtmosphere.gd")
const DamageStatsPanel := preload("res://scripts/ui/DamageStatsPanel.gd")
const TowerFxLayer := preload("res://scripts/ui/TowerFx.gd")
const PatronFxLayer := preload("res://scripts/ui/PatronFx.gd")
const BossFxLayer := preload("res://scripts/ui/BossFx.gd")
const WavePowerModelAPI := preload("res://scripts/battle/WavePowerModel.gd")
const ActiveSpell := preload("res://scripts/battle/ActiveSpellController.gd")
const TavernBet := preload("res://scripts/battle/TavernBetController.gd")


var _map_template: MapTemplate
var _world_root: Node2D
var _input_ctrl: BattleInputController
var FIELD_POS := Vector2(148.0, 58.0)
var CELL := 77


const Sidebar := preload("res://scripts/ui/BattleSidebar.gd")
@onready var sidebar: Sidebar = $RightPanel
# Atlas order is part of the save/network-facing card presentation.
const GIFTS := [
	"damage_boost", "range_boost", "speed_boost", "tavern_heal",
	"tavern_regen", "max_hp", "brokkr_forge", "odin_eye",
	"mimir_wisdom", "thor_wrath", "niflheim_breath", "jormungandr_venom",
	"loki_curse", "valhalla_echo", "berserker_rune", "thunder_hammer",
]

@onready var field_container: Control = $FieldContainer
@onready var enemies_layer: Node2D = $FieldContainer/EnemiesLayer
@onready var towers_layer: Node2D = $FieldContainer/TowersLayer
@onready var projectiles_layer: Node2D = $FieldContainer/ProjectilesLayer
@onready var fx_layer: Node2D = $FieldContainer/FxLayer

@onready var wave_label: Label = $HudTop/WaveLabel
@onready var tavern_hp_label: Label = $RightPanel/TavernHpLabel
@onready var speed_btn: Button = $HudTop/SpeedBtn
@onready var start_btn: Button = $HudTop/StartBtn
var _displayed_hand: Array = []
@onready var hand_box: VBoxContainer = $HandPanel/HandBox
@onready var hand_status: Label = $HandPanel/StatusLabel
@onready var info_panel: ScrollContainer = $RightPanel/InfoPanel
@onready var info_label: Label = $RightPanel/InfoPanel/VBox/InfoLabel
@onready var target_btn: Button = $RightPanel/InfoPanel/VBox/TargetBtn
@onready var craft_box: VBoxContainer = $RightPanel/InfoPanel/VBox/CraftBox
@onready var delete_btn: Button = $RightPanel/InfoPanel/VBox/DeleteBtn
@onready var message_label: Label = $MessageLabel

var _spawn_queue: Array[String] = []
var _prepared_wave: int = -1
var _prepared_seed := 0
var _prepared_budget := -1
var _prepared_event: Variant = null
var _wave_hp_factor := 1.0
var _prepared_queue: Array[String] = []
var _prepared_weather: Variant = null
var _adaptive_balance := preload("res://scripts/battle/AdaptiveBalanceController.gd").new()
var _wave_start_tavern_hp: int = 0
var _wave_stats: Dictionary = {}
var _run_journal := preload("res://scripts/battle/RunJournal.gd").new()
var _spawn_timer: float = 0.0
var _spawn_interval: float = 1.0
var _weather_timer: float = 0.0
var _selected_cell := Vector2i(-1, -1)
var _message_tween: Tween
var _selected_enemy: Enemy
var _tower_nodes: Dictionary = {}   # Vector2i -> Tower
var _tower_fx: Node2D
var _wall_nodes: Dictionary = {}    # Vector2i -> Node2D
var _path_line: Line2D
@onready var navigation := preload("res://scripts/ui/FieldNavigation.gd").new()
var _recipe_book_panel: Panel
var _pinned_recipe := ""
@onready var _recipe_tracker := preload("res://scripts/ui/RecipeTracker.gd").new()
@onready var _stats_visual := DamageStatsPanel.new()
var _debug_tower_panel: Panel
var _debug_event_panel: Panel
var _wave_builder_panel: Panel
var _debug_menu_box: PanelContainer
var _debug_picked_tower: Dictionary = {}
var _debug_forced_weather: Variant = null
var _debug_override_wave: Array[String] = []
var _reroll_btn: Button
var _gold_label: Label

var _mp: MultiplayerBattleController
var _is_game_over: bool = false
var _debug_btn: Button
const WaveBalancePanel := preload("res://scripts/ui/WaveBalancePanel.gd")
var _balance_panel: WaveBalancePanel
var _enemy_hp_label: Label
var _versus_timer_label: Label
var _versus_btn: Button
var _versus_panel: Panel
var _sync_clock: float = 0.0
var _opponent_snapshot: Dictionary = {}
var _opponent_view: OpponentField
var _pending_cards: Array = []
var _atmosphere: BattleAtmosphere
var _patron_fx
var _active_spell := ActiveSpell.new()
var _tavern_bet := TavernBet.new()
var _bet_pending_accept := false
var _spell_btn: TextureButton
var _frost_btn: TextureButton
var _rage_btn: TextureButton
var _bet_btn: Button
var _bottle_btn: TextureButton
var _medallion_textures: Array[ImageTexture] = []
var _forge_mark := false
var _mechanic_mode := "control"

func configure_mechanics(mode: String) -> void:
	_mechanic_mode = mode

func _ready() -> void:
	add_theme_font_override("font", UiTheme.ui_font())
	var field_backdrop := ColorRect.new()
	field_backdrop.color = Color("#0b1118")
	field_backdrop.z_index = -50
	field_backdrop.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	field_backdrop.mouse_filter = Control.MOUSE_FILTER_IGNORE
	field_container.add_child(field_backdrop)

	_world_root = Node2D.new()
	_world_root.name = "WorldRoot"
	field_container.add_child(_world_root)
	for layer_node in [towers_layer, enemies_layer, projectiles_layer, fx_layer]:
		if is_instance_valid(layer_node):
			layer_node.reparent(_world_root, false)

	_map_template = field_container.get_node_or_null("MapDefault") as MapTemplate
	if _map_template != null:
		_map_template.reparent(_world_root, false)
	elif ResourceLoader.exists(GameData.DEFAULT_MAP_PATH):
		var map_scene := load(GameData.DEFAULT_MAP_PATH) as PackedScene
		if map_scene != null:
			_map_template = map_scene.instantiate() as MapTemplate
			if _map_template != null:
				_map_template.position = Vector2.ZERO
				_map_template.z_index = -10
				_world_root.add_child(_map_template)
				_world_root.move_child(_map_template, 0)
	if _map_template != null:
		GameData.apply_map_template(_map_template)
		CELL = GameData.CELL_SIZE
		_map_template.fit_background()
		navigation.apply_map(_map_template)
	FIELD_POS = field_container.position
	_input_ctrl = BattleInputController.new(self, field_container, _world_root)

	_tower_fx = TowerFxLayer.new()
	_tower_fx.name = "TowerFx"
	fx_layer.add_child(_tower_fx)
	_patron_fx = PatronFxLayer.new()
	_patron_fx.name = "PatronFx"
	_patron_fx.set_patron(MatchState.patron_god)
	fx_layer.add_child(_patron_fx)
	start_btn.pressed.connect(_on_start_wave_pressed)
	speed_btn.pressed.connect(_on_speed_pressed)
	target_btn.pressed.connect(_on_downgrade_tower_pressed)
	delete_btn.pressed.connect(_on_delete_obj_pressed)

	MatchState.tavern_damaged.connect(_on_tavern_damaged)
	MatchState.game_over.connect(_on_game_over)

	if MatchState.hand_runes.is_empty():
		MatchState.reset_for_new_run()
		var bonuses: Dictionary = SaveManager.get_upgrade_bonuses()
		var extra: int = int(bonuses.get("extra_rune", 0))
		var luck: int = int(bonuses.get("rune_luck", 0))
		MatchState.hand_runes = RuneManager.generate_hand(1, extra, luck, GameData.get_allowed_runes_for_current_mode(SaveManager.get_unlocked_runes_list()))

	for panel: Panel in [$HudTop, $HandPanel, $RightPanel, $BottomBar]:
		panel.add_theme_stylebox_override("panel", Sidebar.frame())
	_recipe_tracker.pressed.connect(_toggle_recipe_book)
	sidebar.setup(tavern_hp_label, _stats_visual, _recipe_tracker)
	for label: Label in [$HandPanel/HandTitle, wave_label]:
		Sidebar.Type.title(label, 20)
	Sidebar.style_action(start_btn, true, Sidebar.Glyph.HORN)
	start_btn.tooltip_text = "Запустить волну [Пробел]"
	Sidebar.style_action(speed_btn, false, Sidebar.Glyph.SPEED)
	speed_btn.tooltip_text = "Сменить скорость [F]"
	Sidebar.style_action(target_btn)
	Sidebar.style_action(delete_btn)

	var menu_btn := Button.new()
	menu_btn.text = "Меню [ESC]"
	menu_btn.position = Vector2(12, 6)
	menu_btn.size = Vector2(115, 38)
	Sidebar.style_action(menu_btn)
	menu_btn.pressed.connect(_open_pause_menu)
	$HudTop.add_child(menu_btn)

	var recipes_btn := Button.new()
	recipes_btn.text = "Рецепты [R]"
	recipes_btn.position = Vector2(138, 6)
	recipes_btn.size = Vector2(145, 38)
	Sidebar.style_action(recipes_btn, false, Sidebar.Glyph.BOOK)
	recipes_btn.pressed.connect(_toggle_recipe_book)
	$HudTop.add_child(recipes_btn)

	_gold_label = Label.new()
	_gold_label.position = Vector2(420, 12)
	_gold_label.add_theme_font_size_override("font_size", 20)
	_gold_label.modulate = UiTheme.COL_GOLD
	_gold_label.text = "Золото: %d" % MatchState.gold
	$HudTop.add_child(_gold_label)
	MatchState.gold_changed.connect(_on_gold_changed)

	_debug_btn = Button.new()
	_debug_btn.text = "Дебаг"
	_debug_btn.position = Vector2(294, 6)
	_debug_btn.size = Vector2(95, 38)
	_debug_btn.visible = not NetworkManager.is_mp
	Sidebar.style_action(_debug_btn)
	_debug_btn.pressed.connect(func(): _debug_menu_box.visible = not _debug_menu_box.visible)
	$HudTop.add_child(_debug_btn)
	_spell_btn = _make_skill_medallion(0, Vector2(898, -1), "Молния [Q]")
	_spell_btn.pressed.connect(_on_spell_pressed)
	_frost_btn = _make_skill_medallion(1, Vector2(956, -1), "Ледяной шквал [Z]")
	_frost_btn.pressed.connect(_on_frost_pressed)
	_rage_btn = _make_skill_medallion(2, Vector2(1014, -1), "Боевой клич [X]")
	_rage_btn.pressed.connect(_on_rage_pressed)
	_bet_btn = Button.new()
	_bet_btn.position = Vector2(1136, 6)
	_bet_btn.size = Vector2(230, 38)
	Sidebar.style_action(_bet_btn, false, Sidebar.Glyph.CASK)
	_bet_btn.pressed.connect(_on_bet_pressed)
	$HudTop.add_child(_bet_btn)
	_bottle_btn = _make_skill_medallion(3, Vector2(1072, -1), "Гром в бутылке [C]: сбрасывает КД молнии и бьёт снова")
	_bottle_btn.pressed.connect(_on_bottle_pressed)

	_build_debug_dropdown()

	_reroll_btn = Button.new()
	_reroll_btn.position = Vector2(6, 870)
	_reroll_btn.size = Vector2(128, 36)
	_reroll_btn.text = "Перековать"
	Sidebar.style_action(_reroll_btn, false, Sidebar.Glyph.HAMMER)
	_reroll_btn.add_theme_font_size_override("font_size", 15)
	_reroll_btn.pressed.connect(_on_reroll_pressed)
	$HandPanel.add_child(_reroll_btn)

	_mp = MultiplayerBattleController.new(self)
	if _mp.is_active():
		NetworkManager.command_received.connect(_mp.handle_command)
		NetworkManager.state_sync_received.connect(_on_net_state_sync)
		if _mp.is_versus():
			_versus_btn = Button.new()
			_versus_btn.text = "Орда [V] (%d)" % _mp.versus_budget
			_versus_btn.position = Vector2(294, 6)
			_versus_btn.size = Vector2(250, 34)
			Sidebar.style_action(_versus_btn, true)
			_versus_btn.pressed.connect(_toggle_versus_builder)
			$HudTop.add_child(_versus_btn)

			_enemy_hp_label = Label.new()
			_enemy_hp_label.position = Vector2(924, 12)
			_enemy_hp_label.modulate = Color("#ff8c78")
			$HudTop.add_child(_enemy_hp_label)

			_versus_timer_label = Label.new()
			_versus_timer_label.position = Vector2(1200, 12)
			_versus_timer_label.modulate = Color("#94cacc")
			_versus_timer_label.visible = false
			$HudTop.add_child(_versus_timer_label)

	AudioManager.play_music("battle")
	_draw_grid_markers()
	_atmosphere = BattleAtmosphere.new()
	_atmosphere.position = Vector2.ZERO
	if _map_template != null:
		_atmosphere.configure_from_map(_map_template)
	else:
		_atmosphere.set_illustrated(ResourceLoader.exists("res://assets/images/map-background.png"))
	_world_root.add_child(_atmosphere)

	_input_ctrl.clamp_view()
	_refresh_ui()

func _draw_grid_markers() -> void:
	_path_line = Line2D.new()
	_path_line.width = 3.0
	_path_line.default_color = Color(0.38, 0.78, 0.85, 0.42)
	_path_line.z_index = -6
	_world_root.add_child(_path_line)
	_world_root.add_child(navigation)
	if not field_container.resized.is_connected(navigation.sync_tavern_layout):
		field_container.resized.connect(navigation.sync_tavern_layout)

	_update_path_preview()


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
	navigation.set_route(full_pts)

func _world_to_cell(local_pos: Vector2) -> Vector2i:
	if _map_template != null:
		return _map_template.world_to_cell(local_pos)
	return Vector2i(int(floorf(local_pos.x / CELL)), int(floorf(local_pos.y / CELL)))

func _cell_center(cell: Vector2i) -> Vector2:
	return Vector2(cell.x * CELL + CELL * 0.5, cell.y * CELL + CELL * 0.5)

func _process(delta: float) -> void:
	_input_ctrl.process_frame(delta)
	navigation.hovered = _tower_nodes.get(_world_to_cell(_world_root.to_local(get_global_mouse_position())))
	if _selected_enemy != null:
		if not is_instance_valid(_selected_enemy) or not _selected_enemy.alive:
			_selected_enemy = null
			navigation.selected_enemy = null
			_update_info_panel()
		elif MatchState.wave_in_progress:
			_update_info_panel()

	var alt_held: bool = Input.is_key_pressed(KEY_ALT)
	navigation.show_all_auras = alt_held
	for cell_key: Vector2i in _tower_nodes.keys():
		var t: Tower = _tower_nodes[cell_key]
		if is_instance_valid(t):
			t.set_aura_visibility(navigation.hovered == t, _selected_cell == cell_key, alt_held)
	if is_instance_valid(_atmosphere):
		_atmosphere.set_weather(str(MatchState.active_weather) if MatchState.active_weather != null else "")
	if NetworkManager.is_mp:
		_sync_clock -= delta
		if _sync_clock <= 0.0:
			_sync_clock = 0.1
			if _mp.is_versus() or NetworkManager.is_host:
				NetworkManager.send_state_sync({"field": FieldSnapshot.capture(self)})
	if NetworkManager.is_coop_client():
		return
	if _is_game_over:
		return
	if not MatchState.wave_in_progress:
		if _mp.process_timer(delta):
			_force_versus_wave_start()
		else:
			_update_versus_timer_ui()
		return

	var dt := delta * MatchState.game_speed
	MatchState.spell_cd = maxf(0.0, MatchState.spell_cd - dt)
	MatchState.frost_cd = maxf(0.0, MatchState.frost_cd - dt)
	MatchState.rage_cd = maxf(0.0, MatchState.rage_cd - dt)
	MatchState.rage_buff_timer = maxf(0.0, MatchState.rage_buff_timer - dt)
	_update_rage_tint()
	_update_spell_button()
	if not _wave_stats.is_empty():
		_wave_stats.duration_seconds += dt
		if _spawn_queue.is_empty():
			_wave_stats.clear_time += dt
		if _wave_stats.get("planned_count", 0) > 0:
			_active_spell.advance(float(_wave_stats.get("spawned_count", 0)) / float(_wave_stats.planned_count))
	if MatchState.active_weather == "storm":
		_weather_timer -= dt
		if _weather_timer <= 0.0:
			var w_cfg: Dictionary = GameData.WEATHER_EVENTS.get("storm", {})
			_weather_timer = float(w_cfg.get("lightning_interval", 3.5))
			_trigger_storm_lightning()

	if not _spawn_queue.is_empty():
		_spawn_timer -= dt
		if _spawn_timer <= 0.0:
			var etype: String = _spawn_queue.pop_front()
			var start_pos := Vector2(GameData.SPAWN_CELL.x * CELL + CELL * 0.5, GameData.SPAWN_CELL.y * CELL + CELL * 0.5)
			_spawn_enemy(etype, start_pos, -1)
			_active_spell.report_source_spawned()
			_update_spell_button()
			_tavern_bet.source_spawned(int(_wave_stats.get("spawned_count", 0)))
			if _mechanic_mode in ["spell", "bet_smith", "bet_thunder", "bet_choice"] and _active_spell.can_cast():
				_on_spell_pressed()
			if _wave_stats.get("interval_factor", 1.0) < 1.0:
				_spawn_timer += _spawn_interval
			else:
				_spawn_timer = _spawn_interval

	if _spawn_queue.is_empty() and enemies_layer.get_child_count() == 0:
		_on_wave_finished()
		
func _build_debug_dropdown() -> void:
	_debug_menu_box = BattleOverlays.create_debug_dropdown(self, [
		["Поставить башню  [D]", _toggle_debug_towers],
		["Открыть карты  [C]", _toggle_debug_cards],
		["Создать волну", func() -> void: _debug_menu_box.visible = false; _open_wave_builder()],
		["Вызвать событие  [E]", _toggle_debug_events],
		["Баланс волны  [B / И]", _toggle_balance_panel],
		["Журналы забегов", _open_run_logs],
	])

func _open_run_logs() -> void:
	_debug_menu_box.hide()
	var folder := ProjectSettings.globalize_path(_run_journal.directory)
	if DirAccess.make_dir_recursive_absolute(folder) != OK or OS.shell_open(folder) != OK:
		_show_msg("Не удалось открыть папку журналов")

func _toggle_balance_panel() -> void:
	if NetworkManager.is_mp:
		return
	_debug_menu_box.hide()
	if not is_instance_valid(_balance_panel):
		_balance_panel = WaveBalancePanel.new()
		add_child(_balance_panel)
	else:
		_balance_panel.visible = not _balance_panel.visible
	if _balance_panel.visible:
		_balance_panel.refresh()

func _toggle_recipe_book() -> void:
	if is_instance_valid(_recipe_book_panel):
		_recipe_book_panel.queue_free()
		_recipe_book_panel = null
	else:
		_open_recipe_book()

func _open_recipe_book() -> void:
	_recipe_book_panel = BattleOverlays.open_recipe_book(self, MatchState.placed_runes, _available_hand(), _pinned_recipe, _pin_recipe)

func _available_hand() -> Array:
	if MatchState.wave_in_progress or (MatchState.tower_placed and not _can_place_at_start()):
		return []
	return MatchState.hand_runes

func _can_place_at_start() -> bool:
	var limit := GameData.STARTING_TOWERS_LIMIT * (2 if NetworkManager.is_mp and NetworkManager.mp_mode == "coop" else 1)
	return MatchState.wave_number == 0 and _tower_nodes.size() < limit

func _pin_recipe(key: String) -> void:
	_pinned_recipe = key
	_update_recipe_tracker()

func _update_recipe_tracker() -> void:
	sidebar.reserve_recipe(not _pinned_recipe.is_empty())
	_stats_visual.compact = _recipe_tracker.visible
	if _pinned_recipe.is_empty():
		return
	var progress := GameData.get_recipe_field_progress(_pinned_recipe, MatchState.placed_runes)
	var hint := GameData.get_recipe_hint(_pinned_recipe, MatchState.placed_runes, _available_hand(), MatchState.max_towers)
	_recipe_tracker.show_recipe(_pinned_recipe, progress, hint)

func _toggle_debug_towers() -> void:
	_debug_menu_box.visible = false
	if is_instance_valid(_debug_tower_panel):
		_debug_tower_panel.queue_free()
		_debug_tower_panel = null
		_debug_picked_tower.clear()
	else:
		_debug_tower_panel = BattleOverlays.open_debug_tower_picker(self, func(spec: Dictionary):
			_debug_picked_tower = spec
			if is_instance_valid(_debug_tower_panel):
				_debug_tower_panel.queue_free()
				_debug_tower_panel = null
			_show_msg("Кликните по стене для установки башни")
		)


func _toggle_debug_cards() -> void:
	_debug_menu_box.visible = false
	var existing := get_node_or_null("GodCardsOverlay")
	if existing:
		existing.queue_free()
	else:
		_show_god_cards_popup()

func _toggle_debug_events() -> void:
	_debug_menu_box.visible = false
	if is_instance_valid(_debug_event_panel):
		_debug_event_panel.queue_free()
		_debug_event_panel = null
	else:
		_debug_event_panel = BattleOverlays.open_debug_event_picker(self, func(ekey: String) -> void:
			if is_instance_valid(_debug_event_panel):
				_debug_event_panel.queue_free()
				_debug_event_panel = null
			_apply_debug_weather(ekey)
		)

func _apply_debug_weather(ekey: String) -> void:
	if ekey.is_empty():
		_debug_forced_weather = null
		MatchState.active_weather = null
		_recalculate_all_auras()
		_refresh_ui()
		_show_msg("Событие отменено")
		return

	var w_cfg: Dictionary = GameData.WEATHER_EVENTS.get(ekey, {})
	if MatchState.wave_in_progress:
		MatchState.active_weather = ekey
		_weather_timer = float(w_cfg.get("lightning_interval", 3.5))
		_recalculate_all_auras()
		_refresh_ui()
		_show_msg("Событие: %s!" % str(w_cfg.get("name", ekey)))
	else:
		_debug_forced_weather = ekey
		_show_msg("Событие «%s» запланировано на следующую волну" % str(w_cfg.get("name", ekey)))

func _open_wave_builder() -> void:
	if is_instance_valid(_wave_builder_panel):
		_wave_builder_panel.queue_free()
	_wave_builder_panel = BattleOverlays.open_wave_builder(self, _debug_override_wave, func(new_wave: Array[String]):
		_debug_override_wave = new_wave.duplicate()
		if not _debug_override_wave.is_empty():
			_show_msg("Кастомная волна готова (%d врагов)" % _debug_override_wave.size())
	)

func _on_reroll_pressed() -> void:
	if MatchState.selected_rune_index < 0:
		return
	if MatchState.gold < MatchState.get_reroll_cost():
		_show_msg("Не хватает золота на перековку!")
		return
	var allowed := GameData.get_allowed_runes_for_current_mode(SaveManager.get_unlocked_runes_list())
	if _forge_mark:
		_show_forge_choice(allowed)
		return
	if RuneManager.reroll_hand_rune(MatchState.hand_runes, MatchState.selected_rune_index, allowed):
		MatchState.spend_gold(MatchState.get_reroll_cost())
		MatchState.rerolls_count += 1
		AudioManager.play_sfx("coin", 0, 0.5)
		_refresh_ui()

func _show_forge_choice(allowed: Array) -> void:
	var idx := MatchState.selected_rune_index
	if idx < 0 or idx >= MatchState.hand_runes.size():
		return
	var current := str(MatchState.hand_runes[idx].get("type", ""))
	var options: Array[String] = []
	for rune in allowed:
		var rune_name := str(rune)
		if rune_name != current and rune_name not in options:
			options.append(rune_name)
			if options.size() >= 2: break
	if options.size() < 2:
		# The design promises two different open types. If the unlocked pool
		# cannot provide them, keep the reward useful as an extra normal reroll.
		if RuneManager.reroll_hand_rune(MatchState.hand_runes, idx, allowed):
			_forge_mark = false
			MatchState.spend_gold(MatchState.get_reroll_cost())
			MatchState.rerolls_count += 1
			AudioManager.play_sfx("coin", 0, 0.5)
			_show_msg("Клеймо: доступен только один тип — руна перекована")
			_refresh_ui()
		return
	var popup := Panel.new()
	popup.name = "ForgeChoiceOverlay"
	popup.position = Vector2(560, 180)
	popup.size = Vector2(800, 220)
	popup.z_index = 100
	UiTheme.style_panel(popup, Color(0.04, 0.07, 0.11, 0.97), Color("#dab770"), 2)
	add_child(popup)
	var label := Label.new()
	label.text = "Клеймо кузнеца — выбери тип руны"
	label.position = Vector2(20, 20)
	label.size = Vector2(760, 35)
	label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	popup.add_child(label)
	for i in options.size():
		var btn := Button.new()
		btn.text = options[i]
		btn.position = Vector2(45 + i * 360, 85)
		btn.size = Vector2(320, 80)
		UiTheme.style_button(btn, true)
		var selected_type: String = options[i]
		btn.pressed.connect(_apply_forge_choice.bind(popup, idx, selected_type))
		popup.add_child(btn)

func _apply_forge_choice(popup: Panel, idx: int, selected_type: String) -> void:
	if idx < 0 or idx >= MatchState.hand_runes.size():
		return
	var rune := MatchState.hand_runes[idx]
	if not rune is Dictionary:
		return
	if not MatchState.spend_gold(MatchState.get_reroll_cost()):
		_show_msg("Не хватает золота!")
		return
	MatchState.rerolls_count += 1
	rune["type"] = selected_type
	MatchState.hand_runes[idx] = rune
	_forge_mark = false
	AudioManager.play_sfx("coin", 0, 0.5)
	if is_instance_valid(popup):
		popup.queue_free()
	# Do not rebuild the hand while the choice button is dispatching its signal.
	call_deferred("_refresh_ui")
func _open_pause_menu() -> void:
	if get_node_or_null("PauseOverlay") != null:
		return
	get_tree().paused = true
	var pause := PauseMenu.new()
	pause.name = "PauseOverlay"
	pause.restart_requested.connect(func():
		_finish_wave_stats("interrupted")
		MatchState.reset_for_new_run()
		var bonuses: Dictionary = SaveManager.get_upgrade_bonuses()
		MatchState.hand_runes = RuneManager.generate_hand(1, int(bonuses.get("extra_rune", 0)), int(bonuses.get("rune_luck", 0)), GameData.get_allowed_runes_for_current_mode(SaveManager.get_unlocked_runes_list()))
		get_tree().reload_current_scene()
	)
	pause.main_menu_requested.connect(func():
		_finish_wave_stats("interrupted")
		if NetworkManager.is_mp:
			NetworkManager.disconnect_net()
		get_tree().change_scene_to_file("res://scenes/main_menu/MainMenu.tscn")
	)
	add_child(pause)

func _input(event: InputEvent) -> void:
	if _is_game_over:
		return
	if (event is InputEventKey and event.pressed and not event.echo and not NetworkManager.is_mp
			and event.get_modifiers_mask() == 0 and (event.physical_keycode == KEY_B or event.keycode == KEY_B)):
		_toggle_balance_panel()
		get_viewport().set_input_as_handled()
		return
	var wave_preview := get_node_or_null("WavePreviewOverlay")
	if wave_preview != null:
		if event is InputEventKey and event.pressed and event.keycode == KEY_ESCAPE:
			wave_preview.queue_free()
			get_viewport().set_input_as_handled()
		return
	if _input_ctrl != null:
		_input_ctrl.handle_input(event)

func _toggle_opponent_view() -> void:
	if is_instance_valid(_opponent_view):
		_opponent_view.queue_free()
		_opponent_view = null
	elif MatchState.wave_in_progress:
		_opponent_view = OpponentField.new()
		add_child(_opponent_view)
		_opponent_view.update_snapshot(_opponent_snapshot)

func _try_place_wall(cell: Vector2i) -> void:
	if MatchState.walls_placed >= MatchState.max_walls:
		_show_msg("Лимит стен на волну исчерпан!")
		return
	if MatchState.placed_runes.has(cell) or cell == GameData.SPAWN_CELL or cell in GameData.CHECKPOINTS or cell in GameData.BLOCKED_CELLS:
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
func _select_enemy(enemy: Enemy) -> void:
	sidebar.show_page(0)
	_selected_enemy = enemy
	_selected_cell = Vector2i(-1, -1)
	MatchState.selected_rune_index = -1
	navigation.selected_enemy = enemy
	_refresh_ui()

func _on_spell_pressed() -> void:
	if not MatchState.wave_in_progress or not _active_spell.can_cast() or MatchState.spell_cd > 0.0:
		return
	var lvl := int(SaveManager.get_upgrade_bonuses().get("upgrade_lightning", 0))
	var targets := _get_front_enemies(GameData.SPELL_BASE_TARGETS + lvl)
	if targets.is_empty():
		return
	var spell_cost := MatchState.get_spell_cost()
	if not MatchState.spend_gold(spell_cost):
		_show_msg("Не хватает золота на молнию!")
		return
	if not _active_spell.consume():
		MatchState.add_gold(spell_cost)
		return
	MatchState.spells_cast_count += 1
	MatchState.spell_cd = maxf(4.0, GameData.SPELL_COOLDOWN - 1.0 * float(lvl))
	var damage := (GameData.SPELL_BASE_DAMAGE + float(MatchState.wave_number) * GameData.SPELL_DAMAGE_PER_WAVE) * (1.0 + 0.15 * float(lvl))
	for target in targets:
		_record_damage(target.take_damage(damage, "magic", "direct"), "spell", "thunder", target.global_position)
		_on_lightning(PackedVector2Array([target.global_position + Vector2(0, -180), target.global_position]), Color("#78e6ff"))
		if is_instance_valid(_atmosphere):
			_atmosphere.trigger_lightning(_atmosphere.to_local(target.global_position))
	_show_msg("Молния!")
	_refresh_ui()

func _on_frost_pressed() -> void:
	if not MatchState.wave_in_progress or MatchState.frost_cd > 0.0:
		return
	var lvl := int(SaveManager.get_upgrade_bonuses().get("upgrade_frost", 0))
	var targets := _get_front_enemies(GameData.FROST_BASE_TARGETS + lvl)
	if targets.is_empty():
		return
	if not MatchState.spend_gold(MatchState.get_frost_cost()):
		_show_msg("Не хватает золота на ледяной шквал!")
		return
	MatchState.frost_spells_count += 1
	MatchState.frost_cd = maxf(5.0, GameData.FROST_COOLDOWN - 1.0 * float(lvl))
	var duration := GameData.FROST_BASE_DURATION + 0.4 * float(lvl)
	for target in targets:
		target.apply_stun(duration)
		_spawn_skill_ring(target.global_position, 38.0, Color("#8be9fd"), 0.35)
	_show_msg("Ледяной шквал!")
	_refresh_ui()

func _on_rage_pressed() -> void:
	if not MatchState.wave_in_progress or MatchState.rage_cd > 0.0:
		return
	if not MatchState.spend_gold(MatchState.get_rage_cost()):
		_show_msg("Не хватает золота на боевой клич!")
		return
	var lvl := int(SaveManager.get_upgrade_bonuses().get("upgrade_rage", 0))
	MatchState.rage_spells_count += 1
	MatchState.rage_buff_timer = GameData.RAGE_BASE_DURATION + 0.75 * float(lvl)
	MatchState.rage_cd = maxf(6.0, GameData.RAGE_COOLDOWN - 1.5 * float(lvl))
	for cell_key: Vector2i in _tower_nodes.keys():
		var t: Tower = _tower_nodes[cell_key]
		if is_instance_valid(t):
			_spawn_skill_ring(t.global_position, 44.0, Color("#dab770"), 0.45)
	_update_rage_tint()
	_show_msg("Боевой клич!")
	_refresh_ui()

func _get_front_enemies(limit: int) -> Array[Enemy]:
	var list: Array[Enemy] = []
	for node in enemies_layer.get_children():
		var e := node as Enemy
		if e != null and e.alive:
			list.append(e)
	list.sort_custom(func(a: Enemy, b: Enemy) -> bool:
		return _adaptive_balance.depth(a) > _adaptive_balance.depth(b))
	if list.size() > limit:
		list.resize(limit)
	return list

func _load_medallion_textures() -> Array[ImageTexture]:
	if not _medallion_textures.is_empty() or not ResourceLoader.exists("res://assets/images/skill-medallions.png"):
		return _medallion_textures
	var img: Image = Image.load_from_file("res://assets/images/skill-medallions.png")
	if img.is_compressed():
		img.decompress()
	var qw: int = img.get_width() / 4
	var qh: int = img.get_height()
	for qi in 4:
		var q: Image = img.get_region(Rect2i(qi * qw, 0, qw, qh))
		for y in qh:
			for x in qw:
				var c: Color = q.get_pixel(x, y)
				var b: float = maxf(c.r, maxf(c.g, c.b))
				if b < 0.08:
					c.a = 0.0
				elif b < 0.18:
					c.a *= (b - 0.08) / 0.10
				q.set_pixel(x, y, c)
		var used: Rect2i = q.get_used_rect()
		if used.size.x > 0 and used.size.y > 0:
			q = q.get_region(used)
		_medallion_textures.append(ImageTexture.create_from_image(q))
	return _medallion_textures

func _make_skill_medallion(index: int, pos: Vector2, tooltip: String) -> TextureButton:
	var btn := TextureButton.new()
	btn.position = pos
	btn.custom_minimum_size = Vector2(52, 52)
	btn.size = Vector2(52, 52)
	btn.ignore_texture_size = true
	btn.stretch_mode = TextureButton.STRETCH_KEEP_ASPECT_CENTERED
	btn.tooltip_text = tooltip
	btn.focus_mode = Control.FOCUS_NONE
	btn.mouse_default_cursor_shape = Control.CURSOR_POINTING_HAND
	var texs := _load_medallion_textures()
	if index < texs.size():
		btn.texture_normal = texs[index]
		btn.texture_disabled = texs[index]
	var price := Label.new()
	price.name = "Price"
	price.position = Vector2(12, 39)
	price.size = Vector2(28, 14)
	price.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	price.add_theme_font_size_override("font_size", 10)
	price.add_theme_color_override("font_color", UiTheme.COL_GOLD)
	var pbox := StyleBoxFlat.new()
	pbox.bg_color = Color("#0b1118e0")
	pbox.border_color = Color("#dab770")
	pbox.set_border_width_all(1)
	pbox.set_corner_radius_all(6)
	price.add_theme_stylebox_override("normal", pbox)
	price.mouse_filter = Control.MOUSE_FILTER_IGNORE
	btn.add_child(price)
	var cd := Label.new()
	cd.name = "Cd"
	cd.set_anchors_preset(Control.PRESET_FULL_RECT)
	cd.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	cd.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	cd.add_theme_font_size_override("font_size", 18)
	cd.add_theme_color_override("font_color", Color("#ffd77a"))
	cd.add_theme_constant_override("outline_size", 3)
	cd.add_theme_color_override("font_outline_color", Color("#040b13"))
	cd.mouse_filter = Control.MOUSE_FILTER_IGNORE
	cd.visible = false
	btn.add_child(cd)
	$HudTop.add_child(btn)
	return btn

func _update_medallion(btn: TextureButton, vis: bool, dis: bool, cost: int, cd: float) -> void:
	if not is_instance_valid(btn):
		return
	btn.visible = vis
	btn.disabled = dis or cd > 0.0
	if cd > 0.0:
		btn.modulate = Color(0.45, 0.45, 0.5)
	elif btn.disabled:
		btn.modulate = Color(0.55, 0.55, 0.6)
	else:
		btn.modulate = Color.WHITE
	var price := btn.get_node_or_null("Price") as Label
	if price != null:
		price.text = str(cost)
	var cd_label := btn.get_node_or_null("Cd") as Label
	if cd_label != null:
		cd_label.visible = cd > 0.0
		if cd > 0.0:
			cd_label.text = str(int(ceilf(cd)))

func _spawn_skill_ring(pos: Vector2, radius: float, color: Color, dur: float) -> void:
	var ring := Line2D.new()
	ring.position = fx_layer.to_local(pos)
	ring.width = 4.0
	ring.default_color = color
	var pts := PackedVector2Array()
	for i in 25:
		var a := TAU * float(i) / 24.0
		pts.append(Vector2(cos(a), sin(a)) * radius)
	ring.points = pts
	fx_layer.add_child(ring)
	var tw := ring.create_tween()
	tw.set_parallel(true)
	tw.tween_property(ring, "scale", Vector2(1.6, 1.6), dur)
	tw.tween_property(ring, "modulate:a", 0.0, dur)
	tw.chain().tween_callback(ring.queue_free)

func _update_rage_tint() -> void:
	var on := MatchState.rage_buff_timer > 0.0
	for cell_key: Vector2i in _tower_nodes.keys():
		var t: Tower = _tower_nodes[cell_key]
		if is_instance_valid(t) and t.sprite != null:
			t.sprite.modulate = Color(1.2, 1.12, 0.85) if on else Color.WHITE

func _on_bottle_pressed() -> void:
	if not MatchState.wave_in_progress or not _active_spell.consume_bottle():
		return
	_active_spell.used = false
	_active_spell.charge = 0.5
	MatchState.spell_cd = 0.0
	_on_spell_pressed()

func _on_bet_pressed() -> void:
	if _tavern_bet.accepted or not _tavern_bet.offered:
		return
	if _tavern_bet.accept():
		_bet_pending_accept = true
		_run_journal.event("bet_accepted", {"wave": MatchState.wave_number + 1, "extra_count": _tavern_bet.extra_count})
		_show_msg("Колокол прозвучал: +%d врагов" % _tavern_bet.extra_count)
		_refresh_ui()

func _show_bet_reward_popup() -> void:
	if get_node_or_null("BetRewardOverlay") != null:
		return
	var panel := Panel.new()
	panel.name = "BetRewardOverlay"
	panel.position = Vector2(560, 180)
	panel.size = Vector2(800, 230)
	UiTheme.style_panel(panel, Color(0.04, 0.07, 0.11, 0.97), Color("#dab770"), 2)
	add_child(panel)
	var title := Label.new()
	title.text = "Пари выиграно — выбери награду"
	title.position = Vector2(20, 18)
	title.size = Vector2(760, 40)
	title.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	title.add_theme_font_size_override("font_size", 24)
	panel.add_child(title)
	for spec in [["forge_mark", "Клеймо кузнеца", "Следующая перековка: выбор из двух типов"], ["thunder_bottle", "Гром в бутылке", "Дополнительная точечная молния на следующей волне"]]:
		var btn := Button.new()
		btn.text = "%s\n%s" % [spec[1], spec[2]]
		btn.position = Vector2(25 + (380 if spec[0] == "thunder_bottle" else 0), 80)
		btn.size = Vector2(350, 105)
		btn.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		UiTheme.style_button(btn, true)
		var kind: String = spec[0]
		btn.pressed.connect(func():
			if _tavern_bet.choose_reward(kind):
				if kind == "thunder_bottle": _active_spell.bottle_ready = true
				else: _forge_mark = true
				_run_journal.event("bet_reward_selected", {"wave": MatchState.wave_number, "reward": _tavern_bet.reward})
				panel.queue_free()
				_refresh_ui()
		)
		panel.add_child(btn)

func _on_field_left_click(cell: Vector2i) -> void:
	_selected_enemy = null
	navigation.selected_enemy = null
	var has_obj := MatchState.placed_runes.has(cell)
	if has_obj:
		sidebar.show_page(0)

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

		if obj.get("type") == "wall":
			if MatchState.tower_placed and not _can_place_at_start():
				_show_msg("Лимит исчерпан. Следующая башня — после волны.")
				_selected_cell = cell
				_refresh_ui()
				return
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
	t.position = _cell_center(cell)
	towers_layer.add_child(t)
	if ttype == "tower":
		t.setup_rune(cell, key, lvl)
	else:
		t.setup_recipe(cell, key)
	t.shoot_requested.connect(_on_tower_shoot)
	t.aura_damage_dealt.connect(_on_aura_damage)
	_tower_nodes[cell] = t
	_recalculate_all_auras()
	if _tower_fx != null:
		_tower_fx.start(MatchState.placed_runes.get(cell, {}), cell)

func _recalculate_all_auras() -> void:
	for tower: Tower in _tower_nodes.values():
		if is_instance_valid(tower):
			tower.recalculate_aura_bonus()


func _spawn_wall_visual(cell: Vector2i) -> Node2D:
	var holder := Node2D.new()
	holder.position = _cell_center(cell)
	towers_layer.add_child(holder)

	var tex_path := "res://assets/images/wall-moss-v2.png"
	if not ResourceLoader.exists(tex_path):
		tex_path = "res://assets/images/wall.png"

	if ResourceLoader.exists(tex_path):
		var spr := Sprite2D.new()
		spr.texture = load(tex_path)
		var tsize := spr.texture.get_size()
		var wall_px: float = float(CELL) * 1.08
		spr.scale = Vector2(wall_px / maxf(1.0, tsize.x), wall_px / maxf(1.0, tsize.y))
		holder.add_child(spr)
	else:
		var rect := ColorRect.new()
		rect.position = Vector2(-CELL * 0.5 + 3, -CELL * 0.5 + 3)
		rect.size = Vector2(CELL - 6, CELL - 6)
		rect.color = Color("#6e6e78")
		rect.mouse_filter = Control.MOUSE_FILTER_IGNORE
		holder.add_child(rect)
	return holder

func _on_tower_shoot(start_pos: Vector2, tgt: Enemy, dmg: float, src_type: String, src_key: String, school: String, stats: Dictionary) -> void:
	var p := PROJECTILE_SCENE.instantiate() as Projectile
	projectiles_layer.add_child(p)
	p.setup(start_pos, tgt, dmg, src_type, src_key, school, stats)
	p.hit_enemy.connect(_on_projectile_hit)
	p.critical_hit.connect(_on_critical_hit)
	p.splash_triggered.connect(_on_splash.bind(p.combat_stats))
	p.lightning_triggered.connect(_on_lightning)
	p.fire_zone_requested.connect(_on_fire_zone_requested)
	if "reset_cd_on_kill" in GameData.get_effects(stats):
		var shooter_cell := _world_to_cell(_world_root.to_local(start_pos))
		p.killed_enemy.connect(func(_e: Enemy):
			var t: Tower = _tower_nodes.get(shooter_cell)
			if is_instance_valid(t):
				t.cooldown = 0.0
		)

func _on_fire_zone_requested(pos: Vector2, radius_cells: float, dps: float, duration_sec: float, src_type: String, src_key: String) -> void:
	var r_px: float = radius_cells * CELL
	var zone := Node2D.new()
	zone.position = fx_layer.to_local(pos)
	var ring := Line2D.new()
	ring.width = 3.0
	ring.default_color = Color("#ff6e32", 0.75)
	var pts := PackedVector2Array()
	for i in range(25):
		var ang := i * TAU / 24.0
		pts.append(Vector2(cos(ang), sin(ang)) * r_px)
	ring.points = pts
	zone.add_child(ring)
	fx_layer.add_child(zone)

	var timer := Timer.new()
	timer.wait_time = 0.25
	timer.autostart = true
	zone.add_child(timer)
	var elapsed := 0.0
	timer.timeout.connect(func():
		if not MatchState.wave_in_progress:
			zone.queue_free()
			return
		var dt := 0.25 * MatchState.game_speed
		elapsed += dt
		if elapsed >= duration_sec:
			zone.queue_free()
			return
		for node in enemies_layer.get_children():
			var e := node as Enemy
			if e != null and e.alive and e.global_position.distance_to(pos) <= r_px + e.hit_radius:
				e.apply_burn(dps, 0.4, src_type, src_key)
	)

func _on_lightning(points: PackedVector2Array, col: Color) -> void:
	if not preload("res://scripts/ui/CombatVisuals.gd").effects_enabled:
		return
	var fx_rng := RandomNumberGenerator.new()
	fx_rng.seed = absi(points.size() * 7919 + int(points[0].x) * 97 + int(points[0].y) * 53)
	var jagged := PackedVector2Array()
	for i in range(points.size()):
		var local_p := fx_layer.to_local(points[i])
		if i > 0:
			var prev_p := fx_layer.to_local(points[i - 1])
			var mid := (prev_p + local_p) * 0.5 + Vector2(fx_rng.randf_range(-14.0, 14.0), fx_rng.randf_range(-14.0, 14.0))
			jagged.append(mid)
		jagged.append(local_p)

	var line := Line2D.new()
	line.add_to_group("combat_fx_lightning")
	line.points = jagged
	line.width = 3.5
	line.default_color = col
	fx_layer.add_child(line)

	var tw := create_tween()
	tw.tween_property(line, "modulate:a", 0.0, 0.22 / maxf(MatchState.game_speed, 0.01))
	tw.tween_callback(line.queue_free)


func _on_projectile_hit(enemy: Enemy, dealt: float, src_type: String, src_key: String) -> void:
	_record_damage(dealt, src_type, src_key, enemy.global_position)
	if dealt > 0.0 and MatchState.patron_god == "thor":
		_patron_fx.record_thor_hit(fx_layer.to_local(enemy.global_position))

func _on_critical_hit(enemy: Enemy, _dealt: float, _src_type: String, _src_key: String) -> void:
	if MatchState.patron_god == "loki":
		_patron_fx.record_loki_crit(fx_layer.to_local(enemy.global_position))

func _on_aura_damage(_enemy: Enemy, dealt: float, src_type: String, src_key: String) -> void:
	_record_damage(dealt, src_type, src_key, Vector2.ZERO)

func _on_splash(pos: Vector2, radius_cells: float, dmg: float, recipe_key: String, exclude: Enemy, school: String, stats: Dictionary) -> void:
	var r_px := radius_cells * CELL
	var ring := Line2D.new()
	ring.position = fx_layer.to_local(pos)
	ring.width = 3.0
	ring.default_color = MatchState.recipe_stats.get(recipe_key, {}).get("color", Color("#ffbe5a"))
	var pts := PackedVector2Array()
	for i in range(33):
		var ang := i * TAU / 32.0
		pts.append(Vector2(cos(ang), sin(ang)) * r_px)
	ring.points = pts
	fx_layer.add_child(ring)
	var tw := create_tween()
	tw.tween_property(ring, "modulate:a", 0.0, 0.25)
	tw.tween_callback(ring.queue_free)

	var effects := GameData.get_effects(stats)
	var pierce := float(stats.get("armor_pierce", 0.0)) if "armor_pierce" in effects else 0.0
	var splash_damage := dmg * float(stats.get("splash_factor", 0.5))
	for node in enemies_layer.get_children():
		var e := node as Enemy
		if e and e.alive and e != exclude and e.global_position.distance_to(pos) <= r_px + e.hit_radius:
			var dealt := e.take_damage(splash_damage, school, "splash", pierce)

			if dealt > 0.0:
				if "fracture" in effects:
					e.apply_fracture(stats)
				_record_damage(dealt, "recipe", recipe_key, Vector2.ZERO)


func _record_damage(amount: float, src_type: String, src_key: String, popup_pos: Vector2) -> void:
	MatchState.total_damage += amount
	var disp: String = src_key if src_type == "rune" else str(MatchState.recipe_stats.get(src_key, {}).get("name", src_key))
	MatchState.damage_by_source[disp] = MatchState.damage_by_source.get(disp, 0.0) + amount
	if popup_pos != Vector2.ZERO:
		var ft := FLOATING_TEXT_SCENE.instantiate() as FloatingText
		fx_layer.add_child(ft)
		ft.setup(fx_layer.to_local(popup_pos) + Vector2(0, -20), str(int(roundf(amount))), Color("#ffdc64"))
	_stats_visual.queue_redraw()
func _trigger_storm_lightning() -> void:
	var w_cfg: Dictionary = GameData.WEATHER_EVENTS.get("storm", {})
	var alive_enemies: Array[Enemy] = []
	for node in enemies_layer.get_children():
		var e := node as Enemy
		if e and e.alive:
			alive_enemies.append(e)
	var active_towers: Array[Tower] = []
	for t: Tower in _tower_nodes.values():
		if is_instance_valid(t):
			active_towers.append(t)

	var candidates: Array = []
	candidates.append_array(alive_enemies)
	candidates.append_array(active_towers)
	if candidates.is_empty():
		return

	var target_node = candidates.pick_random()
	if is_instance_valid(_atmosphere):
		_atmosphere.trigger_lightning(_atmosphere.to_local(target_node.global_position))
	_on_lightning(PackedVector2Array([target_node.global_position + Vector2(0, -140), target_node.global_position]), Color("#ffe16e"))

	if target_node is Enemy:
		var victim := target_node as Enemy
		var dmg := victim.max_hp * float(w_cfg.get("lightning_hp_pct", 0.10))
		var dealt := victim.take_damage(dmg, "magic", "direct")
		if dealt > 0.0:
			var ft := FLOATING_TEXT_SCENE.instantiate() as FloatingText
			fx_layer.add_child(ft)
			ft.setup(fx_layer.to_local(victim.global_position) + Vector2(0, -25), str(int(roundf(dealt))), Color("#ffe16e"))
	elif target_node is Tower:
		var tower := target_node as Tower
		var block_sec := float(w_cfg.get("tower_disable_sec", 2.0))
		tower.disable_for(block_sec)
		var ft := FLOATING_TEXT_SCENE.instantiate() as FloatingText
		fx_layer.add_child(ft)
		ft.setup(fx_layer.to_local(tower.global_position) + Vector2(0, -25), "БЛОК %sс" % String.num(block_sec, 1), Color("#ffe16e"))

func _on_start_wave_pressed() -> void:
	if MatchState.wave_in_progress or not MatchState.tower_placed:
		return
	var endless: bool = GameData.DIFFICULTY_MODES.get(MatchState.difficulty, {}).get("endless", false)
	if not endless and MatchState.wave_number >= GameData.MAX_WAVES:
		return

	if _mp.is_active():
		var both_ready := _mp.toggle_ready()
		_refresh_ui()
		if not both_ready:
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
	if _mp.is_active() and not _mp.local_ready:
		_mp.toggle_ready()
	_launch_wave_now()

func _update_versus_timer_ui() -> void:
	if not is_instance_valid(_versus_timer_label):
		return
	if _mp.prep_timer <= 0.0 or MatchState.wave_in_progress:
		_versus_timer_label.visible = false
		return
	_versus_timer_label.visible = true
	var secs := int(ceilf(_mp.prep_timer))
	var paused_tag := "" if (_mp.local_ready or _mp.peer_ready) else " (ПАУЗА)"
	_versus_timer_label.text = "Таймер: %02d:%02d%s" % [secs / 60, secs % 60, paused_tag]

# Чистый расчёт для панели и запуска. Не выбирает погоду и не расходует случайные числа.
func _wave_budget_info(next_wave: int) -> Dictionary:
	var predicted := _get_adaptive_wave_budget(next_wave)
	var budget := predicted
	var base := -1
	if predicted > 0 and _debug_forced_weather == null:
		base = WavePowerModelAPI.budget(next_wave, 0.0)
		budget = _adaptive_balance.apply_to_budget(predicted, base, next_wave)
	return {"wave": next_wave, "budget": budget, "base_budget": base, "predicted_budget": predicted,
		"interval_factor": _adaptive_balance.interval_factor(next_wave) if base > 0 else 1.0}

func get_next_wave_plan() -> Dictionary:
	var next_wave := MatchState.wave_number + 1
	if _prepared_wave != next_wave:
		_prepared_wave = next_wave
		_prepared_seed = randi()
		_prepared_queue.clear()
		_prepared_budget = -1
		_prepared_weather = null
		if next_wave >= 11 and randf() < GameData.WEATHER_CHANCE:
			_prepared_weather = str(GameData.WEATHER_EVENTS.keys().pick_random())
	var weather: Variant = _debug_forced_weather if _debug_forced_weather != null else _prepared_weather
	var plan := _wave_budget_info(next_wave)
	var budget: int = plan.budget
	if budget != _prepared_budget or _prepared_queue.is_empty() or weather != _prepared_event:
		_prepared_event = weather
		_prepared_budget = budget
		var allowed := SaveManager.get_unlocked_monsters_list()
		if budget > 0:
			var rng := RandomNumberGenerator.new()
			rng.seed = _prepared_seed
			_prepared_queue = WaveBuilder.campaign_queue(next_wave, allowed, budget, GameData.WEATHER_EVENTS.get(str(weather), {}), rng)
		else:
			_prepared_queue = WaveBuilder.build_wave_queue(next_wave, [], allowed)
	var queue: Array[String] = _prepared_queue.duplicate()
	if not _debug_override_wave.is_empty():
		queue = _debug_override_wave.duplicate()
	else:
		queue = preload("res://scripts/battle/OpeningBalance.gd").adjust(queue, next_wave, MatchState.placed_runes)
	var hp_factor := WavePowerModelAPI.fixed_hp_factor(next_wave, budget, GameData.WEATHER_EVENTS.get(str(weather), {}))
	plan.merge({"queue": queue, "weather": weather, "hp_factor": hp_factor})
	return plan

func _get_adaptive_wave_budget(wave_num: int) -> int:
	if NetworkManager.is_mp or wave_num >= GameData.POWER_7S.size() or not _debug_override_wave.is_empty() or GameData.DIFFICULTY_MODES.get(MatchState.difficulty, {}).get("endless", false):
		return -1
	var power := WavePowerModelAPI.estimate_towers_damage_7s(_tower_nodes, _path_line.points, GameData.WAVE_CONFIG.has(wave_num))
	return WavePowerModelAPI.budget(wave_num, power)

func _next_wave_summary() -> String:
	var plan := get_next_wave_plan()
	var counts := {}
	for key: String in plan.queue:
		counts[key] = int(counts.get(key, 0)) + 1
	var parts: Array[String] = []
	for key: String in counts:
		parts.append("%s ×%d" % [str(GameData.enemy_types.get(key, {}).get("name", key)), counts[key]])
	var weather_name := str(GameData.WEATHER_EVENTS.get(str(plan.weather), {}).get("name", "Без события"))
	return "Волна %d · %s\n%s" % [plan.wave, weather_name, ", ".join(parts)]

func _launch_wave_now() -> void:
	if MatchState.wave_in_progress or not _pending_cards.is_empty():
		return
	if NetworkManager.is_coop_client():
		return
	var solo_plan: Dictionary = get_next_wave_plan() if not NetworkManager.is_mp else {}
	var custom := not _debug_override_wave.is_empty() or _debug_forced_weather != null
	_wave_hp_factor = float(solo_plan.get("hp_factor", 1.0))
	_mp.reset_turn_state()
	MatchState.wave_number += 1
	MatchState.reset_wave_economy()
	MatchState.active_weather = null
	if not solo_plan.is_empty():
		MatchState.active_weather = solo_plan.weather
		_debug_forced_weather = null
		_weather_timer = float(GameData.WEATHER_EVENTS.get(str(MatchState.active_weather), {}).get("lightning_interval", 3.5))
		if MatchState.active_weather != null:
			_show_msg("Событие: %s!" % str(GameData.WEATHER_EVENTS[MatchState.active_weather].name))
	elif _debug_forced_weather != null:
		MatchState.active_weather = _debug_forced_weather
		_debug_forced_weather = null
		var w_cfg: Dictionary = GameData.WEATHER_EVENTS.get(str(MatchState.active_weather), {})
		_weather_timer = float(w_cfg.get("lightning_interval", 3.5))
		_show_msg("Событие: %s!" % str(w_cfg.get("name", "")))
	elif MatchState.wave_number >= 11 and randf() < GameData.WEATHER_CHANCE:
		var wkeys: Array = GameData.WEATHER_EVENTS.keys()
		MatchState.active_weather = str(wkeys.pick_random())
		var w_cfg: Dictionary = GameData.WEATHER_EVENTS.get(str(MatchState.active_weather), {})
		_weather_timer = float(w_cfg.get("lightning_interval", 3.5))
		_show_msg("Событие: %s!" % str(w_cfg.get("name", "")))

	var allowed_m := SaveManager.get_unlocked_monsters_list()
	var incoming := _mp.consume_incoming_wave()
	if not solo_plan.is_empty():
		_spawn_queue.assign(solo_plan.queue)
	elif not incoming.is_empty():
		_spawn_queue = incoming
	else:
		_spawn_queue = WaveBuilder.build_wave_queue(MatchState.wave_number, _debug_override_wave, allowed_m)
		if not NetworkManager.is_mp and _debug_override_wave.is_empty():
			_spawn_queue = preload("res://scripts/battle/OpeningBalance.gd").adjust(_spawn_queue, MatchState.wave_number, MatchState.placed_runes)
	_tavern_bet.reset_for_wave(MatchState.wave_number, _spawn_queue)
	if _tavern_bet.offered:
		_run_journal.event("bet_offered", {"wave": MatchState.wave_number, "original_count": _tavern_bet.original_count, "extra_count": _tavern_bet.extra_count})
	if _mechanic_mode in ["bet_smith", "bet_thunder", "bet_choice"] and _tavern_bet.offered:
		_bet_pending_accept = true
	if _bet_pending_accept and _tavern_bet.offered:
		_tavern_bet.accept()
		var ordinary: Array[String] = []
		for key in _spawn_queue:
			if key not in GameData.boss_types:
				ordinary.append(key)
		for i in range(_tavern_bet.extra_count):
			if not ordinary.is_empty():
				_spawn_queue.append(ordinary[i % ordinary.size()])
	_bet_pending_accept = false
	_active_spell.begin_wave(_spawn_queue.size(), _active_spell.bottle_available)

	_debug_override_wave.clear()
	_wave_stats = {}
	_adaptive_balance.begin_wave()
	if not solo_plan.is_empty() and not _spawn_queue.is_empty():
		var spent := 0
		if solo_plan.base_budget > 0:
			var weather_cfg: Dictionary = GameData.WEATHER_EVENTS.get(str(solo_plan.weather), {})
			for key in _spawn_queue:
				spent += WavePowerModelAPI.enemy_cost(key, MatchState.wave_number, weather_cfg)
		_wave_start_tavern_hp = MatchState.tavern_hp
		_wave_stats = {"wave": MatchState.wave_number, "base_budget": solo_plan.base_budget,
			"interval_factor": solo_plan.interval_factor, "duration_seconds": 0.0,
			"modifiers": _adaptive_balance.modifiers(MatchState.wave_number) if solo_plan.base_budget > 0 else {},
			"eligible_count": 0, "elite_count": 0, "bosses": [], "max_depth": 0.0,
			"spawn_hp": 0.0, "depths": [], "alive": 0, "peak_alive": 0,
			"predicted_budget": solo_plan.predicted_budget, "target_budget": solo_plan.budget,
			"actual_wave_cost": roundi(spent * _wave_hp_factor), "planned_count": _spawn_queue.size(),
			"spawned_count": 0, "leaked_enemies": 0, "clear_time": 0.0, "depth_sum": 0.0}
	_wave_stats.merge({"bet_offered": _tavern_bet.offered, "bet_extra_count": _tavern_bet.extra_count, "bet_accepted": _tavern_bet.accepted})
	_spawn_timer = 0.0
	_spawn_interval = float(GameData.WAVE_SPAWN_INTERVALS.get(MatchState.wave_number, 60)) / 60.0
	_spawn_interval *= float(solo_plan.get("interval_factor", 1.0))
	if not _wave_stats.is_empty():
		_run_journal.start(_wave_stats, _spawn_queue, _spawn_interval, _wave_hp_factor, _adaptive_balance, custom)
	MatchState.wave_in_progress = true
	MatchState.selected_rune_index = -1
	_recalculate_all_auras()

	var has_boss := false
	var boss_key := ""
	for k in _spawn_queue:
		if k in GameData.boss_types:
			has_boss = true
			boss_key = k
			break
	AudioManager.play_music("boss" if has_boss else "battle")
	AudioManager.play_sfx("wave_start", 0, 0.55)
	if has_boss:
		_show_boss_banner(boss_key)
	_refresh_ui()

func _show_boss_banner(boss_key: String) -> void:
	BossFxLayer.show_intro(self, boss_key)

func _spawn_enemy(etype: String, pos: Vector2, cp_idx: int, as_shadow_clone: bool = false, summoned := false) -> void:
	if not _wave_stats.is_empty():
		_wave_stats.spawned_count += 1
	var e := ENEMY_SCENE.instantiate() as Enemy
	e.is_shadow_clone = as_shadow_clone
	if as_shadow_clone:
		var w_cfg: Dictionary = GameData.WEATHER_EVENTS.get(str(MatchState.active_weather), {})
		e.event_incoming_mult = float(w_cfg.get("split_incoming_mult", 0.75))
	enemies_layer.add_child(e)
	var mods: Dictionary = _wave_stats.get("modifiers", {})
	var boss := etype in GameData.boss_types
	if not mods.is_empty() and not boss and not as_shadow_clone and not summoned:
		_wave_stats.eligible_count += 1
		# Spread elites through the queue without consuming the weather/combat RNG.
		if floori(_wave_stats.eligible_count * mods.elite_share) > _wave_stats.elite_count:
			e.is_elite = true
			_wave_stats.elite_count += 1
	e.setup(etype, MatchState.wave_number, pos, cp_idx, _wave_hp_factor * float(mods.get("hp", 1.0)))
	e.base_speed *= float(mods.get("speed", 1.0))
	e.speed = e.base_speed
	if not _wave_stats.is_empty():
		_wave_stats.spawn_hp += e.hp
		_wave_stats.alive += 1
		_wave_stats.peak_alive = maxi(_wave_stats.alive, _wave_stats.peak_alive)
		if boss:
			var entry := {"type": etype, "spawn_seconds": _wave_stats.duration_seconds, "outcome": "alive"}
			_wave_stats.bosses.append(entry)
			e.set_meta("boss_stats", entry)
	if as_shadow_clone:
		e.abilities.erase("split_rats")
		e.scale = Vector2(0.82, 0.82)
		e.modulate = Color(0.85, 0.72, 1.0, 0.95)
	e.reached_tavern.connect(_on_enemy_reached_tavern)
	e.died.connect(_on_enemy_killed_gold)
	if not _wave_stats.is_empty():
		e.died.connect(_record_enemy_depth)
	e.poison_damage_dealt.connect(_on_aura_damage)
	e.spawn_minion_requested.connect(func(mk, mpos, mcp):
		var clone_mode := (str(MatchState.active_weather) == "shadow_split")
		_spawn_enemy(mk, mpos, mcp, clone_mode, true)
	)


func _on_enemy_killed_gold(enemy: Enemy) -> void:
	if NetworkManager.is_coop_client():
		return
	var ft := FLOATING_TEXT_SCENE.instantiate() as FloatingText
	fx_layer.add_child(ft)
	ft.setup(fx_layer.to_local(enemy.global_position) + Vector2(0, -34), "+%d" % enemy.reward, UiTheme.COL_GOLD)

func _on_gold_changed(new_gold: int) -> void:
	if is_instance_valid(_gold_label):
		_gold_label.text = "Золото: %d" % new_gold
	_update_spell_button()
	if is_instance_valid(_reroll_btn):
		_reroll_btn.disabled = MatchState.selected_rune_index < 0 or MatchState.gold < MatchState.get_reroll_cost()
	if is_instance_valid(target_btn) and target_btn.visible:
		target_btn.disabled = MatchState.wave_in_progress or MatchState.gold < GameData.DOWNGRADE_TOWER_COST
	if is_instance_valid(delete_btn) and delete_btn.visible:
		delete_btn.disabled = MatchState.wave_in_progress or MatchState.gold < GameData.DELETE_OBJ_COST

func _record_enemy_depth(enemy: Enemy, leaked := false) -> void:
	if _wave_stats.is_empty():
		return
	var depth := 1.0 if leaked else _adaptive_balance.depth(enemy)
	_wave_stats.depth_sum += depth
	_wave_stats.depths.append(depth)
	_wave_stats.max_depth = maxf(_wave_stats.max_depth, depth)
	_wave_stats.alive -= 1
	if enemy != null and enemy.has_meta("boss_stats"):
		var entry: Dictionary = enemy.get_meta("boss_stats")
		entry.depth = depth
		entry.lifetime_seconds = _wave_stats.duration_seconds - entry.spawn_seconds
		entry.outcome = "leaked" if leaked else "killed"

func _on_enemy_reached_tavern(enemy: Enemy) -> void:
	if not _wave_stats.is_empty():
		_wave_stats.leaked_enemies += 1
		_record_enemy_depth(enemy, true)
	_tavern_bet.close_on_breach()
	AudioManager.play_sfx("tavern_hit", 100, 0.9)
	MatchState.damage_tavern(GameData.TAVERN_DAMAGE_PER_ENEMY)
	_refresh_ui()

func _exit_tree() -> void:
	_finish_wave_stats("interrupted")

func _finish_wave_stats(outcome: String) -> void:
	if not _wave_stats.is_empty():
		if outcome in ["defeat", "interrupted"]:
			for child in enemies_layer.get_children():
				if child is Enemy and child.alive and child.has_meta("boss_stats"):
					var entry: Dictionary = child.get_meta("boss_stats")
					if entry.outcome == "alive":
						entry.depth = _adaptive_balance.depth(child)
						entry.lifetime_seconds = _wave_stats.duration_seconds - entry.spawn_seconds
		_wave_stats.depths.sort()
		var count: int = _wave_stats.depths.size()
		_wave_stats.p90_depth = _wave_stats.depths[ceili(count * 0.9) - 1] if count else 0.0
		_wave_stats.erase("depths")
		_wave_stats.max_tavern_hp = MatchState.max_tavern_hp
		_wave_stats.mean_depth = _wave_stats.depth_sum / maxi(1, _wave_stats.spawned_count)
		_wave_stats.tavern_hp = MatchState.tavern_hp
		_wave_stats.tavern_damage = maxi(0, _wave_start_tavern_hp - MatchState.tavern_hp)
		if _wave_stats.base_budget > 0 and outcome in ["cleared", "victory"]:
			_adaptive_balance.record_wave(_wave_stats)
		_run_journal.finish(_wave_stats, outcome, _adaptive_balance)
		_wave_stats = {}

func _on_wave_finished() -> void:
	var bet_result: Dictionary = _tavern_bet.finish(int(_wave_stats.get("leaked_enemies", 0)))
	if _tavern_bet.accepted:
		_run_journal.event("bet_result", {"wave": MatchState.wave_number, "won": bool(bet_result.get("won", false)), "leaked_enemies": int(_wave_stats.get("leaked_enemies", 0))})
	if not _wave_stats.is_empty():
		_wave_stats.merge({"bet_won": bool(bet_result.get("won", false)), "bet_reward": str(bet_result.get("reward", ""))})
	var endless: bool = GameData.DIFFICULTY_MODES.get(MatchState.difficulty, {}).get("endless", false)
	var victory := not endless and MatchState.wave_number >= GameData.MAX_WAVES
	_finish_wave_stats("victory" if victory else "cleared")
	MatchState.wave_in_progress = false
	MatchState.rage_buff_timer = 0.0
	_update_rage_tint()
	MatchState.completed_waves = MatchState.wave_number
	if _mp.is_coop() and NetworkManager.is_host:
		NetworkManager.send_command({"act": "coop_wave_finished", "wave": MatchState.wave_number, "damage": MatchState.total_damage, "hp": MatchState.tavern_hp})
	if endless:
		var run_stats: Dictionary = SaveManager.data["stats"]
		run_stats["best_endless_wave"] = maxi(int(run_stats.get("best_endless_wave", 0)), MatchState.completed_waves)
	if victory:
		_on_game_over(true)
		return

	AudioManager.play_sfx("coin", 0, 0.6)
	var w_cfg: Dictionary = GameData.WEATHER_EVENTS.get(str(MatchState.active_weather), {})
	if MatchState.tavern_regen > 0 and not w_cfg.get("disable_regen", false):
		var before_hp := MatchState.tavern_hp
		MatchState.tavern_hp = mini(MatchState.max_tavern_hp, MatchState.tavern_hp + MatchState.tavern_regen)
		var healed := MatchState.tavern_hp - before_hp
		if healed > 0 and MatchState.patron_god == "freya":
			_patron_fx.record_freya_heal(navigation.to_local(navigation.porch), healed)
			_show_msg("+%d HP" % healed)
	var bonus_walls: int = int(w_cfg.get("bonus_walls_after", 0))
	MatchState.active_weather = null

	SaveManager.evaluate_achievements(MatchState.wave_number, MatchState.total_damage)
	var b: Dictionary = SaveManager.get_upgrade_bonuses()
	var allowed_r := GameData.get_allowed_runes_for_current_mode(SaveManager.get_unlocked_runes_list())
	MatchState.hand_runes = RuneManager.generate_hand(
		MatchState.wave_number,
		int(b.get("extra_rune", 0)),
		int(b.get("rune_luck", 0)) + MatchState.bonus_rune_luck,
		allowed_r
	)

	_mp.on_wave_completed(MatchState.wave_number)
	_recalculate_all_auras()
	MatchState.selected_rune_index = -1
	MatchState.walls_placed = -bonus_walls
	MatchState.tower_placed = false
	MatchState.reroll_used = false
	if _tavern_bet.won and _tavern_bet.reward == "choice":
		if _mechanic_mode == "bet_smith":
			_forge_mark = true
		elif _mechanic_mode in ["bet_thunder", "bet_choice"]:
			_active_spell.bottle_ready = true
		else:
			_show_bet_reward_popup()
		_run_journal.event("bet_reward_offered", {"wave": MatchState.wave_number, "rewards": _tavern_bet.rewards.duplicate()})
	if bonus_walls > 0:
		_show_msg("Награда за набег: +%d стена на эту волну!" % bonus_walls)
	_refresh_ui()


	if MatchState.wave_number % 10 == 5 and not NetworkManager.is_coop_client():
		if is_instance_valid(_recipe_book_panel):
			_toggle_recipe_book()
		_show_god_cards_popup()
	elif is_instance_valid(_recipe_book_panel) and not _recipe_book_panel.is_queued_for_deletion():
		# Новая рука и достижения меняют доступные шаги в открытой книге.
		_recipe_book_panel.queue_free()
		_open_recipe_book()


func _on_speed_pressed() -> void:
	MatchState.speed_level_index = (MatchState.speed_level_index + 1) % GameData.SPEED_LEVELS.size()
	MatchState.game_speed = GameData.SPEED_LEVELS[MatchState.speed_level_index]
	speed_btn.text = "x%d" % int(MatchState.game_speed)

func _on_downgrade_tower_pressed() -> void:
	if MatchState.wave_in_progress:
		return
	if not MatchState.placed_runes.has(_selected_cell):
		return
	var data: Dictionary = MatchState.placed_runes[_selected_cell]
	if data.get("type") != "tower" or int(data.get("level", 1)) <= 1:
		return
	if not MatchState.spend_gold(GameData.DOWNGRADE_TOWER_COST):
		_show_msg("Не хватает золота!")
		return
	_apply_rune_downgrade(_selected_cell)
	if NetworkManager.is_mp and NetworkManager.mp_mode == "coop":
		NetworkManager.send_command({"act": "downgrade", "x": _selected_cell.x, "y": _selected_cell.y})
	AudioManager.play_sfx("click", 80, 0.5)
	_refresh_ui()

func _apply_rune_downgrade(c: Vector2i) -> void:
	if not MatchState.placed_runes.has(c):
		return
	var data: Dictionary = MatchState.placed_runes[c]
	if data.get("type") != "tower":
		return
	var cur_lvl := int(data.get("level", 1))
	if cur_lvl <= 1:
		return
	var prev_lvl := cur_lvl - 1
	data["level"] = prev_lvl
	if _tower_nodes.has(c):
		_tower_nodes[c].setup_rune(c, str(data["rune"]), prev_lvl)
	_recalculate_all_auras()


func _on_delete_obj_pressed() -> void:
	if MatchState.wave_in_progress:
		return
	if not MatchState.placed_runes.has(_selected_cell):
		return
	if not MatchState.spend_gold(GameData.DELETE_OBJ_COST):
		_show_msg("Не хватает золота!")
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
	_recalculate_all_auras()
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
	var other: Dictionary = MatchState.placed_runes[second_c]
	if target_c == second_c or data.get("type") != "tower" or other.get("type") != "tower":
		return
	if data.get("rune") != other.get("rune") or int(data.get("level", 1)) != int(other.get("level", 1)) or int(data.get("level", 1)) >= 5:
		return
	if not MatchState.spend_gold(GameData.MERGE_BASE_COST + int(data["level"]) * GameData.MERGE_COST_PER_LEVEL):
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
	_recalculate_all_auras()
	if _tower_fx != null:
		_tower_fx.start(MatchState.placed_runes[target_c], target_c, [second_c])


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
	if _pinned_recipe == rkey:
		_pin_recipe("")
	if not NetworkManager.is_coop_client():
		SaveManager.discover_secret_recipe(rkey)
	if MatchState.first_recipe_key.is_empty():
		MatchState.first_recipe_key = rkey
		MatchState.first_recipe_wave = MatchState.wave_number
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
	_recalculate_all_auras()
	if _tower_fx != null:
		_tower_fx.start(MatchState.placed_runes[target_cell], target_cell, cells)


func _on_tavern_damaged(new_hp: int, max_hp: int) -> void:
	sidebar.set_health(new_hp, max_hp)
	if _selected_cell == Vector2i(-1, -1):
		_update_info_panel()
	if NetworkManager.is_mp:
		NetworkManager.send_state_sync({"tavern_hp": new_hp})


func _on_game_over(won: bool) -> void:
	if _is_game_over:
		return
	_is_game_over = true
	_finish_wave_stats("victory" if won else "defeat")
	if is_instance_valid(_balance_panel):
		_balance_panel.hide()
	var top_sources: Array = []
	for source in MatchState.damage_by_source.keys():
		top_sources.append({"name": str(source), "damage": int(MatchState.damage_by_source[source])})
	top_sources.sort_custom(func(a: Dictionary, b: Dictionary): return int(a["damage"]) > int(b["damage"]))

	top_sources = top_sources.slice(0, 3)
	if _mp.is_coop() and NetworkManager.is_host:
		NetworkManager.send_command({"act": "coop_game_over", "won": won, "completed": MatchState.completed_waves, "damage": MatchState.total_damage, "wave": MatchState.wave_number, "top_sources": top_sources})
	_mp.match_ended = true
	MatchState.wave_in_progress = false
	_spawn_queue.clear()

	if is_instance_valid(_debug_menu_box):
		_debug_menu_box.visible = false
	if is_instance_valid(_debug_tower_panel):
		_debug_tower_panel.queue_free()
	if is_instance_valid(_wave_builder_panel):
		_wave_builder_panel.queue_free()
	if is_instance_valid(_versus_panel):
		_versus_panel.queue_free()

	if _mp.is_versus() and not won:
		NetworkManager.send_command({"act": "versus_lost"})
	AudioManager.play_sfx("win" if won else "lose", 0, 0.85)

	var waves_passed: int = MatchState.completed_waves
	var bonus: int = GameData.SILVER_WIN_BONUS if won else GameData.SILVER_LOSE_BONUS
	var diff_cfg: Dictionary = GameData.DIFFICULTY_MODES.get(MatchState.difficulty, {})
	var silver_mult: float = float(diff_cfg.get("silver_mult", 1.0))
	var earned: int = int(roundf(float(waves_passed * GameData.SILVER_PER_WAVE + bonus) * silver_mult))
	# The host owns the run economy.  A co-op client may show the result screen,
	# but must not duplicate the host's silver in its local save.
	var local_reward := not NetworkManager.is_coop_client()
	if local_reward:
		SaveManager.data["silver"] = int(SaveManager.data.get("silver", 0)) + earned
	var stats: Dictionary = SaveManager.data.get("stats", {}).duplicate()
	stats["total_waves_passed"] = int(stats.get("total_waves_passed", 0)) + waves_passed
	stats["total_damage"] = int(stats.get("total_damage", 0)) + int(MatchState.total_damage)
	if won:
		stats["total_wins"] = int(stats.get("total_wins", 0)) + 1
	else:
		stats["total_losses"] = int(stats.get("total_losses", 0)) + 1
	stats["max_wave_reached"] = maxi(int(stats.get("max_wave_reached", 0)), MatchState.wave_number)
	if bool(diff_cfg.get("endless", false)):
		stats["best_endless_wave"] = maxi(int(stats.get("best_endless_wave", 0)), waves_passed)
	if local_reward:
		SaveManager.data["stats"] = stats
		SaveManager.evaluate_achievements()
		SaveManager.save_game()
	var end_panel := Panel.new()
	end_panel.name = "Results"
	end_panel.z_index = 90
	end_panel.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	add_child(end_panel)
	var result_art := TextureRect.new()
	var landscape := AtlasTexture.new()
	landscape.atlas = preload("res://assets/images/run-results.png")
	var half := landscape.atlas.get_height() / 2.0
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
	lbl.text = "Пройдено волн: %d\nНанесено урона: %d" % [waves_passed, int(MatchState.total_damage)]
	if local_reward:
		lbl.text += "\nПолучено серебра: +%d" % earned
	if not top_sources.is_empty():
		lbl.text += "\n\nЛидеры по урону"
	for source in top_sources:
		lbl.text += "\n%s  ·  %d" % [source["name"], source["damage"]]
	if not MatchState.first_recipe_key.is_empty():
		var first_rec: Dictionary = MatchState.recipe_stats.get(MatchState.first_recipe_key, {})
		lbl.text += "\n\nПервая сборка: %s (волна %d)" % [str(first_rec.get("name", MatchState.first_recipe_key)), MatchState.first_recipe_wave]
	end_panel.add_child(lbl)

	var retry_btn := Button.new()
	retry_btn.text = "Ещё забег"
	UiTheme.style_button(retry_btn, true)
	retry_btn.position = Vector2(144, 700)
	retry_btn.size = Vector2(280, 56)
	retry_btn.add_theme_font_size_override("font_size", 22)
	retry_btn.pressed.connect(func():
		NetworkManager.disconnect_net()
		MatchState.reset_for_new_run()
		var bonuses: Dictionary = SaveManager.get_upgrade_bonuses()
		MatchState.hand_runes = RuneManager.generate_hand(1, int(bonuses.get("extra_rune", 0)), int(bonuses.get("rune_luck", 0)), GameData.get_allowed_runes_for_current_mode(SaveManager.get_unlocked_runes_list()))
		get_tree().change_scene_to_file("res://scenes/battle/Battle.tscn")
	)
	end_panel.add_child(retry_btn)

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
	back_btn.pressed.connect(func():
		if NetworkManager.is_mp:
			NetworkManager.disconnect_net()
		get_tree().change_scene_to_file("res://scenes/main_menu/MainMenu.tscn")
	)
	end_panel.add_child(back_btn)
	if not _run_journal.path.is_empty() and _run_journal.enabled:
		var logs_btn := Button.new()
		logs_btn.name = "RunLogs"
		logs_btn.text = "Журналы забегов"
		logs_btn.position = Vector2(144, 860)
		logs_btn.size = Vector2(280, 56)
		UiTheme.style_button(logs_btn, true)
		logs_btn.pressed.connect(_open_run_logs)
		end_panel.add_child(logs_btn)

func _show_god_cards_popup(offered: Array = []) -> void:
	if get_node_or_null("GodCardsOverlay") != null:
		return
	var common_pool := [
		["damage_boost", "Ярость Уруза", "+5% урона всем башням", false],
		["range_boost", "Взор Хеймдалля", "+0.25 к радиусу башен", false],
		["speed_boost", "Скорость Совело", "+6% к скорости атаки", false],
		["tavern_heal", "Милость Фрейи", "+25 HP таверны", false],
		["tavern_regen", "Стойкость Асов", "+3 к здоровью таверны после каждой волны", false],
		["max_hp", "Щит Валгаллы", "+15 к макс. HP таверны", false],
	]
	var rare_pool := [
		["brokkr_forge", "Кузница Брока", "Уровень до 3 случайных рун на поле +1", true],
		["odin_eye", "Око Одина", "+25% урона по боссам и врагам с >70% HP", true],
		["mimir_wisdom", "Мудрость Мимира", "+30% к шансу рун выше уровнем", true],
		["thor_wrath", "Гнев Тора", "+25% урона башням, собранным по рецептам", true],
		["niflheim_breath", "Дыхание Нифльхейма", "Замедления сильнее на 15%", true],
		["jormungandr_venom", "Яд Мирового Змея", "+50% к урону и длительности яда", true],
		["loki_curse", "Проклятие Локи", "Враги выходят с Меткой (+20% урона)", true],
		["valhalla_echo", "Эхо Вальгаллы", "Ауры Альгиз сильнее в 2 раза", true],
		["berserker_rune", "Руна Берсерка", "До +40% урона при потере HP таверны", true],
		["thunder_hammer", "Молот Громовержца", "+0,5 к радиусу взрыва и +0,5 с оглушения", true],
	]
	var god_cfg: Dictionary = GameData.PATRON_GODS.get(MatchState.patron_god, {})
	var rare_chance: float = 0.22 + float(god_cfg.get("rare_card_bonus", 0.0))
	for i in range(common_pool.size() - 1, -1, -1):
		if not _gift_is_available(str(common_pool[i][0])):
			common_pool.remove_at(i)
	for i in range(rare_pool.size() - 1, -1, -1):
		if not _gift_is_available(str(rare_pool[i][0])):
			rare_pool.remove_at(i)

	var chosen := []
	for i in range(3):
		var use_rare := (not rare_pool.is_empty()) and (randf() < rare_chance or common_pool.is_empty())
		var src := rare_pool if use_rare else common_pool
		var idx := randi() % src.size()
		chosen.append(src[idx])
		src.remove_at(idx)
	if not offered.is_empty():
		chosen = offered
	_pending_cards = chosen
	if _mp.is_coop() and NetworkManager.is_host:
		NetworkManager.send_command({"act": "coop_cards", "cards": chosen})
	var overlay := Panel.new()
	overlay.name = "GodCardsOverlay"
	overlay.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	UiTheme.style_panel(overlay, Color(0.04, 0.07, 0.11, 0.92), Color.TRANSPARENT, 0)
	add_child(overlay)
	var title := Label.new()
	title.text = "ВЫБЕРИ ДАР БОГОВ"
	title.position = Vector2(0, 260)
	title.size = Vector2(1920, 50)
	title.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	title.add_theme_font_size_override("font_size", 34)
	title.modulate = Color("#dab770")
	overlay.add_child(title)
	if not NetworkManager.is_mp:
		var preview := Label.new()
		preview.text = _next_wave_summary()
		preview.position = Vector2(260, 100)
		preview.size = Vector2(1400, 140)
		preview.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		preview.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		overlay.add_child(preview)

	for card_index in chosen.size():
		var card = chosen[card_index]
		var btn := Button.new()
		var rect := get_card_rect(card_index, chosen.size())
		btn.position = rect.position
		btn.size = rect.size
		var is_rare := bool(card[3])
		UiTheme.style_button(btn, is_rare)
		var icon := TextureRect.new()
		icon.position = Vector2(rect.size.x / 2 - 68, 20)
		icon.size = Vector2(136, 136)
		icon.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
		icon.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
		icon.mouse_filter = Control.MOUSE_FILTER_IGNORE
		icon.texture = _load_gift_icon(GIFTS.find(str(card[0])))
		btn.add_child(icon)
		var caption := Label.new()
		caption.position = Vector2(16, 166)
		caption.size = Vector2(rect.size.x - 32, 152)
		caption.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		caption.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		caption.add_theme_font_size_override("font_size", 21)
		caption.modulate = UiTheme.COL_GOLD if is_rare else UiTheme.COL_TEXT
		caption.text = ("%s%s\n\n%s" % ["★ РЕДКИЙ ДАР\n" if is_rare else "", card[1], card[2]])
		btn.add_child(caption)
		var cid: String = card[0]
		btn.pressed.connect(func():
			if NetworkManager.is_coop_client():
				NetworkManager.send_command({"act": "coop_choose_card", "card": cid})
			else:
				_apply_selected_card(cid)
		)
		overlay.add_child(btn)

func get_card_rect(index: int, card_count: int = 3) -> Rect2:
	var width := 340.0
	var gap := 30.0
	var total := float(card_count) * width + float(maxi(card_count - 1, 0)) * gap
	return Rect2(Vector2(960.0 - total * 0.5 + float(index) * (width + gap), 350.0), Vector2(width, 346.0))

func _load_gift_icon(index: int) -> Texture2D:
	var path := "res://assets/images/divine-gifts.png"
	if not ResourceLoader.exists(path) or index < 0 or index >= 16:
		return null
	var atlas := load(path) as Texture2D
	var side := atlas.get_width() / 4.0
	var tex := AtlasTexture.new()
	tex.atlas = atlas
	tex.region = Rect2(float(index % 4) * side, float(index / 4) * side, side, side)
	return tex

func _apply_selected_card(card_id: String) -> void:
	var found: bool = false
	for card in _pending_cards:
		if str(card[0]) == card_id:
			found = true
	if not found:
		return
	_pending_cards.clear()
	AudioManager.play_sfx("coin", 0, 0.6)
	MatchState.apply_card_bonus(card_id)
	if card_id == "brokkr_forge":
		for coord: Vector2i in _tower_nodes:
			if MatchState.placed_runes[coord].get("type") == "tower":
				_tower_nodes[coord].setup_rune(coord, MatchState.placed_runes[coord]["rune"], int(MatchState.placed_runes[coord]["level"]))
	_recalculate_all_auras()
	var overlay := get_node_or_null("GodCardsOverlay")
	if overlay != null:
		overlay.queue_free()
	if _mp.is_coop() and NetworkManager.is_host:
		NetworkManager.send_command({"act": "coop_card_applied", "card": card_id})
	_refresh_ui()

func _gift_is_available(card_id: String) -> bool:
	var current: float = float(MatchState.card_bonuses.get("damage_percent", 0.0))
	match card_id:
		"damage_boost": return current < 30.0
		"speed_boost": return float(MatchState.card_bonuses.get("speed_percent", 0.0)) < 30.0
		"range_boost": return float(MatchState.card_bonuses.get("range", 0.0)) < 1.0
		"tavern_heal": return MatchState.tavern_hp < MatchState.max_tavern_hp
		"tavern_regen": return float(MatchState.card_bonuses.get("tavern_regen", 0.0)) < 12.0
		"max_hp": return float(MatchState.card_bonuses.get("max_hp", 0.0)) < 60.0
		"brokkr_forge":
			for d in MatchState.placed_runes.values():
				if d.get("type") == "tower" and int(d.get("level", 1)) < 5:
					return true
			return false
		"loki_curse": return MatchState.spawn_mark_duration <= 0
		"berserker_rune": return MatchState.desperation_damage_bonus <= 0.0
	return true


func _show_msg(txt: String) -> void:
	message_label.text = txt
	message_label.visible = true
	if _message_tween != null:
		_message_tween.kill()
	_message_tween = create_tween()
	_message_tween.tween_interval(1.8)
	_message_tween.tween_callback(func(): message_label.visible = false)

func _refresh_hand() -> void:
	# Keep the same buttons while selecting or refreshing unrelated HUD elements.
	if _displayed_hand == MatchState.hand_runes:
		for card: TowerVisual.RuneCard in hand_box.get_children():
			card.set_selected(card.get_index() == MatchState.selected_rune_index)
		return

	_displayed_hand = MatchState.hand_runes.duplicate(true)
	for child in hand_box.get_children():
		hand_box.remove_child(child)
		child.queue_free()
	for i in range(MatchState.hand_runes.size()):
		var r: Dictionary = MatchState.hand_runes[i]
		var is_sel: bool = (i == MatchState.selected_rune_index)
		var btn := TowerVisual.create_rune_button(str(r["type"]), int(r["level"]), is_sel, false)
		if i < 9:
			btn.tooltip_text = "Выбрать руну [%d]" % (i + 1)
		btn.custom_minimum_size.y = minf(108.0, floorf(817.0 / MatchState.hand_runes.size()) - 7.0)
		var idx := i

		btn.pressed.connect(func():
			MatchState.selected_rune_index = -1 if MatchState.selected_rune_index == idx else idx
			_refresh_ui()
		)
		hand_box.add_child(btn)


func _update_spell_button() -> void:
	var blocked := NetworkManager.is_mp or not MatchState.wave_in_progress
	var bonuses := SaveManager.get_upgrade_bonuses()
	var lvl_l: int = int(bonuses.get("upgrade_lightning", 0))
	var lvl_f: int = int(bonuses.get("upgrade_frost", 0))
	var lvl_r: int = int(bonuses.get("upgrade_rage", 0))
	var spell_cost := MatchState.get_spell_cost()
	_update_medallion(_spell_btn, true, blocked or not _active_spell.can_cast() or MatchState.gold < spell_cost, spell_cost, MatchState.spell_cd)
	if is_instance_valid(_spell_btn):
		_spell_btn.tooltip_text = "Молния [Q]: %d целей, %.0f урона, КД %.0fс" % [GameData.SPELL_BASE_TARGETS + lvl_l, (GameData.SPELL_BASE_DAMAGE + float(MatchState.wave_number) * GameData.SPELL_DAMAGE_PER_WAVE) * (1.0 + 0.15 * float(lvl_l)), maxf(4.0, GameData.SPELL_COOLDOWN - float(lvl_l))]
	var frost_cost := MatchState.get_frost_cost()
	_update_medallion(_frost_btn, true, blocked or MatchState.gold < frost_cost, frost_cost, MatchState.frost_cd)
	if is_instance_valid(_frost_btn):
		_frost_btn.tooltip_text = "Ледяной шквал [Z]: заморозка %d целей на %.1fс, КД %.0fс" % [GameData.FROST_BASE_TARGETS + lvl_f, GameData.FROST_BASE_DURATION + 0.4 * float(lvl_f), maxf(5.0, GameData.FROST_COOLDOWN - float(lvl_f))]
	var rage_cost := MatchState.get_rage_cost()
	_update_medallion(_rage_btn, true, blocked or MatchState.gold < rage_cost, rage_cost, MatchState.rage_cd)
	if is_instance_valid(_rage_btn):
		_rage_btn.tooltip_text = "Боевой клич [X]: +%d%% скорости атаки на %.1fс, КД %.0fс" % [int((GameData.RAGE_BASE_SPEED_BONUS + 0.10 * float(lvl_r)) * 100.0), GameData.RAGE_BASE_DURATION + 0.75 * float(lvl_r), maxf(6.0, GameData.RAGE_COOLDOWN - 1.5 * float(lvl_r))]
	_update_medallion(_bottle_btn, _active_spell.bottle_available, blocked, 0, 0.0)

func _refresh_ui() -> void:
	_update_recipe_tracker()
	navigation.refresh(_selected_cell)
	var endless: bool = bool(GameData.DIFFICULTY_MODES.get(MatchState.difficulty, {}).get("endless", false)) or MatchState.wave_number > GameData.MAX_WAVES
	var wave_limit: String = "∞" if endless else str(GameData.MAX_WAVES)
	var displayed_wave := MatchState.wave_number + (0 if MatchState.wave_in_progress or _is_game_over else 1)
	wave_label.text = "ВОЛНА  %d / %s" % [displayed_wave, wave_limit]
	if is_instance_valid(_gold_label):
		_gold_label.text = "Золото: %d" % MatchState.gold
	sidebar.set_health(MatchState.tavern_hp, MatchState.max_tavern_hp)
	start_btn.disabled = MatchState.wave_in_progress or not MatchState.tower_placed
	_update_spell_button()
	if is_instance_valid(_bet_btn):
		if not MatchState.wave_in_progress and not _tavern_bet.offered:
			var preview := get_next_wave_plan()
			_tavern_bet.reset_for_wave(int(preview.get("wave", MatchState.wave_number + 1)), preview.get("queue", []))
		_bet_btn.visible = not NetworkManager.is_mp and _tavern_bet.offered
		_bet_btn.disabled = _tavern_bet.accepted or MatchState.wave_in_progress
		_bet_btn.text = "Ещё бочку! +%d" % _tavern_bet.extra_count

	if _mp.is_active():
		start_btn.text = "Готов ✓" if _mp.local_ready else "Готов"
	else:
		start_btn.text = "Волна идёт" if MatchState.wave_in_progress else "Начать волну"

	if is_instance_valid(_versus_btn):
		var q_tag := " | отряд: %d" % _mp.versus_send_queue.size() if not _mp.versus_send_queue.is_empty() else ""
		_versus_btn.text = "Орда [V]: %d%s" % [_mp.versus_budget, q_tag]
		_versus_btn.disabled = _is_game_over or MatchState.wave_in_progress or _mp.local_ready

	_update_versus_timer_ui()
	if is_instance_valid(_enemy_hp_label):
		_enemy_hp_label.text = "Соперник: %d HP" % _mp.enemy_tavern_hp

	_refresh_hand()

	if _reroll_btn:
		var reroll_cost := MatchState.get_reroll_cost()
		_reroll_btn.disabled = MatchState.selected_rune_index < 0 or MatchState.gold < reroll_cost
		_reroll_btn.text = "Перековать (%d)" % reroll_cost
		_reroll_btn.tooltip_text = "Клеймо кузнеца: выбрать один из двух типов" if _forge_mark else "Заменить выбранную руну"

	hand_status.text = "Башня: %s\nНа поле: %d/%d\nСтены: %d/%d" % [
		"1/1" if MatchState.tower_placed else "0/1",
		_tower_nodes.size(), MatchState.max_towers,
		MatchState.walls_placed, MatchState.max_walls
	]

	_stats_visual.queue_redraw()
	_update_info_panel()

const EFFECT_NAMES := {
	"crit": "критический удар", "poison": "яд", "slow": "замедление", "stun": "оглушение",
	"mark": "метка", "execute": "добивание", "splash": "урон по площади",
	"chain_lightning": "цепная молния", "armor_pierce": "пробивание брони",
	"aura_damage": "аура урона", "aura_speed": "аура скорости", "aura_slow": "аура замедления"
}

func _update_info_panel() -> void:
	for child in craft_box.get_children():
		craft_box.remove_child(child)
		child.queue_free()
	info_label.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	info_panel.tooltip_text = ""
	if is_instance_valid(_selected_enemy) and _selected_enemy.alive:
		target_btn.visible = false
		delete_btn.visible = false
		info_label.custom_minimum_size = Vector2(248, 0)
		var e: Enemy = _selected_enemy
		sidebar.set_title("%s%s" % ["★ " if e.boss_visual else "", e.enemy_name])
		var elines := PackedStringArray([
			"Здоровье: %d / %d HP" % [int(ceilf(maxf(0.0, e.hp))), int(roundf(e.max_hp))],
			"Скорость: %s кл./с" % String.num(e.speed / maxf(1.0, float(CELL)), 2),
		])
		var ab_names := PackedStringArray()
		for ab: String in e.abilities:
			ab_names.append(str(GameData.ENEMY_ABILITY_NAMES.get(ab, ab)))
		if not ab_names.is_empty():
			elines.append("Способности:\n" + ", ".join(ab_names))
		var statuses := PackedStringArray()
		if e.poison_timer > 0.0:
			var st_s := " ×%d" % e.poison_stacks if e.poison_stacks > 1 else ""
			statuses.append("Яд%s (%d ур./с, %sс)" % [st_s, roundi(e.poison_dps * maxi(1, e.poison_stacks)), String.num(e.poison_timer, 1)])
		if e.burn_timer > 0.0:
			statuses.append("Горение (%d ур./с, %sс)" % [roundi(e.burn_dps), String.num(e.burn_timer, 1)])
		if e.mark_timer > 0.0:
			statuses.append("Метка +%d%% (%sс)" % [roundi((e.mark_factor - 1.0) * 100.0), String.num(e.mark_timer, 1)])
		if e.fracture_stacks > 0:
			statuses.append("Раскол ×%d (+%d%% физ.)" % [e.fracture_stacks, roundi(e.fracture_stacks * e.fracture_bonus * 100.0)])
		if e.slow_timer > 0.0 or e.aura_slow_timer > 0.0:
			statuses.append("Замедление")
		if e.stun_timer > 0.0:
			statuses.append("Оглушение (%sс)" % String.num(e.stun_timer, 1))
		if e.antiheal_timer > 0.0:
			statuses.append("Антихил (-%d%%)" % roundi((1.0 - e.antiheal_mult) * 100.0))
		if e.shield_active > 0.0 or e.nix_invulnerable:
			statuses.append("Неуязвимость")
		if not statuses.is_empty():
			elines.append("Эффекты:\n" + ", ".join(statuses))
		info_label.text = "\n".join(elines)
		return

	if not MatchState.placed_runes.has(_selected_cell):
		target_btn.visible = false
		delete_btn.visible = false
		if MatchState.wave_in_progress:
			sidebar.set_title("В БОЮ")
			info_label.text = "Выберите врага, чтобы увидеть его здоровье, способности и действующие эффекты.\n\nВыберите башню, чтобы проверить её характеристики."
		else:
			sidebar.set_title("ПОДГОТОВКА")
			info_label.text = "ПКМ  ·  Поставить стену\nЛКМ  ·  Выбрать руну и установить её на стену\n\nAlt  ·  Показать ауры\nR  ·  Открыть рецепты"
			if not NetworkManager.is_mp and not _is_game_over:
				sidebar.show_scouts(craft_box, get_next_wave_plan())
		return

	delete_btn.visible = true
	delete_btn.text = "Удалить (%d)" % GameData.DELETE_OBJ_COST
	delete_btn.disabled = MatchState.wave_in_progress or MatchState.gold < GameData.DELETE_OBJ_COST
	delete_btn.tooltip_text = "Удаление доступно между волнами" if MatchState.wave_in_progress else ("Не хватает золота" if MatchState.gold < GameData.DELETE_OBJ_COST else "")
	var data: Dictionary = MatchState.placed_runes[_selected_cell]
	var ttype: String = data["type"]
	info_label.custom_minimum_size = Vector2(248, 0)

	if ttype == "wall":
		sidebar.set_title("Стена")
		info_label.text = "Блокирует путь врагам"
		target_btn.visible = false
		return

	var t: Tower = _tower_nodes[_selected_cell]
	var cur_lvl := int(data.get("level", 1))
	target_btn.visible = (ttype == "tower" and cur_lvl > 1)
	if target_btn.visible:
		target_btn.text = "Понизить (%d)" % GameData.DOWNGRADE_TOWER_COST
		target_btn.disabled = MatchState.wave_in_progress or MatchState.gold < GameData.DOWNGRADE_TOWER_COST
		target_btn.tooltip_text = "Понижение доступно между волнами" if MatchState.wave_in_progress else ("Не хватает золота" if MatchState.gold < GameData.DOWNGRADE_TOWER_COST else "Уменьшает уровень руны на 1 (удобно для рецептов)")
	var st := t.get_stats()
	var tier_tag: String = " [Т%d]" % int(st.get("tier", 2)) if ttype == "recipe_tower" else ""
	var title: String = "%s · ур. %d" % [data.rune, data.level] if ttype == "tower" else str(st.name) + tier_tag
	var is_aura: bool = st.attack_mode == "aura"

	sidebar.set_title(title)
	var lines := PackedStringArray()
	if GameData.is_elemental_mode_active(MatchState.difficulty):
		var elem_id: String = str(data.get("rune", "")) if ttype == "tower" else str(data.get("recipe", ""))
		lines.append("Стихия: %s" % str(GameData.get_tower_element(ttype, elem_id).get("name", "")))
	lines.append("Радиус: %s" % str(st.range))

	if st.has("damage") and float(st.get("damage", 0.0)) > 0.0:
		var school: String = {"physical": "Физический", "magic": "Магический", "hybrid": "Гибридный"}.get(st.damage_school, "")
		lines.append("%s урон%s: %s" % [school, "/с" if is_aura else "", String.num(st.damage, 2)])
	if not is_aura:
		var speed := float(st.attack_speed) * (1.0 + t.cached_aura_bonus) * t._get_hex_debuff()
		lines.append("Атак в секунду: %s" % String.num(speed, 2))
	var desc_parts := GameData.describe_recipe_effects(st)
	if not desc_parts.is_empty():
		lines.append("\n".join(desc_parts))
	info_label.text = "\n".join(lines)

	if ttype == "tower":
		var merge_cells := RuneManager.get_merge_cells(MatchState.placed_runes, _selected_cell)
		if merge_cells.size() >= 2:
			var merge_cost := GameData.MERGE_BASE_COST + int(data["level"]) * GameData.MERGE_COST_PER_LEVEL
			var mbtn := Button.new()
			mbtn.text = "Объединить (%d)" % merge_cost
			mbtn.disabled = MatchState.gold < merge_cost
			Sidebar.style_action(mbtn, true)
			mbtn.pressed.connect(func(): _merge_selected_runes(merge_cells))
			craft_box.add_child(mbtn)

	for rkey: String in MatchState.recipe_stats.keys():
		if not SaveManager.is_recipe_unlocked(rkey):
			continue
		if not RuneManager.get_recipe_cells(rkey, MatchState.placed_runes, _selected_cell).is_empty():
			var cbtn := Button.new()
			var rec: Dictionary = MatchState.recipe_stats[rkey]
			var rec_damage := String.num(rec.damage, 2)
			var rec_range := String.num(rec.range, 2)
			var damage_label := "Урон/с" if rec.attack_mode == "aura" else "Урон"
			cbtn.text = "Собрать: %s" % rec.get("name", rkey)
			cbtn.tooltip_text = "%s\n%s: %s\nРадиус: %s\nЗаменяет руны на поле" % [rec.name, damage_label, rec_damage, rec_range]
			Sidebar.style_action(cbtn)
			cbtn.focus_mode = Control.FOCUS_ALL
			cbtn.add_theme_color_override("font_color", rec.get("color", UiTheme.COL_TEXT))
			var rk := rkey
			var recipe_short := cbtn.text
			var recipe_detail := "%s\n%s: %s   Радиус: %s" % [rec.name, damage_label, rec_damage, rec_range]
			cbtn.mouse_entered.connect(func(): cbtn.text = recipe_detail)
			cbtn.mouse_exited.connect(func(): cbtn.text = recipe_short)
			cbtn.focus_entered.connect(func(): cbtn.text = recipe_detail)
			cbtn.focus_exited.connect(func(): cbtn.text = recipe_short)
			cbtn.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
			cbtn.custom_minimum_size = Vector2(0, 64)
			cbtn.pressed.connect(func(): _craft_recipe(rk))
			cbtn.mouse_entered.connect(navigation.show_recipe.bind(rk))
			cbtn.mouse_exited.connect(navigation.show_recipe.bind(""))
			cbtn.focus_entered.connect(navigation.show_recipe.bind(rk))
			cbtn.focus_exited.connect(navigation.show_recipe.bind(""))
			craft_box.add_child(cbtn)
	if craft_box.get_child_count() == 0 and ttype == "tower":
		var unavailable := Label.new()
		unavailable.text = "Для сборки нужны подходящие руны на поле."
		unavailable.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		unavailable.add_theme_color_override("font_color", UiTheme.COL_DIM)
		craft_box.add_child(unavailable)

func _toggle_versus_builder() -> void:
	if _is_game_over or not _mp.is_versus() or MatchState.wave_in_progress or _mp.local_ready:
		return
	if is_instance_valid(_versus_panel):
		_versus_panel.queue_free()
		_versus_panel = null
	else:
		_versus_panel = VersusOverlay.open_builder(self, _mp, func():
			_refresh_ui()
		)


func net_apply_wall(c: Vector2i) -> void:
	if c.x < 0 or c.x >= GameData.GRID_COLS or c.y < 0 or c.y >= GameData.GRID_ROWS:
		return
	if c == GameData.SPAWN_CELL or c in GameData.CHECKPOINTS or not Pathfinder.is_path_valid(MatchState.placed_runes, c):
		return
	if not MatchState.placed_runes.has(c):
		MatchState.placed_runes[c] = {"type": "wall", "rune": "стена", "level": 0}
		_wall_nodes[c] = _spawn_wall_visual(c)
		_update_path_preview()

func net_apply_tower(c: Vector2i, rune_name: String, lvl: int) -> void:
	if not GameData.RUNES_CONFIG.has(rune_name) or lvl < 1 or lvl > 5:
		return
	if c.x < 0 or c.x >= GameData.GRID_COLS or c.y < 0 or c.y >= GameData.GRID_ROWS:
		return
	if _wall_nodes.has(c):
		_wall_nodes[c].queue_free()
		_wall_nodes.erase(c)
	MatchState.placed_runes[c] = {"type": "tower", "rune": rune_name, "level": lvl}
	_spawn_tower_node(c, "tower", rune_name, lvl)
	_refresh_ui()

func net_apply_craft(rkey: String, cells_list: Array[Vector2i], target_c: Vector2i) -> void:
	if not RuneManager.can_craft_cells(rkey, cells_list, MatchState.placed_runes, target_c):
		return
	_apply_recipe_craft(rkey, cells_list, target_c)
	_recalculate_all_auras()
	_refresh_ui()

func net_apply_merge(target_c: Vector2i, second_c: Vector2i) -> void:
	_apply_rune_merge(target_c, second_c)
	_recalculate_all_auras()
	_refresh_ui()

func net_apply_downgrade(c: Vector2i) -> void:
	_apply_rune_downgrade(c)
	_refresh_ui()


func net_apply_delete(c: Vector2i) -> void:
	if _wall_nodes.has(c):
		_wall_nodes[c].queue_free()
		_wall_nodes.erase(c)
	if _tower_nodes.has(c):
		_tower_nodes[c].queue_free()
		_tower_nodes.erase(c)
	MatchState.placed_runes.erase(c)
	_recalculate_all_auras()
	_update_path_preview()
	_refresh_ui()

func on_mp_ready_changed(both_ready: bool) -> void:
	_update_versus_timer_ui()
	if both_ready:
		_launch_wave_now()
	else:
		_refresh_ui()

func net_on_opponent_lost() -> void:
	_on_game_over(true)

func _on_net_state_sync(payload: Dictionary) -> void:
	if payload.has("field"):
		var snapshot: Dictionary = payload["field"]
		if _mp.is_versus():
			_opponent_snapshot = snapshot
			_mp.enemy_tavern_hp = int(snapshot.get("hp", 100))
			if is_instance_valid(_opponent_view):
				_opponent_view.update_snapshot(snapshot)
		elif NetworkManager.is_coop_client() and not _is_game_over:
			if int(snapshot["wave"]) < MatchState.wave_number or (bool(snapshot["active"]) and int(snapshot["wave"]) <= MatchState.completed_waves):
				return
			if bool(snapshot["active"]) and not MatchState.wave_in_progress:
				_mp.reset_turn_state()
			MatchState.wave_number = int(snapshot["wave"])
			MatchState.wave_in_progress = bool(snapshot["active"])
			MatchState.tavern_hp = int(snapshot["hp"])
			MatchState.max_tavern_hp = int(snapshot["max_hp"])
			MatchState.active_weather = snapshot["weather"]
			MatchState.game_speed = float(snapshot["speed"])
			MatchState.total_damage = float(snapshot["damage"])
			MatchState.damage_by_source = snapshot["sources"]
			MatchState.gold = int(snapshot.get("gold", MatchState.gold))
			var patron_view: Dictionary = snapshot.get("patron_view", {})
			if is_instance_valid(_patron_fx):
				_patron_fx.set_patron(str(patron_view.get("theme", "none")))
				_patron_fx.apply_snapshot(patron_view.get("effects", []))
			FieldSnapshot.apply_board(self, snapshot)
			FieldSnapshot.apply_enemies(self, snapshot)
			_refresh_ui()
	if payload.has("tavern_hp"):
		_mp.enemy_tavern_hp = int(payload["tavern_hp"])
		if is_instance_valid(_enemy_hp_label):
			_enemy_hp_label.text = "Соперник: %d HP" % _mp.enemy_tavern_hp
