extends Node2D

const GOLD := Color("#ffd978")
var CELL: int:
	get: return GameData.CELL_SIZE
var SIZE: Vector2:
	get: return Vector2(GameData.GRID_COLS, GameData.GRID_ROWS) * float(GameData.CELL_SIZE)

func _cell_px() -> float:
	return float(GameData.CELL_SIZE)

func _field_size() -> Vector2:
	return Vector2(GameData.GRID_COLS, GameData.GRID_ROWS) * _cell_px()

var route := Curve2D.new()
var clock := 0.0
var illustrated := ResourceLoader.exists("res://assets/images/map-background.png")
var portal := Vector2(228.0, 150.0)
var porch := Vector2(1346.0, 840.0)
var damage_pos := Vector2(1138.0, 591.0)
var clearing_pos := Vector2(1090.0, 575.0)
var marks := Node2D.new()
var merging := {}
var recipes := {}
var preview: Array[Vector2i] = []
var selected := Vector2i(-1, -1)
var glow := GradientTexture2D.new()
var clearing: Sprite2D
var tavern: Sprite2D
var hovered: Tower
var show_all_auras := false
var stage := 0


func apply_map(map: MapTemplate) -> void:
	if map == null:
		return
	illustrated = map.illustrated_effects
	portal = map.portal_glow_pos
	porch = map.tavern_porch_pos
	damage_pos = map.tavern_damage_pos
	clearing_pos = map.tavern_clearing_pos

func _bg_scale() -> Vector2:
	var p_ctrl := get_parent() as Control
	var actual := p_ctrl.size if (p_ctrl != null and p_ctrl.size.x > 0.0) else _field_size()
	return actual / Vector2(1463.0, 1001.0)

func setup_tavern() -> void:
	if not illustrated:
		return
	if clearing == null:
		clearing = Sprite2D.new()
		clearing.texture = preload("res://assets/images/tavern-clearing.png")
		clearing.centered = false
		clearing.region_enabled = true
		clearing.z_index = -2
		clearing.hide()
		add_child(clearing)
	if tavern == null:
		tavern = Sprite2D.new()
		tavern.texture = preload("res://assets/images/tavern-damage.png")
		tavern.hframes = 2
		tavern.vframes = 2
		tavern.centered = false
		tavern.texture_filter = TEXTURE_FILTER_LINEAR
		tavern.z_index = -2
		tavern.hide()
		add_child(tavern)
	sync_tavern_layout()

func sync_tavern_layout() -> void:
	if clearing == null or tavern == null:
		return
	var k := _bg_scale()
	var base_scale := Vector2(1463.0, 1001.0) / clearing.texture.get_size()
	clearing.scale = base_scale * k
	clearing.position = clearing_pos * k
	clearing.region_rect = Rect2(clearing_pos / base_scale, Vector2(370, 340) / base_scale)
	tavern.position = damage_pos * k
	tavern.scale = (Vector2(300, 294) * 2.0 * k) / tavern.texture.get_size()

func update_tavern() -> void:
	var ratio := float(MatchState.tavern_hp) / maxi(1, MatchState.max_tavern_hp)
	var next := clampi(4 - ceili(ratio * 4), 0, 4)
	if next == stage:
		return
	stage = next
	clearing.visible = stage > 0
	tavern.visible = stage > 0
	tavern.frame = maxi(0, stage - 1)

func center(cell: Vector2i) -> Vector2:
	return (Vector2(cell) + Vector2(0.5, 0.5)) * _cell_px()


func _ready() -> void:
	z_index = -7
	setup_tavern()
	if not illustrated:
		portal = center(GameData.SPAWN_CELL)
		porch = center(GameData.TAVERN_CELL)
	glow.fill = GradientTexture2D.FILL_RADIAL
	glow.fill_from = Vector2(0.5, 0.5)
	glow.fill_to = Vector2(1, 0.5)
	glow.gradient = Gradient.new()
	glow.gradient.colors = PackedColorArray([Color.WHITE, Color.WHITE, Color.WHITE])
	glow.gradient.offsets = PackedFloat32Array([0, 0.45, 1])
	glow.gradient.set_color(1, Color(Color.WHITE, 0.38))
	glow.gradient.set_color(2, Color(Color.WHITE, 0))
	marks.draw.connect(_draw_marks)
	# Above the towers, below enemies and health bars.
	get_parent().add_child(marks)
	get_parent().move_child(marks, get_parent().get_node("TowersLayer").get_index() + 1)

func set_route(points: PackedVector2Array) -> void:
	route.clear_points()
	for p in points:
		if route.point_count == 0 or p != route.get_point_position(route.point_count - 1):
			route.add_point(p)

