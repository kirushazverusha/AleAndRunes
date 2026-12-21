class_name BattleInputController
extends RefCounted

const MAX_ZOOM := 1.85
const KEY_PAN_SPEED := 680.0


# Единый реестр управления (используется и в логике боя, и в окне «Управление»)
const CONTROL_BINDINGS: Array[Array] = [
	["ПКМ по клетке", "Поставить стену"],
	["ЛКМ по клетке / руне", "Поставить башню на стену или выбрать объект"],
	["СКМ / WASD / Стрелки", "Двигать камеру по карте"],
	["Колёсико мыши / Home", "Приблизить или отдалить карту / сбросить масштаб"],
	["Alt (удерживать)", "Показать ауры всех башен и рецептов"],
	["Пробел (Space)", "Запустить следующую волну"],
	["F", "Переключить скорость боя (x1 / x2 / x3 / x5)"],
	["Q / Z / X / C", "Молния / Ледяной шквал / Боевой клич / Гром в бутылке"],
	["1 — 9", "Выбрать руну из руки"],
	["R", "Открыть / закрыть книгу рун и рецептов"],
	["V", "Собрать орду для соперника (режим Versus)"],
	["Tab", "Посмотреть поле соперника во время волны (Versus)"],
	["Esc", "Пауза / закрыть открытое окно"],
]

var battle: Control
var viewport_box: Control
var world_node: Node2D
var zoom: float = 1.0
var _panning: bool = false

func _init(battle_node: Control, box: Control, world: Node2D) -> void:
	battle = battle_node
	viewport_box = box
	world_node = world
	if is_instance_valid(viewport_box) and not viewport_box.resized.is_connected(clamp_view):
		viewport_box.resized.connect(clamp_view)

func process_frame(delta: float) -> void:
	if battle._is_game_over or _has_blocking_modal():
		return
	var pan := Vector2(
		float(int(Input.is_key_pressed(KEY_A) or Input.is_key_pressed(KEY_LEFT)) - int(Input.is_key_pressed(KEY_D) or Input.is_key_pressed(KEY_RIGHT))),
		float(int(Input.is_key_pressed(KEY_W) or Input.is_key_pressed(KEY_UP)) - int(Input.is_key_pressed(KEY_S) or Input.is_key_pressed(KEY_DOWN)))
	)
	if pan != Vector2.ZERO:
		world_node.position += pan.normalized() * KEY_PAN_SPEED * delta
		clamp_view()

func handle_input(event: InputEvent) -> void:
	if battle._is_game_over:
		return

	if event is InputEventKey and event.pressed and not event.echo:
		var key: int = event.keycode
		if key == KEY_TAB and battle._mp.is_versus():
			battle._toggle_opponent_view()
			return
		if is_instance_valid(battle._opponent_view) or battle.get_node_or_null("GodCardsOverlay") != null:
			if key == KEY_ESCAPE:
				_handle_escape()
			return
		if _has_modal_panel():
			if key == KEY_ESCAPE:
				_handle_escape()
			elif key == KEY_R and is_instance_valid(battle._recipe_book_panel):
				battle._toggle_recipe_book()
			elif key == KEY_V and is_instance_valid(battle._versus_panel):
				battle._toggle_versus_builder()
			return
		_handle_hotkey(key)
		return

	if is_instance_valid(battle._opponent_view) or battle.get_node_or_null("GodCardsOverlay") != null or _has_modal_panel():
		return

	if event is InputEventMouseButton:
		_handle_mouse_button(event as InputEventMouseButton)
	elif event is InputEventMouseMotion and _panning:
		world_node.position += (event as InputEventMouseMotion).relative
		clamp_view()

func _handle_hotkey(key: int) -> void:
	match key:
		KEY_ESCAPE:
			_handle_escape()
		KEY_R:
			battle._toggle_recipe_book()
		KEY_F1:
			if not battle._mp.is_active():
				battle._toggle_debug_towers()
		KEY_C:
			if not battle._mp.is_active():
				battle._toggle_debug_cards()
		KEY_E:
			if not battle._mp.is_active():
				battle._toggle_debug_events()
		KEY_V:
			battle._toggle_versus_builder()
		KEY_HOME:
			reset_view()
		KEY_SPACE:
			battle._on_start_wave_pressed()
		KEY_F:
			battle._on_speed_pressed()
		KEY_Q:
			battle._on_spell_pressed()
		KEY_Z:
			battle._on_frost_pressed()
		KEY_X:
			battle._on_rage_pressed()
		KEY_W:
			battle._on_bet_pressed()
		KEY_E, KEY_C:
			battle._on_bottle_pressed()
		_:
			if key >= KEY_1 and key <= KEY_9:
				var idx: int = key - KEY_1
				if idx < MatchState.hand_runes.size():
					MatchState.selected_rune_index = -1 if MatchState.selected_rune_index == idx else idx
					battle._refresh_ui()

func _handle_escape() -> void:
	if battle.get_node_or_null("PauseOverlay") != null:
		return
	if battle._debug_menu_box.visible:
		battle._debug_menu_box.visible = false
		return
	if is_instance_valid(battle._debug_tower_panel):
		battle._toggle_debug_towers()
		return
	if is_instance_valid(battle._debug_event_panel):
		battle._toggle_debug_events()
		return
	if is_instance_valid(battle._recipe_book_panel):
		battle._toggle_recipe_book()
		return
	if is_instance_valid(battle._wave_builder_panel):
		battle._wave_builder_panel.queue_free()
		return
	if is_instance_valid(battle._versus_panel):
		battle._versus_panel.queue_free()
		battle._versus_panel = null
		return
	var cards_ov := battle.get_node_or_null("GodCardsOverlay")
	if cards_ov != null:
		cards_ov.queue_free()
		return
	battle._open_pause_menu()

