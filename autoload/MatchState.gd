extends Node

signal state_changed
signal tavern_damaged(new_hp: int, max_hp: int)
signal game_over(won: bool)
signal card_applied(card_id: String)

var placed_runes: Dictionary = {}       # Vector2i -> Dictionary
var hand_runes: Array[Dictionary] = []
var selected_rune_index: int = -1

var walls_placed: int = 0
var tower_placed: bool = false
var max_walls: int = GameData.START_MAX_WALLS
var max_towers: int = GameData.START_MAX_TOWERS

var tavern_hp: int = GameData.START_TAVERN_HP
var max_tavern_hp: int = GameData.START_TAVERN_HP
var tavern_regen: int = 0

var wave_number: int = 0
var completed_waves: int = 0
var card_bonuses: Dictionary = {}
var wave_in_progress: bool = false
var game_speed: float = 1.0
var speed_level_index: int = 0

var difficulty: String = "normal"
var patron_god: String = "none"
var active_weather: Variant = null
var reroll_used: bool = false

var total_damage: float = 0.0
var damage_by_source: Dictionary = {}  # display_name -> float

var rune_stats: Dictionary = {}
var recipe_stats: Dictionary = {}

# Модификаторы от редких карт
var bonus_rune_luck: int = 0
var aura_speed_multiplier: float = 1.0
var spawn_mark_duration: int = 0
var spawn_mark_factor: float = 1.2
var desperation_damage_bonus: float = 0.0
var strongest_target_bonus: float = 0.0
var first_recipe_key: String = ""
var first_recipe_wave: int = 0

func reset_for_new_run() -> void:
	placed_runes.clear()
	hand_runes.clear()
	selected_rune_index = -1
	walls_placed = 0
	tower_placed = false
	max_walls = GameData.START_MAX_WALLS
	max_towers = GameData.START_MAX_TOWERS
	tavern_hp = GameData.START_TAVERN_HP
	max_tavern_hp = GameData.START_TAVERN_HP
	tavern_regen = 0
	wave_number = 0
	completed_waves = 0
	card_bonuses.clear()
	wave_in_progress = false
	game_speed = 1.0
	speed_level_index = 0
	active_weather = null
	reroll_used = false
	total_damage = 0.0
	damage_by_source.clear()
	bonus_rune_luck = 0
	aura_speed_multiplier = 1.0
	spawn_mark_duration = 0
	spawn_mark_factor = 1.2
	desperation_damage_bonus = 0.0
	strongest_target_bonus = 0.0
	first_recipe_key = ""
	first_recipe_wave = 0

	# Копируем базовые статы рун и рецептов для модификации в рамках забега
	rune_stats = GameData.RUNES_CONFIG.duplicate(true)
	recipe_stats = GameData.get_recipes_for_mode(difficulty).duplicate(true)
	_apply_meta_bonuses()
	_apply_patron_bonuses()
	emit_signal("state_changed")

