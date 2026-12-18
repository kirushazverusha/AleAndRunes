class_name AdaptiveBalanceController
extends RefCounted

## Feedback-контроллер бюджета одиночной кампании.
##
## WavePowerModel отвечает за прогноз силы текущей обороны.
## Этот класс корректирует прогноз по фактическому результату прошлых волн.

const CFG := GameData.WAVE_FEEDBACK

var feedback_factor := 1.0
var pressure_ema := float(CFG.target)
var history: Array[Dictionary] = []
var streak := 0
var perfect_wins := 0
var _ceiling := float(CFG.maximum)
var dominance := 0.0
var _route_lengths := {}

func rhythm_factor(wave: int) -> float:
	# Для волн с несколькими боссами ритм применяется до ограничения бюджета.
	if CFG.boss_rhythm.has(wave):
		return CFG.boss_rhythm[wave]
	var rhythm := float(CFG.rhythm[wave % 10]) if wave > 10 else 1.0
	if rhythm >= 1.0 or history.is_empty() or history.back().wave != wave - 1:
		return rhythm
	var last: Dictionary = history.back()
	if last.leaked_enemies > 0 or last.tavern_damage > 0:
		return CFG.leak_relief
	if last.get("max_depth", 0.0) >= CFG.near_leak or last.tavern_hp <= last.max_tavern_hp * CFG.critical_hp:
		return rhythm
	for band: Array in CFG.relief_bands:
		if last.mean_depth < band[0]:
			return band[1]
	return rhythm

func budget_ceiling() -> float:
	return _ceiling

func _update_dominance(result: Dictionary) -> void:
	dominance = 0.0
	if streak < CFG.streak_length:
		return
	_ceiling = maxf(_ceiling, CFG.streak_maximum)
	var window := int(CFG.dominance_window)
	if history.size() < window - 1:
		return
	var depth_sum := float(result.mean_depth)
	for i in range(1, window):
		depth_sum += history[-i].mean_depth
	var average := depth_sum / window
	for index in CFG.dominance_tiers.size():
		var tier: Array = CFG.dominance_tiers[index]
		if perfect_wins >= tier[0] and average < tier[1]:
			_ceiling = maxf(_ceiling, tier[2])
			if result.tavern_hp > result.max_tavern_hp * CFG.critical_hp and result.get("max_depth", 0.0) < CFG.near_leak:
				dominance = float(index + 1) / CFG.dominance_tiers.size()

func modifiers(wave: int) -> Dictionary:
	var strength := dominance if not history.is_empty() and history.back().wave == wave - 1 else 0.0
	return {"hp": 1.0 + strength * CFG.hp_bonus, "speed": 1.0 + strength * CFG.speed_bonus,
		"elite_share": strength * CFG.elite_share}

func apply_to_budget(predicted: int, reference: int, wave := 0) -> int:
	if predicted <= 0:
		return predicted
	var target := roundi(predicted * feedback_factor * rhythm_factor(wave))
	return clampi(target, ceili(reference * CFG.minimum), floori(reference * budget_ceiling()))

func begin_wave() -> void:
	_route_lengths.clear()

func interval_factor(wave: int) -> float:
	if wave < CFG.density_from_wave or history.is_empty():
		return 1.0
	var last: Dictionary = history.back()
	if last.wave != wave - 1 or last.leaked_enemies > 0 or last.tavern_damage > 0:
		return 1.0
	if last.tavern_hp <= last.max_tavern_hp * CFG.critical_hp:
		return 1.0
	for band: Array in CFG.density_bands:
		if last.mean_depth < band[0]:
			return band[1]
	return 1.0

# Доля пути по оставшейся длине текущего отрезка и следующих отрезков.
# На пересечениях маршрута номер контрольной точки однозначно задаёт отрезок.
func depth(enemy: Enemy) -> float:
	var flying := "flying" in enemy.abilities
	if not _route_lengths.has(flying):
		var lengths := PackedFloat64Array()
		lengths.resize(GameData.CHECKPOINTS.size() + 1)
		for i in range(GameData.CHECKPOINTS.size() - 1, -1, -1):
			var start := GameData.SPAWN_CELL if i == 0 else GameData.CHECKPOINTS[i - 1]
			var points := Pathfinder.get_segment_points(start, GameData.CHECKPOINTS[i], MatchState.placed_runes, flying)
			lengths[i] = lengths[i + 1]
			for j in range(1, points.size()):
				lengths[i] += points[j - 1].distance_to(points[j])
		_route_lengths[flying] = lengths
	var remaining: PackedFloat64Array = _route_lengths[flying]
	var distance := remaining[mini(enemy.checkpoint_index + 2, remaining.size() - 1)]
	var pos := enemy.position
	for point in enemy.path_points:
		distance += pos.distance_to(point)
		pos = point
	return clampf(1.0 - distance / maxf(1.0, remaining[0]), 0.0, 1.0)

func record_wave(result: Dictionary) -> void:
	var damage_ratio := float(result.tavern_damage) / maxi(1, result.max_tavern_hp)
	var leak_ratio := float(result.leaked_enemies) / maxi(1, result.spawned_count)
	var pressure := clampf(damage_ratio * CFG.damage_weight + leak_ratio * CFG.leak_weight, 0.0, 1.0)
	pressure_ema = lerpf(pressure_ema, pressure, CFG.alpha)
	var clean: bool = result.leaked_enemies == 0 and result.tavern_damage == 0
	perfect_wins = perfect_wins + 1 if clean and result.wave >= CFG.boost_from_wave else 0
	streak = mini(CFG.streak_length, perfect_wins)
	_update_dominance(result)
	var step := (float(CFG.target) - pressure_ema) * float(CFG.gain)
	if result.tavern_hp <= result.max_tavern_hp * CFG.critical_hp and result.tavern_damage > 0:
		step = -float(CFG.max_step)
	elif not clean:
		# После прорыва прошлые лёгкие волны не должны повышать бюджет.
		step = minf(0.0, minf(step, (float(CFG.target) - pressure) * CFG.gain))
	elif streak > 0:
		var fill := clampf(float(result.actual_wave_cost) / result.target_budget, 0.0, 1.0)
		var speed := clampf(1.0 - float(result.clear_time) / CFG.clear_seconds, 0.0, 1.0)
		var band := clampi(floori(result.mean_depth * 10.0), 0, CFG.depth_steps.size() - 1)
		step = CFG.depth_steps[band] if result.mean_depth != 0.70 else 0.0
		if step > 0.0:
			step *= float(streak) / CFG.streak_length * fill * (0.75 + 0.25 * speed)
			if result.get("max_depth", 0.0) >= CFG.near_leak:
				step *= CFG.near_leak_factor
	else:
		step = 0.0
	var previous := feedback_factor
	step = clampf(step, -CFG.max_step, CFG.boost_cap)
	feedback_factor = clampf(previous * (1.0 + step), CFG.minimum, budget_ceiling())
	var snapshot := result.duplicate()
	snapshot.merge({"pressure": pressure, "pressure_ema": pressure_ema, "streak": streak,
		"step": feedback_factor / previous - 1.0, "feedback_factor": feedback_factor})
	history.append(snapshot)
	if history.size() > 8:
		history.pop_front()
