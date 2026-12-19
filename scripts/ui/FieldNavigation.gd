extends Node2D

const GOLD := Color("#ffd978")
const TAVERN_FRAME_OFFSETS := [
	Vector2.ZERO,
	Vector2.ZERO,
	Vector2.ZERO,
	Vector2(0.0, -240.0),
]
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
var selected_enemy: Enemy
var show_all_auras := false
var stage := 0


func apply_map(map: MapTemplate) -> void:
	if map == null:
		return
	illustrated = map.illustrated_effects
	var spawn_px := map.cell_center(map.get_spawn_cell())
	var tavern_px := map.cell_center(map.get_tavern_cell())
	portal = map.get("portal_glow_pos") if map.get("portal_glow_pos") != null else spawn_px
	porch = map.get("tavern_porch_pos") if map.get("tavern_porch_pos") != null else tavern_px
	damage_pos = map.get("tavern_damage_pos") if map.get("tavern_damage_pos") != null else (tavern_px - Vector2(286.0, 371.0))
	clearing_pos = map.get("tavern_clearing_pos") if map.get("tavern_clearing_pos") != null else (tavern_px - Vector2(334.0, 387.0))


func _bg_scale() -> Vector2:
	if clearing == null or clearing.texture == null:
		return Vector2.ONE
	var tex_sz: Vector2 = clearing.texture.get_size()
	return _field_size() / Vector2(maxf(1.0, tex_sz.x), maxf(1.0, tex_sz.y))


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
	var field_sz := _field_size()
	var tex_sz := clearing.texture.get_size()
	var k := field_sz / Vector2(maxf(1.0, tex_sz.x), maxf(1.0, tex_sz.y))
	clearing.scale = k
	clearing.position = clearing_pos * k
	clearing.region_rect = Rect2(clearing_pos, Vector2(370, 340))
	tavern.scale = (Vector2(300, 294) * 2.0 * k) / tavern.texture.get_size()
	_position_tavern_frame(k)

func _position_tavern_frame(field_scale: Vector2 = Vector2.ZERO) -> void:
	if tavern == null:
		return
	if field_scale == Vector2.ZERO:
		var field_sz := _field_size()
		var tex_sz := clearing.texture.get_size()
		field_scale = field_sz / Vector2(maxf(1.0, tex_sz.x), maxf(1.0, tex_sz.y))
	var frame := clampi(tavern.frame, 0, TAVERN_FRAME_OFFSETS.size() - 1)
	tavern.position = damage_pos * field_scale + TAVERN_FRAME_OFFSETS[frame] * tavern.scale

func update_tavern() -> void:
	var ratio := float(MatchState.tavern_hp) / maxi(1, MatchState.max_tavern_hp)
	var next := clampi(4 - ceili(ratio * 4), 0, 4)
	if next == stage:
		return
	stage = next
	clearing.visible = stage > 0
	tavern.visible = stage > 0
	tavern.frame = maxi(0, stage - 1)
	_position_tavern_frame()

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
	for key: String in MatchState.recipe_stats:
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
func _draw_tower_range(t: Tower, fill_alpha: float, line_alpha: float) -> void:
	if not is_instance_valid(t):
		return
	var stats := t.get_stats()
	var radius := float(stats.get("range", 0)) * _cell_px()
	if radius <= 0.0:
		return
	var tint: Color = stats.get("color", GOLD)
	draw_circle(t.position, radius, Color(tint, fill_alpha))
	draw_arc(t.position, radius, 0, TAU, 96, Color(tint, line_alpha), 2.0, true)

func _draw() -> void:
	var cs := _cell_px()
	var cols: int = GameData.GRID_COLS
	var rows: int = GameData.GRID_ROWS
	var grid_col := Color(0.85, 0.92, 1.0, 0.14 if not MatchState.wave_in_progress else 0.05)
	for x in range(cols + 1):
		var px: float = float(x) * cs
		draw_line(Vector2(px, 0.0), Vector2(px, float(rows) * cs), grid_col, 1.0)
	for y in range(rows + 1):
		var py: float = float(y) * cs
		draw_line(Vector2(0.0, py), Vector2(float(cols) * cs, py), grid_col, 1.0)

	var length := route.get_baked_length()
	if length <= 0:
		return

	var towers_layer := get_parent().get_node_or_null("TowersLayer")
	if show_all_auras and towers_layer != null:
		for child in towers_layer.get_children():
			var t := child as Tower
			if is_instance_valid(t) and t.get_stats().get("attack_mode", "projectile") == "aura":
				_draw_tower_range(t, 0.07, 0.65)
	else:
		var focus_tower: Tower = hovered
		if not is_instance_valid(focus_tower) and MatchState.placed_runes.has(selected) and towers_layer != null:
			for child in towers_layer.get_children():
				var t := child as Tower
				if is_instance_valid(t) and t.cell == selected:
					focus_tower = t
					break
		_draw_tower_range(focus_tower, 0.06, 0.78)
	var spacing := length / maxi(1, roundi(length / (4.0 * _cell_px())))
	var distance := fmod(clock * _cell_px() / 1.1, spacing)

	while distance < length:
		var p := route.sample_baked(distance)
		light(p, Vector2(26, 26), Color("#6ae0f0", 0.7))
		draw_circle(p, 2.5, Color("#c0f9f6"))
		distance += spacing

func _draw_marks() -> void:
	var cs := _cell_px()
	for cell: Vector2i in merging:
		marks.draw_arc(center(cell), cs * 0.45, 0, TAU, 64, Color("#6eeb91"), 2, true)
	for cell: Vector2i in recipes:
		var p := center(cell)
		var r_rec := cs * 0.38
		for angle in [0.0, PI]:
			marks.draw_arc(p, r_rec, angle - 0.72, angle + 0.72, 24, GOLD, 2.5, true)
			var q := p + Vector2.from_angle(angle) * r_rec
			marks.draw_colored_polygon(PackedVector2Array([q+Vector2.UP*6, q+Vector2.RIGHT*4, q+Vector2.DOWN*6, q+Vector2.LEFT*4]), GOLD)
	if MatchState.placed_runes.has(selected):
		marks.draw_arc(center(selected), cs * 0.49, 0, TAU, 64, Color.WHITE, 1.5, true)
	if is_instance_valid(selected_enemy) and selected_enemy.alive:
		marks.draw_arc(selected_enemy.position, maxf(selected_enemy.hit_radius * 1.25, cs * 0.36), 0, TAU, 48, Color("#ff8c78"), 2.0, true)
	var half_box := cs * 0.47
	for cell in preview:
		marks.draw_rect(Rect2(center(cell) - Vector2(half_box, half_box), Vector2(half_box * 2.0, half_box * 2.0)), Color(GOLD, 0.72 + sin(clock * 6) * 0.28), false, 3)