func _apply_patron_bonuses() -> void:
	var god: Dictionary = GameData.PATRON_GODS.get(patron_god, {})
	if god.is_empty():
		return
	var rng_m: float = float(god.get("range_mult", 1.0))
	var spd_m: float = float(god.get("attack_speed_mult", 1.0))
	var dmg_m: float = float(god.get("damage_mult", 1.0))

	if rng_m != 1.0 or spd_m != 1.0 or dmg_m != 1.0:
		for rname in rune_stats.keys():
			for lvl in rune_stats[rname]["levels"].keys():
				var st: Dictionary = rune_stats[rname]["levels"][lvl]
				if st.has("range") and float(st["range"]) > 0.0:
					st["range"] = snappedf(float(st["range"]) * rng_m, 0.01)
				if st.has("attack_speed") and float(st["attack_speed"]) > 0.0:
					st["attack_speed"] = snappedf(float(st["attack_speed"]) * spd_m, 0.01)
				if st.has("damage") and float(st["damage"]) > 0.0:
					st["damage"] = maxi(1, int(roundf(float(st["damage"]) * dmg_m)))
		for rkey in recipe_stats.keys():
			var rec: Dictionary = recipe_stats[rkey]
			if rec.has("range") and float(rec["range"]) > 0.0:
				rec["range"] = snappedf(float(rec["range"]) * rng_m, 0.01)
			if rec.has("attack_speed") and float(rec["attack_speed"]) > 0.0:
				rec["attack_speed"] = snappedf(float(rec["attack_speed"]) * spd_m, 0.01)
			if rec.has("damage") and float(rec["damage"]) > 0.0:
				rec["damage"] = maxi(1, int(roundf(float(rec["damage"]) * dmg_m)))

	tavern_regen += int(god.get("regen_bonus", 0))
	var hp_m: float = float(god.get("max_hp_mult", 1.0))
	if hp_m != 1.0:
		max_tavern_hp = maxi(20, int(roundf(float(max_tavern_hp) * hp_m)))
		tavern_hp = mini(tavern_hp, max_tavern_hp)


func _apply_meta_bonuses() -> void:
	var b: Dictionary = SaveManager.get_upgrade_bonuses()
	if NetworkManager.is_mp and NetworkManager.mp_mode == "coop":
		max_walls = 2
	if b["max_hp"] > 0:
		max_tavern_hp = min(GameData.MAX_TAVERN_HP_CAP, max_tavern_hp + b["max_hp"])
		tavern_hp = max_tavern_hp
	tavern_regen += b["tavern_regen"]
	max_walls += int(b["extra_walls"])
	max_towers += int(b["extra_towers"])
	if b["damage_percent"] > 0:
		var mult: float = 1.0 + float(b["damage_percent"]) / 100.0
		for rname in rune_stats.keys():
			for lvl in rune_stats[rname]["levels"].keys():
				var st: Dictionary = rune_stats[rname]["levels"][lvl]
				if st.has("damage"):
					st["damage"] = int(st["damage"] * mult)
		for rkey in recipe_stats.keys():
			var rec: Dictionary = recipe_stats[rkey]
			if rec.has("damage"):
				rec["damage"] = int(rec["damage"] * mult)


func damage_tavern(amount: int) -> void:
	tavern_hp = max(0, tavern_hp - amount)
	emit_signal("tavern_damaged", tavern_hp, max_tavern_hp)
	if tavern_hp <= 0:
		wave_in_progress = false
		emit_signal("game_over", false)

func _card_delta(key: String, amount: float, cap: float) -> float:
	var current: float = float(card_bonuses.get(key, 0.0))
	var delta := clampf(amount, 0.0, maxf(0.0, cap - current))
	card_bonuses[key] = current + delta
	return delta

func _all_tower_stats() -> Array[Dictionary]:
	var result: Array[Dictionary] = []
	for rune in rune_stats.values():
		for stats: Dictionary in rune["levels"].values():
			result.append(stats)
	for stats: Dictionary in recipe_stats.values():
		result.append(stats)
	return result

func _apply_percent_card(key: String, amount: float, stat: String) -> void:
	var previous: float = float(card_bonuses.get(key, 0.0))
	var delta := _card_delta(key, amount, 30.0)
	var ratio := (100.0 + previous + delta) / (100.0 + previous)
	for stats in _all_tower_stats():
		if stats.has(stat):
			stats[stat] = float(stats[stat]) * ratio

