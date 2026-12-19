class_name RuneManager
extends RefCounted

const BASE_HAND_SIZE: int = 5

static func get_level_chances(wave_num: int) -> Array:
	if wave_num <= 1:
		return [[1, 100]]
	for entry in GameData.WAVE_LEVEL_CHANCES:
		if wave_num >= entry["min"] and wave_num <= entry["max"]:
			return entry["chances"]
	return [[1, 100]]

static func random_level(wave_num: int, luck_bonus: int = 0) -> int:
	var chances := get_level_chances(wave_num).duplicate(true)
	if luck_bonus > 0 and chances.size() > 1:
		var high_total: int = 0
		for pair in chances:
			if pair[0] > 1:
				high_total += int(pair[1])
		if high_total > 0:
			var first_w: int = int(chances[0][1])
			var take: int = int(first_w * luck_bonus / 100.0)
			for pair in chances:
				if pair[0] == 1:
					pair[1] = max(1, int(pair[1]) - take)
				else:
					pair[1] = int(pair[1]) + int(take * (float(pair[1]) / float(high_total)))

	var total_weight: int = 0
	for pair in chances:
		total_weight += int(pair[1])

	var roll: int = randi_range(1, maxi(1, total_weight))
	var acc: int = 0
	for pair in chances:
		acc += int(pair[1])
		if roll <= acc:
			return int(pair[0])
	return 1

static func generate_hand(wave_num: int, extra_runes: int = 0, luck_bonus: int = 0, allowed_runes: Array = []) -> Array[Dictionary]:
	var rune_names: Array[String] = []
	for k: String in GameData.RUNES_CONFIG.keys():
		if allowed_runes.is_empty() or k in allowed_runes:
			rune_names.append(k)
	if rune_names.is_empty():
		for k: String in GameData.RUNES_CONFIG.keys():
			rune_names.append(k)

	var hand_size: int = maxi(1, BASE_HAND_SIZE + extra_runes)
	var hand: Array[Dictionary] = []

	if rune_names.size() <= hand_size:
		for rtype in rune_names:
			hand.append({"type": rtype, "level": random_level(maxi(1, wave_num), luck_bonus)})
		while hand.size() < hand_size:
			var rtype: String = rune_names.pick_random()
			hand.append({"type": rtype, "level": random_level(maxi(1, wave_num), luck_bonus)})
	else:
		var pool := rune_names.duplicate()
		pool.shuffle()
		for i in range(mini(hand_size, pool.size())):
			hand.append({"type": pool[i], "level": random_level(maxi(1, wave_num), luck_bonus)})

	hand.shuffle()
	return hand

static func reroll_hand_rune(hand: Array[Dictionary], index: int, allowed_runes: Array = []) -> bool:
	if index < 0 or index >= hand.size():
		return false
	var old_type: String = hand[index]["type"]
	var old_lvl: int = hand[index]["level"]
	var candidates: Array[String] = []
	for k: String in GameData.RUNES_CONFIG.keys():
		if k != old_type and (allowed_runes.is_empty() or k in allowed_runes):
			candidates.append(k)
	if candidates.is_empty():
		return false
	hand[index] = {"type": candidates.pick_random(), "level": old_lvl}
	return true

static func get_recipe_requirements(recipe: Dictionary) -> Array:
	var reqs := []
	if recipe.has("ingredients"):
		for item in recipe["ingredients"]:
			if item[0] == "rune":
				reqs.append(["rune", item[1], int(item[2])])
			elif item[0] == "recipe":
				reqs.append(["recipe", item[1], 0])
		return reqs
	var lvl: int = int(recipe.get("rune_level", 1))
	for rtype in recipe["rune_types"]:
		reqs.append(["rune", rtype, lvl])
	return reqs

static func cell_token(data: Dictionary) -> Array:
	if data.get("type") == "tower":
		return ["rune", data["rune"], int(data.get("level", 1))]
	if data.get("type") == "recipe_tower":
		return ["recipe", data["recipe"], 0]
	return []

static func get_recipe_cells(recipe_key: String, placed_runes: Dictionary, selected_cell := Vector2i(-1, -1)) -> Array[Vector2i]:
	if not MatchState.recipe_stats.has(recipe_key):
		return []
	var recipe: Dictionary = MatchState.recipe_stats[recipe_key]
	var needed := get_recipe_requirements(recipe)

	var field_items := []
	for cell: Vector2i in placed_runes.keys():
		var tok := cell_token(placed_runes[cell])
		if not tok.is_empty():
			field_items.append([cell, tok])

	var used_cells: Array[Vector2i] = []
	var available := field_items.duplicate()
	var needed_copy := needed.duplicate()

	if selected_cell.x >= 0:
		var sel_tok := []
		for i in range(available.size()):
			if available[i][0] == selected_cell:
				sel_tok = available[i][1]
				available.remove_at(i)
				break
		if sel_tok.is_empty():
			return []
		var found_idx := needed_copy.find(sel_tok)
		if found_idx < 0:
			return []
		used_cells.append(selected_cell)
		needed_copy.remove_at(found_idx)

	for req in needed_copy:
		for i in range(available.size()):
			if available[i][1] == req:
				used_cells.append(available[i][0])
				available.remove_at(i)
				break

	if used_cells.size() != needed.size():
		used_cells.clear()
	return used_cells

static func get_merge_cells(placed_runes: Dictionary, selected_cell: Vector2i) -> Array[Vector2i]:
	if not placed_runes.has(selected_cell):
		return []
	var data: Dictionary = placed_runes[selected_cell]
	if data.get("type") != "tower":
		return []
	var rtype: String = data["rune"]
	var lvl: int = int(data.get("level", 1))
	if lvl >= 5:
		return []

	var candidates: Array[Vector2i] = []
	for cell: Vector2i in placed_runes.keys():
		if cell == selected_cell:
			continue
		var d: Dictionary = placed_runes[cell]
		if d.get("type") == "tower" and d["rune"] == rtype and int(d.get("level", 1)) == lvl:
			candidates.append(cell)
	if candidates.is_empty():
		return []
	candidates.sort_custom(func(a: Vector2i, b: Vector2i): return a.x < b.x if a.x != b.x else a.y < b.y)
	return [selected_cell, candidates[0]]

static func can_craft_cells(recipe_key: String, cells: Array[Vector2i], placed: Dictionary, target: Vector2i) -> bool:
	if not MatchState.recipe_stats.has(recipe_key) or target not in cells:
		return false
	var requirements := get_recipe_requirements(MatchState.recipe_stats[recipe_key])
	if cells.size() != requirements.size():
		return false
	var seen: Array[Vector2i] = []
	for cell in cells:
		if cell in seen or not placed.has(cell):
			return false
		seen.append(cell)
		var index := requirements.find(cell_token(placed[cell]))
		if index < 0:
			return false
		requirements.remove_at(index)
	return requirements.is_empty()
