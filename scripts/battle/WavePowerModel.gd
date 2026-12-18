class_name WavePowerModel
extends RefCounted

const WINDOW_SECONDS := 7.0
const MIN_BUDGET_FACTOR := 0.90
const MAX_BUDGET_FACTOR := 1.15

static func hp_scale(wave: int) -> float:
	var campaign: bool = not NetworkManager.is_mp and not GameData.DIFFICULTY_MODES.get(MatchState.difficulty, {}).get("endless", false)
	var anchor := mini(wave, GameData.HP_REFERENCE_WAVE) if campaign else wave
	var scale := pow(1.17, clampi(anchor - 6, 0, 9)) * pow(1.21, maxi(0, anchor - 15))
	if wave > anchor:
		var last := GameData.POWER_7S.size() - 1
		var ratio: float = float(GameData.POWER_7S[mini(wave, last)]) / GameData.POWER_7S[anchor]
		scale *= pow(ratio, GameData.POWER_HP_EXPONENT) * pow(GameData.HP_GROWTH_AFTER_PROFILE, maxi(0, wave - last))
	return scale

static func speed_scale(wave: int) -> float:
	var scale := 1.0 + clampi(wave - 1, 0, 5) * 0.012 + maxi(wave - 6, 0) * 0.018
	return scale * (GameData.POST_WAVE_6_ENEMY_SPEED_MULT if wave > 6 else 1.0)

static func adaptive_budget(base_budget: int, power: float, reference: float) -> int:
	if base_budget <= 0 or reference <= 0.0 or power <= 0.0:
		return base_budget
	var factor := pow(power / reference, GameData.ADAPTATION_EXPONENT)
	return maxi(1, roundi(base_budget * clampf(factor, MIN_BUDGET_FACTOR, MAX_BUDGET_FACTOR)))

static func budget(wave: int, power: float) -> int:
	var reference := float(GameData.POWER_7S[wave])
	var adapted := adaptive_budget(roundi(reference * GameData.WAVE_LOAD[wave]), power, reference)
	return roundi(adapted * GameData.CAMPAIGN_BUDGET_MULT)

static func campaign_roster(wave: int) -> Dictionary:
	# Цена и генератор должны учитывать одну и ту же обязательную свиту.
	var fixed: Dictionary = GameData.WAVE_CONFIG.get(wave, {}).duplicate()
	for leader: String in GameData.ENEMY_COMPANION_RULES:
		if fixed.has(leader):
			for companion: String in GameData.ENEMY_COMPANION_RULES[leader]:
				if not fixed.has(companion):
					fixed[companion] = 1
	return fixed

static func fixed_hp_factor(wave: int, target: int, weather: Dictionary) -> float:
	if target <= 0 or not GameData.WAVE_CONFIG.has(wave):
		return 1.0
	var minimum := 0
	var fixed := campaign_roster(wave)
	for key: String in fixed:
		minimum += int(fixed[key]) * enemy_cost(key, wave, weather)
	return minf(1.0, float(target) / maxi(1, minimum))

static func estimate_towers_damage_7s(towers: Dictionary, path := PackedVector2Array(), boss := false) -> float:
	var total := 0.0
	var weights := [0.65, 0.25, 0.10] if boss else [0.30, 0.45, 0.25]
	for i in 3:
		var targets: int = [1, 3, 8][i]
		var dps := 0.0
		var poison := 0.0
		var control := 0.0
		var mark := 1.0
		for tower: Tower in towers.values():
			var stats := tower.get_stats()
			var effects := GameData.get_effects(stats)
			var radius := float(stats.get("range", 1.5)) * GameData.CELL_SIZE
			var covered := 0
			for point in path:
				if point.distance_squared_to(tower.position) <= radius * radius:
					covered += 1
			var coverage := 1.0 if path.is_empty() else minf(1.0, covered / 4.0)
			if coverage == 0.0 or "aura_speed" in effects:
				continue
			var aura: bool = stats.get("attack_mode") == "aura"
			var hits := targets if aura else mini(targets, int(stats.get("projectile_count", 1)))
			var rate := 1.0 if aura else float(stats.get("attack_speed", 0.0)) * (1.0 + tower.cached_aura_bonus)
			var mult := 1.0
			if "crit" in effects:
				mult += float(stats.get("crit_chance", 0.1)) * (float(stats.get("crit_mult", 2)) - 1.0)
			if "chain_lightning" in effects:
				for jump in range(1, mini(targets-1, int(stats.get("chain_count", 3))) + 1):
					mult += pow(float(stats.get("chain_decay", 0.75)), jump)
			if "splash" in effects:
				mult += (targets-1) * float(stats.get("splash_factor", 0.5))
			dps += float(stats.get("damage", 0.0)) * hits * rate * mult * coverage
			if "poison" in effects:
				var uptime := minf(1.0, rate * float(stats.get("poison_duration", 180)) / 60.0)
				poison = maxf(poison, float(stats.get("poison_dps", 10)) * hits * uptime * coverage)
			if "mark" in effects:
				mark = maxf(mark, 1.0 + (float(stats.get("mark_damage_factor", 1.2))-1.0) * coverage * hits / targets)
			var slow := 1.0 - float(stats.get("aura_slow_factor", stats.get("slow_factor", 1.0)))
			var stun := float(stats.get("stun_chance", 0.0)) * float(stats.get("stun_duration", 60)) / 60.0 * rate
			control = maxf(control, maxf(slow, stun) * coverage * hits / targets)
		total += weights[i] * (dps + poison) * mark * (1.0 + minf(0.30, control * 0.5))
	return total * WINDOW_SECONDS

# Ожидаемые доли попаданий для нейтрального состава башен.
static func enemy_cost(key: String, wave: int, weather: Dictionary = {}) -> int:
	var data: Dictionary = GameData.enemy_types[key]
	var hp := roundf(float(data.hp) * hp_scale(wave))
	var cost := hp * float(data.speed) * speed_scale(wave)
	cost *= float(weather.get("enemy_hp_mult", 1.0)) * float(weather.get("enemy_speed_mult", 1.0))
	cost /= 1.0 - float(weather.get("enemy_resist_bonus", 0.0))
	if weather.has("split_copies"):
		cost *= float(weather.split_hp_mult) + float(weather.split_copies) / float(weather.split_incoming_mult)
	for ability: String in data.get("abilities", []):
		var cfg: Dictionary = GameData.ABILITY_SETTINGS.get(ability, {})
		match ability:
			"armor", "wooden_shield", "phys_resist_25", "magic_resist_25":
				var share := 0.90 if ability == "armor" else (0.35 if ability == "wooden_shield" else 0.45)
				cost /= 1.0 - share * (1.0 - float(cfg.damage_multiplier))
			"evasive", "projectile_dodge_25":
				if wave >= int(cfg.get("min_wave", 1)):
					cost /= 1.0 - 0.7 * float(cfg.dodge_chance)
			"flying":
				cost /= 1.0 - 0.2 * (1.0 - float(cfg.aura_damage_multiplier))
			"split_rats":
				if not weather.has("split_copies"):
					cost += int(cfg.count) * enemy_cost(cfg.spawn_type, wave, weather)
			_:
				cost *= float(GameData.THREAT_MODIFIERS.get(ability, 1.0))
	return maxi(1, roundi(cost))
