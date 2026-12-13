class_name Pathfinder
extends RefCounted

static func _create_grid(placed_runes: Dictionary, extra_block := Vector2i(-1, -1), is_flying: bool = false) -> AStarGrid2D:
	var astar := AStarGrid2D.new()
	astar.region = Rect2i(GameData.GRID_ORIGIN, Vector2i(GameData.GRID_COLS, GameData.GRID_ROWS))
	astar.cell_size = Vector2(GameData.CELL_SIZE, GameData.CELL_SIZE)
	astar.offset = Vector2(GameData.CELL_SIZE * 0.5, GameData.CELL_SIZE * 0.5)
	astar.diagonal_mode = AStarGrid2D.DIAGONAL_MODE_AT_LEAST_ONE_WALKABLE
	astar.update()

	if is_flying:
		return astar

	for bcell: Vector2i in GameData.BLOCKED_CELLS:
		if astar.is_in_boundsv(bcell) and bcell != GameData.SPAWN_CELL and bcell not in GameData.CHECKPOINTS:
			astar.set_point_solid(bcell, true)

	for cell: Vector2i in placed_runes.keys():
		if cell == GameData.SPAWN_CELL or cell in GameData.CHECKPOINTS or not astar.is_in_boundsv(cell):
			continue
		astar.set_point_solid(cell, true)

	if astar.is_in_boundsv(extra_block) and extra_block != GameData.SPAWN_CELL and extra_block not in GameData.CHECKPOINTS:
		astar.set_point_solid(extra_block, true)

	return astar


static func is_path_valid(placed_runes: Dictionary, extra_block := Vector2i(-1, -1)) -> bool:
	var astar := _create_grid(placed_runes, extra_block, false)
	var waypoints: Array[Vector2i] = [GameData.SPAWN_CELL]
	waypoints.append_array(GameData.CHECKPOINTS)

	for i in range(waypoints.size() - 1):
		var path := astar.get_id_path(waypoints[i], waypoints[i + 1])
		if path.is_empty():
			return false
	return true

static func get_segment_points(from_cell: Vector2i, to_cell: Vector2i, placed_runes: Dictionary, is_flying: bool = false) -> PackedVector2Array:
	var astar := _create_grid(placed_runes, Vector2i(-1, -1), is_flying)
	return astar.get_point_path(from_cell, to_cell)
