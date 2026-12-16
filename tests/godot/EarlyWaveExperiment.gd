extends RefCounted

# Test-only alternatives. The campaign generator remains unchanged.
const PRESETS := ["capped10", "budget10", "budget20"]
const BASE_BUDGETS := {1: 40, 2: 56, 3: 88, 4: 112, 5: 144, 6: 172, 7: 204, 8: 240, 9: 280}

static func build(wave: int, allowed: Array, preset: String) -> Array[String]:
	var base: int = BASE_BUDGETS[wave]
	var legacy := preset == "capped10"
	var budget := int(floor(base * (1.2 if preset == "budget20" else 1.1)))
	var pool: Dictionary = {}
	for key: String in GameData.enemy_types:
		if key in GameData.boss_types or GameData.enemy_types[key].get("summon_only", false):
			continue
		if not allowed.is_empty() and key not in allowed:
			continue
		pool[key] = int(GameData.VERSUS_MONSTER_COSTS.get(key, 25))
	var queue: Array[String] = []
	var spent := 0
	var raw_spent := 0
	while true:
		var choices: Array[String] = []
		for key: String in pool:
			var candidate: Array[String] = queue.duplicate()
			candidate.append(key)
			candidate = WaveBuilder._enforce_companion_rules(candidate)
			if _cost(candidate, pool) <= budget and (not legacy or int(pool[key]) <= base - raw_spent):
				choices.append(key)
		if choices.is_empty():
			break
		var picked: String = choices[randi() % choices.size()]
		raw_spent += int(pool[picked])
		queue.append(picked)
		queue = WaveBuilder._enforce_companion_rules(queue)
		spent = _cost(queue, pool)
		if spent >= budget:
			break
	# Legacy remainder bonus is attempted once, subject to the total cap.
	if legacy and raw_spent < base:
		var bonus: Array[String] = []
		for key: String in pool:
			var candidate: Array[String] = queue.duplicate()
			candidate.append(key)
			if int(pool[key]) <= base and _cost(WaveBuilder._enforce_companion_rules(candidate), pool) <= budget:
				bonus.append(key)
		if not bonus.is_empty():
			queue.append(bonus[randi() % bonus.size()])
			queue = WaveBuilder._enforce_companion_rules(queue)
	queue.shuffle()
	return queue

static func _cost(queue: Array[String], pool: Dictionary) -> int:
	var total := 0
	for key: String in queue:
		if not pool.has(key):
			return 2147483647
		total += int(pool[key])
	return total
