class_name WaveBuilder
extends RefCounted

static func build_wave_queue(wave_num: int, override_wave: Array = [], allowed_monsters: Array = []) -> Array[String]:
	var queue: Array[String] = []
	if not override_wave.is_empty():
		for k in override_wave:
			queue.append(str(k))
		return queue

	if GameData.WAVE_CONFIG.has(wave_num):
		var wave_data = GameData.WAVE_CONFIG[wave_num]
		if typeof(wave_data) == TYPE_ARRAY:
			for pair in wave_data:
				for i in range(int(pair[1])):
					queue.append(str(pair[0]))
			return queue

		if typeof(wave_data) == TYPE_DICTIONARY:
			var regular: Array[String] = []
			var bosses: Array[String] = []
			for etype: String in wave_data.keys():
				var cnt: int = int(wave_data[etype])
				for i in range(cnt):
					if etype in GameData.boss_types:
						bosses.append(etype)
					else:
						regular.append(etype)
			regular.shuffle()
			queue.append_array(regular)
			queue.append_array(bosses)
			return queue

	for stage in GameData.WAVE_STAGE_TEMPLATES:
		if wave_num >= stage["min"] and wave_num <= stage["max"]:
			var themes: Array = stage["themes"]
			var theme: Dictionary = themes.pick_random()
			var valid_keys: Array[String] = []
			var weights: Array[float] = []
			for k: String in theme.keys():
				if GameData.enemy_types.has(k) and int(theme[k]) > 0:
					if allowed_monsters.is_empty() or k in allowed_monsters:
						valid_keys.append(k)
						weights.append(float(theme[k]))

			if not valid_keys.is_empty():
				var count: int = int(stage["base_count"]) + (wave_num - int(stage["min"])) * int(stage["count_per_wave"])
				for i in range(count):
					queue.append(_weighted_pick(valid_keys, weights))

				var mbosses: Dictionary = stage.get("milestone_bosses", {}).get(wave_num, {})
				for btype: String in mbosses.keys():
					for j in range(int(mbosses[btype])):
						queue.append(btype)
				return queue

	# Бесконечный режим (волны 41+)
	var endless_keys: Array[String] = []
	var endless_weights: Array[float] = []
	for etype: String in GameData.enemy_types.keys():
		var data: Dictionary = GameData.enemy_types[etype]
		if etype in GameData.boss_types or data.get("summon_only", false):
			continue
		if not allowed_monsters.is_empty() and etype not in allowed_monsters:
			continue
		endless_keys.append(etype)
		var weight := float(data.get("spawn_weight", GameData.ENDLESS_WAVE_SETTINGS["weights"].get(etype, GameData.ENDLESS_WAVE_SETTINGS["default_weight"])))
		if weight <= 0.0:
			endless_keys.pop_back()
			continue
		endless_weights.append(weight)

	if endless_keys.is_empty():
		for etype: String in GameData.enemy_types:
			if etype not in GameData.boss_types:
				endless_keys.append(etype)
				endless_weights.append(1.0)
	var total_count := int(GameData.ENDLESS_WAVE_SETTINGS["base_count"]) + wave_num
	for i in range(total_count):
		queue.append(_weighted_pick(endless_keys, endless_weights))

	if wave_num % 10 == 0 and not GameData.boss_types.is_empty():
		var boss_pool: Array[String] = []
		for b in GameData.boss_types:
			if b != "aegir":
				boss_pool.append(b)
		if boss_pool.is_empty():
			boss_pool = GameData.boss_types.duplicate()
		var boss_count: int = max(1, wave_num / 20)
		for j in range(boss_count):
			queue.append(boss_pool.pick_random())

	return queue

static func _weighted_pick(keys: Array[String], weights: Array[float]) -> String:
	if keys.is_empty():
		return "small_rat"
	var total := 0.0
	for w in weights:
		total += w
	var r := randf() * total
	var acc := 0.0
	for i in range(keys.size()):
		acc += weights[i]
		if r <= acc:
			return keys[i]
	return keys[-1]
