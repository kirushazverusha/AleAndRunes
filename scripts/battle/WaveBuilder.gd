class_name WaveBuilder
extends RefCounted

const Power := preload("res://scripts/battle/WavePowerModel.gd")

# Боссы и их обязательная свита оплачиваются первыми. Оставшийся
# бюджет расходуется только на доступные группы вместе со спутниками.
static func campaign_queue(wave: int, allowed: Array, target: int, weather: Dictionary, rng: RandomNumberGenerator) -> Array[String]:
	var fixed: Dictionary = GameData.WAVE_CONFIG.get(wave, {})
	var regular: Array[String] = []
	var bosses: Array[String] = []
	var pool: Array[String] = []
	var costs := {}
	var weights := {}
	for key: String in GameData.enemy_types:
		var data: Dictionary = GameData.enemy_types[key]
		costs[key] = Power.enemy_cost(key, wave, weather)
		if not fixed.is_empty():
			for i in int(fixed.get(key, 0)):
				if key in GameData.boss_types: bosses.append(key)
				else: regular.append(key)
			if not fixed.has(key): continue
		elif not allowed.is_empty() and key not in allowed:
			continue
		if key in GameData.boss_types or data.get("summon_only", false): continue
		if wave <= 3 and float(data.hp) > 50.0: continue
		weights[key] = 1.0 if wave <= 9 else float(data.get("spawn_weight", GameData.ENDLESS_WAVE_SETTINGS.weights.get(key, 10)))
		if weights[key] > 0.0: pool.append(key)
	var remaining := target
	for key in regular + bosses:
		remaining -= int(costs[key])
	while remaining > 0 and not pool.is_empty():
		var choices: Array[String] = []
		var chances := PackedFloat32Array()
		for key in pool:
			var price := int(costs[key])
			for companion: String in GameData.ENEMY_COMPANION_RULES.get(key, []):
				if companion not in regular:
					if companion not in pool:
						price = remaining + 1
						break
					price += int(costs[companion])
			if price <= remaining:
				choices.append(key)
				chances.append(weights[key])
		if choices.is_empty(): break
		var chosen := choices[rng.rand_weighted(chances)]
		regular.append(chosen)
		remaining -= int(costs[chosen])
		for companion: String in GameData.ENEMY_COMPANION_RULES.get(chosen, []):
			if companion not in regular:
				regular.append(companion)
				remaining -= int(costs[companion])
	for i in range(regular.size()-1, 0, -1):
		var j := rng.randi_range(0, i)
		var swap := regular[i]
		regular[i] = regular[j]
		regular[j] = swap
	regular.append_array(bosses)
	return regular

static func build_wave_queue(wave_num: int, override_wave: Array = [], allowed_monsters: Array = [], budget_override: int = -1) -> Array[String]:
	var queue: Array[String] = []
	if not override_wave.is_empty():
		for k in override_wave:
			queue.append(str(k))
		return queue

	if GameData.WAVE_CONFIG.has(wave_num):
		var wave_data: Variant = GameData.WAVE_CONFIG[wave_num]
		var has_boss: bool = false
		if typeof(wave_data) == TYPE_ARRAY:
			for pair in wave_data:
				if str(pair[0]) in GameData.boss_types and int(pair[1]) > 0:
					has_boss = true
					break
		elif typeof(wave_data) == TYPE_DICTIONARY:
			for etype: String in wave_data.keys():
				if etype in GameData.boss_types and int(wave_data[etype]) > 0:
					has_boss = true
					break

		if has_boss:
			if typeof(wave_data) == TYPE_ARRAY:
				for pair in wave_data:
					for i in range(int(pair[1])):
						queue.append(str(pair[0]))
				return _apply_campaign_regular_budget(_enforce_companion_rules(queue), wave_num, budget_override)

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
				return _apply_campaign_regular_budget(_enforce_companion_rules(queue), wave_num, budget_override)

	if GameData.EARLY_WAVE_WEIGHT_BUDGETS.has(wave_num):
		return _enforce_companion_rules(_build_weighted_early_wave(wave_num, allowed_monsters, budget_override))

	var pool_keys: Array[String] = []
	var pool_weights: Array[float] = []
	for etype: String in GameData.enemy_types.keys():
		var data: Dictionary = GameData.enemy_types[etype]
		if etype in GameData.boss_types or data.get("summon_only", false):
			continue
		if not allowed_monsters.is_empty() and not (etype in allowed_monsters):
			continue
		var weight: float = float(data.get("spawn_weight", GameData.ENDLESS_WAVE_SETTINGS["weights"].get(etype, GameData.ENDLESS_WAVE_SETTINGS["default_weight"])))
		if weight <= 0.0:
			continue
		pool_keys.append(etype)
		pool_weights.append(weight)

	if pool_keys.is_empty():
		for etype: String in GameData.enemy_types.keys():
			if not (etype in GameData.boss_types) and not GameData.enemy_types[etype].get("summon_only", false):
				pool_keys.append(etype)
				pool_weights.append(1.0)

	for stage in GameData.WAVE_STAGE_TEMPLATES:
		if wave_num >= int(stage["min"]) and wave_num <= int(stage["max"]):
			var count: int = int(stage["base_count"]) + (wave_num - int(stage["min"])) * int(stage["count_per_wave"])
			for i in range(count):
				queue.append(_weighted_pick(pool_keys, pool_weights))
			return _apply_campaign_regular_budget(_enforce_companion_rules(queue), wave_num, budget_override)

	# Бесконечный режим (волны 41+)
	var total_count: int = int(GameData.ENDLESS_WAVE_SETTINGS["base_count"]) + wave_num
	for i in range(total_count):
		queue.append(_weighted_pick(pool_keys, pool_weights))

	if wave_num % 10 == 0 and not GameData.boss_types.is_empty():
		var boss_count: int = maxi(1, wave_num / 20)
		for j in range(boss_count):
			queue.append(GameData.boss_types.pick_random())

	return _enforce_companion_rules(queue)

