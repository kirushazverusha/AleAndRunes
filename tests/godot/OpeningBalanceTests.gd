extends RefCounted

static func run(suite: Node) -> void:
	var policy = preload("res://scripts/battle/OpeningBalance.gd")
	var queue: Array[String] = ["small_rat", "big_rat", "small_rat", "small_rat"]
	for cells: Array in policy.STARTS:
		var board: Dictionary = {}
		for cell: Vector2i in cells:
			board[cell] = {"type": "wall"}
		board[cells[0]] = {"type": "tower", "rune": "Уруз", "level": 1}
		suite.check(policy.adjust(queue, 1, board) == queue.slice(0, 3), "Measured opening removes only the last enemy")
		suite.check(queue.size() == 4, "Opening balance preserves source queue")
		suite.check(policy.adjust(queue, 2, board) == queue, "Opening balance cannot affect later waves")
		board[cells[0]]["rune"] = "Совело"
		suite.check(policy.adjust(queue, 1, board) == queue, "Other rune starts receive no unmeasured assistance")
		board[cells[0]]["rune"] = "Уруз"
		board[Vector2i(1, 1)] = {"type": "wall"}
		suite.check(policy.adjust(queue, 1, board) == queue, "Modified geometry does not qualify")
	suite.check(policy.adjust(queue, 1, {}) == queue, "Unknown opening remains unchanged")
	suite.check(GameData.get_recipes_for_mode("light")["gridrvel"]["rune_types"] == ["Уруз", "Альгиз", "Альгиз"], "Gridrvel uses approved ingredients")