func _handle_mouse_button(mb: InputEventMouseButton) -> void:
	var inside_field: bool = viewport_box.get_global_rect().has_point(mb.position)
	if mb.button_index == MOUSE_BUTTON_MIDDLE:
		_panning = mb.pressed and inside_field
		return
	if mb.pressed and inside_field and (mb.button_index == MOUSE_BUTTON_WHEEL_UP or mb.button_index == MOUSE_BUTTON_WHEEL_DOWN):
		zoom_at(zoom * (1.1 if mb.button_index == MOUSE_BUTTON_WHEEL_UP else 0.9), mb.position)
		return
	if mb.pressed and inside_field:
		var field_pos: Vector2 = world_node.to_local(mb.position)
		var cell: Vector2i = battle._world_to_cell(field_pos)
		if mb.button_index == MOUSE_BUTTON_LEFT:
			# Радиус выбора крупного врага может перекрывать соседнюю стену.
			if (MatchState.selected_rune_index >= 0 or not battle._debug_picked_tower.is_empty()) and battle._wall_nodes.has(cell):
				battle._on_field_left_click(cell)
				return
			var clicked_enemy: Enemy = _pick_enemy_at(field_pos)
			if clicked_enemy != null:
				battle._select_enemy(clicked_enemy)
				return
		var min_c: Vector2i = GameData.GRID_ORIGIN
		var max_c: Vector2i = GameData.GRID_ORIGIN + Vector2i(GameData.GRID_COLS, GameData.GRID_ROWS)
		if cell.x < min_c.x or cell.x >= max_c.x or cell.y < min_c.y or cell.y >= max_c.y:
			return
		if mb.button_index == MOUSE_BUTTON_RIGHT:
			battle._try_place_wall(cell)
		elif mb.button_index == MOUSE_BUTTON_LEFT:
			battle._on_field_left_click(cell)

func _pick_enemy_at(field_pos: Vector2) -> Enemy:
	if not is_instance_valid(battle.enemies_layer):
		return null
	var best: Enemy = null
	var best_d := INF
	for node in battle.enemies_layer.get_children():
		var e := node as Enemy
		if e == null or not e.alive:
			continue
		var pick_r: float = maxf(e.hit_radius * 1.35, float(GameData.CELL_SIZE) * 0.42)
		var d: float = e.position.distance_to(field_pos)
		if d <= pick_r and d < best_d:
			best_d = d
			best = e
	return best

func _get_viewport_size() -> Vector2:
	if is_instance_valid(viewport_box) and viewport_box.size.x > 0.0 and viewport_box.size.y > 0.0:
		return viewport_box.size
	return Vector2(1480.0, 1009.0)

func _get_raw_map_size() -> Vector2:
	if battle._map_template != null:
		return battle._map_template.get_field_size()
	return Vector2(1463.0, 1001.0)

func _get_min_zoom() -> float:
	var view_sz: Vector2 = _get_viewport_size()
	var raw_map: Vector2 = _get_raw_map_size()
	# Позволяем отдалить карту так, чтобы она целиком помещалась в окно просмотра
	var fit_zoom: float = minf(view_sz.x / maxf(1.0, raw_map.x), view_sz.y / maxf(1.0, raw_map.y))
	return minf(1.0, fit_zoom)

func reset_view() -> void:
	zoom = clampf(1.0, _get_min_zoom(), MAX_ZOOM)
	world_node.scale = Vector2(zoom, zoom)
	clamp_view()

func zoom_at(target_zoom: float, anchor_global: Vector2) -> void:
	var new_zoom: float = clampf(target_zoom, _get_min_zoom(), MAX_ZOOM)
	if is_equal_approx(new_zoom, zoom):
		return
	var local_before: Vector2 = world_node.to_local(anchor_global)
	zoom = new_zoom
	world_node.scale = Vector2(zoom, zoom)
	world_node.position += anchor_global - world_node.to_global(local_before)
	clamp_view()

func clamp_view() -> void:
	if not is_instance_valid(world_node) or not is_instance_valid(viewport_box):
		return
	var min_z: float = _get_min_zoom()
	if zoom < min_z:
		zoom = min_z
		world_node.scale = Vector2(zoom, zoom)
	var view_sz: Vector2 = _get_viewport_size()
	var map_sz: Vector2 = _get_raw_map_size() * zoom
	world_node.position.x = (view_sz.x - map_sz.x) * 0.5 if map_sz.x <= view_sz.x else clampf(world_node.position.x, view_sz.x - map_sz.x, 0.0)
	world_node.position.y = (view_sz.y - map_sz.y) * 0.5 if map_sz.y <= view_sz.y else clampf(world_node.position.y, view_sz.y - map_sz.y, 0.0)

func _has_modal_panel() -> bool:
	return is_instance_valid(battle._recipe_book_panel) or is_instance_valid(battle._debug_tower_panel) or is_instance_valid(battle._debug_event_panel) or is_instance_valid(battle._wave_builder_panel) or is_instance_valid(battle._versus_panel)

func _has_blocking_modal() -> bool:
	return _has_modal_panel() or is_instance_valid(battle._opponent_view) or battle.get_node_or_null("GodCardsOverlay") != null or battle.get_node_or_null("PauseOverlay") != null