func refresh(cell: Vector2i) -> void:
	selected = cell
	preview.clear()
	merging.clear()
	recipes.clear()
	var placed := MatchState.placed_runes
	var ready: Array[String] = []
	for key: String in GameData.RECIPES:
		if SaveManager.is_recipe_unlocked(key) and not RuneManager.get_recipe_cells(key, placed).is_empty():
			ready.append(key)
	for c: Vector2i in placed:
		if placed[c].type == "wall":
			continue
		if not RuneManager.get_merge_cells(placed, c).is_empty():
			merging[c] = true
		for key in ready:
			if not RuneManager.get_recipe_cells(key, placed, c).is_empty():
				recipes[c] = true
				break

func show_recipe(key: String) -> void:
	preview.assign(RuneManager.get_recipe_cells(key, MatchState.placed_runes, selected))

func _process(delta: float) -> void:
	clock += delta
	if illustrated:
		update_tavern()
	queue_redraw()
	marks.queue_redraw()

func light(pos: Vector2, size: Vector2, tint: Color) -> void:
	draw_texture_rect(glow, Rect2(pos - size * 0.5, size), false, tint)

func _draw() -> void:
	var length := route.get_baked_length()
	if length <= 0:
		return
	if show_all_auras:
		var towers_layer := get_parent().get_node_or_null("TowersLayer")
		if towers_layer != null:
			for child in towers_layer.get_children():
				var t := child as Tower
				if not is_instance_valid(t):
					continue
				var stats := t.get_stats()
				if stats.get("attack_mode", "projectile") != "aura":
					continue
				var radius := float(stats.get("range", 0)) * _cell_px()
				var tint: Color = stats.get("color", GOLD)
				if radius > 0.0:
					draw_circle(t.position, radius, Color(tint, 0.07))
					draw_arc(t.position, radius, 0, TAU, 96, Color(tint, 0.65), 2.0, true)
	else:
		var focus_tower: Tower = hovered
		if not is_instance_valid(focus_tower) and MatchState.placed_runes.has(selected):
			var towers_layer := get_parent().get_node_or_null("TowersLayer")
			if towers_layer != null:
				for child in towers_layer.get_children():
					var t := child as Tower
					if is_instance_valid(t) and t.cell == selected:
						focus_tower = t
						break
		if is_instance_valid(focus_tower):
			var stats := focus_tower.get_stats()
			var radius := float(stats.get("range", 0)) * _cell_px()
			var tint: Color = stats.get("color", GOLD)
			if radius > 0:
				draw_circle(focus_tower.position, radius, Color(tint, 0.06))
				draw_arc(focus_tower.position, radius, 0, TAU, 96, Color(tint, 0.78), 2, true)
	var spacing := length / maxi(1, roundi(length / (4.0 * _cell_px())))
	var distance := fmod(clock * _cell_px() / 1.1, spacing)

	while distance < length:
		var p := route.sample_baked(distance)
		light(p, Vector2(26, 26), Color("#6ae0f0", 0.7))
		draw_circle(p, 2.5, Color("#c0f9f6"))
		distance += spacing

func _draw_steps(a: Vector2, b: Vector2) -> void:
	var steps := ceili(a.distance_to(b) / 15)
	var placed := MatchState.placed_runes
	for i in range(1, steps):
		var p := a.lerp(b, float(i) / steps)
		if placed.has(Vector2i(p / _cell_px())):
			continue

		draw_set_transform(p, 0.12 * sin(i * 5.0), Vector2(1.7, 0.8))
		draw_circle(Vector2(0, 2), 5, Color("#10191f", 0.55), true, -1, true)
		draw_circle(Vector2.ZERO, 5, Color("#67717b", 0.43), true, -1, true)
		draw_arc(Vector2.ZERO, 5, PI, TAU, 12, Color("#a5aca9", 0.36), 1.0, true)
		draw_set_transform(Vector2.ZERO)
	light(a.lerp(b, fmod(clock * 0.65, 1.0)), Vector2(26, 26), Color("#88f6ee", 0.72))

func _draw_marks() -> void:
	for cell: Vector2i in merging:
		marks.draw_arc(center(cell), 35, 0, TAU, 64, Color("#6eeb91"), 2, true)
	for cell: Vector2i in recipes:
		var p := center(cell)
		for angle in [0.0, PI]:
			marks.draw_arc(p, 29, angle - 0.72, angle + 0.72, 24, GOLD, 2.5, true)
			var q := p + Vector2.from_angle(angle) * 29
			marks.draw_colored_polygon(PackedVector2Array([q+Vector2.UP*6, q+Vector2.RIGHT*4, q+Vector2.DOWN*6, q+Vector2.LEFT*4]), GOLD)
	if MatchState.placed_runes.has(selected):
		marks.draw_arc(center(selected), 38, 0, TAU, 64, Color.WHITE, 1.5, true)
	for cell in preview:
		marks.draw_rect(Rect2(center(cell) - Vector2(36, 36), Vector2(72, 72)), Color(GOLD, 0.72 + sin(clock * 6) * 0.28), false, 3)
