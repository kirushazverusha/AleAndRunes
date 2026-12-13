class_name MapTemplate
extends Node2D

@export var illustrated_effects: bool = true

@onready var background: TextureRect = get_node_or_null("Background") as TextureRect
@onready var grid_layer: TileMapLayer = get_node_or_null("GridLayer") as TileMapLayer
@onready var route_path: Path2D = get_node_or_null("RoutePath") as Path2D

func _ready() -> void:
	fit_background()
	var parent_ctrl := get_parent() as Control
	if parent_ctrl != null and not parent_ctrl.resized.is_connected(fit_background):
		parent_ctrl.resized.connect(fit_background)

func fit_background() -> void:
	if background == null:
		return
	var parent_ctrl := get_parent() as Control
	var target_size := parent_ctrl.size if (parent_ctrl != null and parent_ctrl.size.x > 0.0) else get_field_size()
	background.stretch_mode = TextureRect.STRETCH_SCALE
	background.position = Vector2.ZERO
	background.size = target_size


func get_cell_size() -> int:
	if grid_layer != null and grid_layer.tile_set != null:
		return maxi(16, grid_layer.tile_set.tile_size.x)
	return GameData.CELL_SIZE

func get_grid_rect() -> Rect2i:
	if grid_layer != null:
		var used := grid_layer.get_used_rect()
		if used.size.x > 0 and used.size.y > 0:
			return used
	return Rect2i(0, 0, GameData.GRID_COLS, GameData.GRID_ROWS)

func get_field_size() -> Vector2:
	var rect := get_grid_rect()
	return Vector2(rect.size.x, rect.size.y) * float(get_cell_size())

func get_spawn_cell() -> Vector2i:
	var route := get_route_cells()
	return route[0] if not route.is_empty() else GameData.SPAWN_CELL

func get_tavern_cell() -> Vector2i:
	var route := get_route_cells()
	return route[-1] if route.size() >= 2 else GameData.TAVERN_CELL


func world_to_cell(local_pos: Vector2) -> Vector2i:
	if grid_layer != null:
		return grid_layer.local_to_map(grid_layer.to_local(to_global(local_pos)))
	var cs := float(get_cell_size())
	return Vector2i(int(floorf(local_pos.x / cs)), int(floorf(local_pos.y / cs)))

func cell_center(cell: Vector2i) -> Vector2:
	if grid_layer != null:
		return to_local(grid_layer.to_global(grid_layer.map_to_local(cell)))
	var cs := float(get_cell_size())
	return (Vector2(cell) + Vector2(0.5, 0.5)) * cs

func get_route_cells() -> Array[Vector2i]:
	var cells: Array[Vector2i] = []
	if route_path != null and route_path.curve != null:
		for i in range(route_path.curve.point_count):
			var pt_local := to_local(route_path.to_global(route_path.curve.get_point_position(i)))
			var c := world_to_cell(pt_local)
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
