extends RefCounted

# Only the measured starting boards qualify; this is not a difficulty estimator.
const STARTS := [
	[Vector2i(8, 4), Vector2i(8, 5), Vector2i(8, 3), Vector2i(8, 9)],
	[Vector2i(15, 3), Vector2i(15, 5), Vector2i(13, 5), Vector2i(13, 3)],
]

static func adjust(queue: Array[String], wave: int, board: Dictionary) -> Array[String]:
	var result: Array[String] = queue.duplicate()
	if wave != 1 or result.size() <= 1 or board.size() != 4:
		return result
	for cells: Array in STARTS:
		var matches := true
		for i in range(cells.size()):
			var entry: Dictionary = board.get(cells[i], {})
			if i == 0:
				matches = matches and entry.get("type") == "tower" and entry.get("rune") == "Уруз" and entry.get("level") == 1
			else:
				matches = matches and entry.get("type") == "wall"
		if matches:
			result.pop_back()
			return result
	return result