static func _build_weighted_early_wave(wave_num: int, allowed_monsters: Array, budget_override: int = -1) -> Array[String]:
	var budget: int = budget_override if budget_override > 0 else int(GameData.CAMPAIGN_WAVE_BUDGETS.get(wave_num, GameData.EARLY_WAVE_WEIGHT_BUDGETS.get(wave_num, 40)))
	var pool: Dictionary = {}

	for mkey: String in GameData.enemy_types.keys():
		var data: Dictionary = GameData.enemy_types[mkey]
		if mkey in GameData.boss_types or data.get("summon_only", false):
			continue
		if wave_num <= 3 and float(data.get("hp", 30)) > 50.0:
			continue
		if not allowed_monsters.is_empty() and not (mkey in allowed_monsters):
			continue
		var w: int = int(GameData.VERSUS_MONSTER_COSTS.get(mkey, 25))
		if w > 0:
			pool[mkey] = w

	var queue: Array[String] = []
	var remaining: int = budget
	var all_keys: Array[String] = []
	for k: String in pool.keys():
		all_keys.append(k)

	while remaining > 0:
		var affordable: Array[String] = []
		for k: String in all_keys:
			var candidate: Array[String] = queue.duplicate()
			candidate.append(k)
			candidate = _enforce_companion_rules(candidate)
			var total_cost := 0
			var permitted := true
			for companion: String in candidate:
				if not pool.has(companion):
					permitted = false
				total_cost += int(GameData.VERSUS_MONSTER_COSTS.get(companion, 25))
			if permitted and total_cost <= budget:
				affordable.append(k)
		if affordable.is_empty():
			break
		var picked: String = affordable[randi() % affordable.size()]
		queue.append(picked)
		queue = _enforce_companion_rules(queue)
		remaining = budget
		for enemy: String in queue:
			remaining -= int(pool[enemy])

	queue.shuffle()
	return queue

static func _apply_campaign_regular_budget(queue: Array[String], wave_num: int, budget_override: int = -1) -> Array[String]:
	if not GameData.CAMPAIGN_WAVE_BUDGETS.has(wave_num):
		return queue
	var target := budget_override if budget_override > 0 else int(GameData.CAMPAIGN_WAVE_BUDGETS[wave_num])
	var regular: Array[String] = []
	var bosses: Array[String] = []
	for key: String in queue:
		if key in GameData.boss_types:
			bosses.append(key)
		else:
			regular.append(key)
	if regular.is_empty() or target <= 0:
		return queue
	regular.shuffle()
	var tuned: Array[String] = []
	var max_attempts := maxi(regular.size() * 12, 120)
	for i in range(max_attempts):
		var candidate := tuned.duplicate()
		candidate.append(regular[i % regular.size()])
		var enforced := _enforce_companion_rules(candidate)
		if _queue_cost(enforced) <= target:
			tuned = enforced
		else:
			# После превышения лимита последующие элементы не помогут,
			# так как стоимость только растёт.
			break
	if tuned.is_empty():
		# Не допускаем пустую волну при слишком маленьком экспериментальном бюджете.
		tuned.append(regular[0])
	var result: Array[String] = tuned
	result.append_array(bosses)
	return _enforce_companion_rules(result)

static func _queue_cost(queue: Array[String]) -> int:
	var total := 0
	for key: String in queue:
		total += int(GameData.VERSUS_MONSTER_COSTS.get(key, 25))
	return total

static func _enforce_companion_rules(queue: Array[String]) -> Array[String]:
	var result: Array[String] = queue.duplicate()
	var changed: bool = true
	while changed:
		changed = false
		for leader: String in GameData.ENEMY_COMPANION_RULES.keys():
			if not (leader in result):
				continue
			var required_list: Array = GameData.ENEMY_COMPANION_RULES[leader]
			for companion: String in required_list:
				if not (companion in result):
					var leader_idx: int = result.find(leader)
					result.insert(maxi(0, leader_idx), companion)
					changed = true
	return result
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
