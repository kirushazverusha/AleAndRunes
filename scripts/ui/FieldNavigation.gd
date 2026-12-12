extends Node2D

const CELL := GameData.CELL_SIZE
const SIZE := Vector2(GameData.GRID_COLS, GameData.GRID_ROWS) * CELL
const GOLD := Color("#ffd978")
var route := Curve2D.new()
var clock := 0.0
var illustrated := ResourceLoader.exists("res://assets/images/map-background.png")
var portal := SIZE * Vector2(0.156, 0.15)
var porch := SIZE * Vector2(0.92, 0.84)
var marks := Node2D.new()
var merging := {}
var recipes := {}
var preview: Array[Vector2i] = []
var selected := Vector2i(-1, -1)
var glow := GradientTexture2D.new()
var clearing: Sprite2D
var tavern: Sprite2D
var hovered: Tower
var stage := 0

func setup_tavern() -> void:
	if not illustrated:
		return
	clearing = Sprite2D.new()
	tavern = Sprite2D.new()
	clearing.texture = preload("res://assets/images/tavern-clearing.png")
	clearing.centered = false
	clearing.scale = SIZE / clearing.texture.get_size()
	clearing.region_enabled = true
	clearing.position = Vector2(1090, 575)
	clearing.region_rect = Rect2(clearing.position / clearing.scale, Vector2(370, 340) / clearing.scale)
	clearing.z_index = -2
	clearing.hide()
	add_child(clearing)
	tavern.texture = preload("res://assets/images/tavern-damage.png")
	tavern.hframes = 2
	tavern.vframes = 2
	tavern.centered = false
	tavern.position = Vector2(1138, 591)
	tavern.scale = Vector2(300, 294) * 2 / tavern.texture.get_size()
	tavern.texture_filter = TEXTURE_FILTER_LINEAR
	tavern.z_index = -2
	tavern.hide()
	add_child(tavern)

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
	return (Vector2(cell) + Vector2(0.5, 0.5)) * CELL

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
	var pulse := sin(clock * 2.4)
	light(portal, Vector2(145, 190), Color("#41ccc2", 0.34 + pulse * 0.04))
	var warmth: float = [0.29, 0.23, 0.12, 0.34, 0.04][stage]
	light(porch, Vector2(224, 204), Color("#ff9d39", warmth + 0.03 * pulse))
	var length := route.get_baked_length()
	if length <= 0:
		return
	if illustrated:
		var spark := portal.lerp(center(GameData.SPAWN_CELL), fmod(clock * 0.65, 1.0))
		light(spark, Vector2(28, 28), Color("#88f6ee", 0.65))
		_draw_steps(portal + Vector2(0, 38), center(GameData.CHECKPOINTS[0]))
		_draw_steps(center(GameData.TAVERN_CELL), porch)
	if is_instance_valid(hovered):
		var stats := hovered.get_stats()
		var radius := float(stats.get("range", 0)) * CELL
		var tint: Color = stats.get("color", GOLD)
		if radius > 0:
			draw_circle(hovered.position, radius, Color(tint, 0.06))
			draw_arc(hovered.position, radius, 0, TAU, 96, Color(tint, 0.78), 2, true)
	var spacing := length / maxi(1, roundi(length / (4 * CELL)))
	var distance := fmod(clock * CELL / 1.1, spacing)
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
		if placed.has(Vector2i(p / CELL)):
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
