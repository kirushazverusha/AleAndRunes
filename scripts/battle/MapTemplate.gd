class_name MapTemplate
extends Node2D

@export var illustrated_effects: bool = true
@export var map_cols: int = 0
@export var map_rows: int = 0

@onready var background: TextureRect = get_node_or_null("Background") as TextureRect
@onready var grid_layer: TileMapLayer = get_node_or_null("GridLayer") as TileMapLayer
@onready var route_path: Path2D = get_node_or_null("RoutePath") as Path2D

func _ready() -> void:
	if grid_layer != null:
		grid_layer.visible = false
	fit_background()
	var parent_ctrl := get_parent().get_parent() as Control if get_parent() != null else null
	if parent_ctrl != null and not parent_ctrl.resized.is_connected(fit_background):
		parent_ctrl.resized.connect(fit_background)

func _get_base_pixel_size() -> Vector2:
	if background != null and background.size.x > 0.0 and background.size.y > 0.0:
		return background.size
	return Vector2(1480.0, 1009.0)

func fit_background() -> void:
	if background == null:
		return
	background.stretch_mode = TextureRect.STRETCH_SCALE
	background.position = Vector2.ZERO
	if map_cols > 0 and map_rows > 0:
		background.size = Vector2(map_cols, map_rows) * float(get_cell_size())

func get_cell_size() -> int:
	if grid_layer != null and grid_layer.tile_set != null:
		return maxi(8, grid_layer.tile_set.tile_size.x)
	return GameData.CELL_SIZE

func get_grid_rect() -> Rect2i:
	if map_cols > 0 and map_rows > 0:
		return Rect2i(0, 0, map_cols, map_rows)
	var cs := float(get_cell_size())
	var base_sz := _get_base_pixel_size()
	var cols := maxi(2, int(floorf(base_sz.x / cs)))
	var rows := maxi(2, int(floorf(base_sz.y / cs)))
	return Rect2i(0, 0, cols, rows)

func get_field_size() -> Vector2:
	if map_cols > 0 and map_rows > 0:
		return Vector2(map_cols, map_rows) * float(get_cell_size())
	return _get_base_pixel_size()

func get_spawn_cell() -> Vector2i:
	var route := get_route_cells()
	return route[0] if not route.is_empty() else GameData.SPAWN_CELL

func get_tavern_cell() -> Vector2i:
	var route := get_route_cells()
	return route[-1] if route.size() >= 2 else GameData.TAVERN_CELL


func world_to_cell(local_pos: Vector2) -> Vector2i:
	var cs := float(get_cell_size())
	return Vector2i(int(floorf(local_pos.x / cs)), int(floorf(local_pos.y / cs)))

func cell_center(cell: Vector2i) -> Vector2:
	var cs := float(get_cell_size())
	return (Vector2(cell) + Vector2(0.5, 0.5)) * cs


func get_route_cells() -> Array[Vector2i]:
	var cells: Array[Vector2i] = []
	var rect := get_grid_rect()
	if route_path != null and route_path.curve != null:
		for i in range(route_path.curve.point_count):
			var pt_local := to_local(route_path.to_global(route_path.curve.get_point_position(i)))
			var raw_c := world_to_cell(pt_local)
			var c := Vector2i(
				clampi(raw_c.x, rect.position.x, rect.position.x + rect.size.x - 1),
				clampi(raw_c.y, rect.position.y, rect.position.y + rect.size.y - 1)
			)
			if cells.is_empty() or cells[-1] != c:
				cells.append(c)
	return cells


func get_blocked_cells() -> Array[Vector2i]:
	var blocked: Array[Vector2i] = []
	if grid_layer == null:
		return blocked
	for cell: Vector2i in grid_layer.get_used_cells():
		var data := grid_layer.get_cell_tile_data(cell)
		if data != null and data.get_custom_data("blocked") == true:
			blocked.append(cell)
	return blocked