func apply_card_bonus(card_id: String) -> void:
	match card_id:
		"damage_boost":
			_apply_percent_card("damage_percent", 5.0, "damage")
		"range_boost":
			var delta := _card_delta("range", 0.25, 1.0)
			for stats in _all_tower_stats():
				if stats.has("range"):
					stats["range"] = float(stats["range"]) + delta
		"speed_boost":
			_apply_percent_card("speed_percent", 6.0, "attack_speed")
		"tavern_heal":
			tavern_hp = mini(max_tavern_hp, tavern_hp + 25)
		"tavern_regen":
			tavern_regen += int(_card_delta("tavern_regen", 3.0, 12.0))
		"max_hp":
			var delta := int(_card_delta("max_hp", 15.0, 60.0))
			max_tavern_hp = mini(GameData.MAX_TAVERN_HP_CAP, max_tavern_hp + delta)
			tavern_hp = mini(max_tavern_hp, tavern_hp + delta)
		"brokkr_forge":
			var upgradable: Array[Vector2i] = []
			for cell: Vector2i in placed_runes.keys():
				if placed_runes[cell].get("type") == "tower" and int(placed_runes[cell].get("level", 1)) < 5:
					upgradable.append(cell)
			upgradable.shuffle()
			for cell: Vector2i in upgradable.slice(0, 3):
				placed_runes[cell]["level"] = mini(5, int(placed_runes[cell].get("level", 1)) + 1)

		"odin_eye":
			strongest_target_bonus += 0.25
		"mimir_wisdom":
			bonus_rune_luck += 30
		"thor_wrath":
			for rkey in recipe_stats.keys():
				var rec: Dictionary = recipe_stats[rkey]
				if rec.has("damage") and float(rec["damage"]) > 0.0:
					rec["damage"] = maxi(1, int(roundf(float(rec["damage"]) * 1.25)))
		"niflheim_breath":
			for rname in rune_stats.keys():
				for lvl in rune_stats[rname]["levels"].keys():
					var st: Dictionary = rune_stats[rname]["levels"][lvl]
					for sk in ["slow_factor", "aura_slow_factor"]:
						if st.has(sk):
							st[sk] = maxf(0.15, float(st[sk]) - 0.15)
			for rkey in recipe_stats.keys():
				var rec: Dictionary = recipe_stats[rkey]
				for sk in ["slow_factor", "aura_slow_factor"]:
					if rec.has(sk):
						rec[sk] = maxf(0.15, float(rec[sk]) - 0.15)
		"jormungandr_venom":
			for rname in rune_stats.keys():
				for lvl in rune_stats[rname]["levels"].keys():
					var st: Dictionary = rune_stats[rname]["levels"][lvl]
					if st.has("poison_dps"):
						st["poison_dps"] = maxi(1, int(roundf(float(st["poison_dps"]) * 1.5)))
					if st.has("poison_duration"):
						st["poison_duration"] = int(roundf(float(st["poison_duration"]) * 1.5))
			for rkey in recipe_stats.keys():
				var rec: Dictionary = recipe_stats[rkey]
				if rec.has("poison_dps"):
					rec["poison_dps"] = maxi(1, int(roundf(float(rec["poison_dps"]) * 1.5)))
				if rec.has("poison_duration"):
					rec["poison_duration"] = int(roundf(float(rec["poison_duration"]) * 1.5))
		"loki_curse":
			spawn_mark_duration = maxi(spawn_mark_duration, 360)
			spawn_mark_factor = 1.2
		"valhalla_echo":
			aura_speed_multiplier *= 2.0
		"berserker_rune":
			desperation_damage_bonus = maxf(desperation_damage_bonus, 0.40)
		"thunder_hammer":
			for rname in rune_stats.keys():
				for lvl in rune_stats[rname]["levels"].keys():
					var st: Dictionary = rune_stats[rname]["levels"][lvl]
					if st.has("splash_radius"):
						st["splash_radius"] = float(st["splash_radius"]) + 0.5
					if st.has("stun_duration"):
						st["stun_duration"] = int(st["stun_duration"]) + 30
			for rkey in recipe_stats.keys():
				var rec: Dictionary = recipe_stats[rkey]
				if rec.has("splash_radius"):
					rec["splash_radius"] = float(rec["splash_radius"]) + 0.5
				if rec.has("stun_duration"):
					rec["stun_duration"] = int(rec["stun_duration"]) + 30
	emit_signal("card_applied", card_id)
	emit_signal("state_changed")
