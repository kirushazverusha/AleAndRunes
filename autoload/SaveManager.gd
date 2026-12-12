extends Node

const SAVE_PATH := "user://save.json"

var data: Dictionary = {}

func _ready() -> void:
	load_save()

func make_empty_save() -> Dictionary:
	var upgrades := {}
	for key in GameData.UPGRADES.keys():
		upgrades[key] = 0
	return {
		"silver": 0,
		"upgrades": upgrades,
		"stats": {
			"total_waves_passed": 0,
			"total_wins": 0,
			"total_losses": 0,
			"total_damage": 0,
			"best_endless_wave": 0,
			"max_wave_reached": 0,
		},
		"settings": {
			"fullscreen": false,
			"music_volume": 0.5,
			"sfx_volume": 0.8,
		},
		"unlocked_achievements": [],
		"unlocked_monsters": [],
		"unlocked_runes": [],
		"unlocked_recipes": [],
	}

func load_save() -> void:
	if not FileAccess.file_exists(SAVE_PATH):
		data = make_empty_save()
		return
	var file := FileAccess.open(SAVE_PATH, FileAccess.READ)
	var parsed = JSON.parse_string(file.get_as_text())
	if typeof(parsed) != TYPE_DICTIONARY:
		data = make_empty_save()
		return
	data = make_empty_save()
	data.merge(parsed, true)

func save_game() -> void:
	var file := FileAccess.open(SAVE_PATH, FileAccess.WRITE)
	if file:
		file.store_string(JSON.stringify(data, "  "))

func get_upgrade_price(upgrade_key: String) -> int:
	var upg: Dictionary = GameData.UPGRADES[upgrade_key]
	var cur_lvl: int = data["upgrades"].get(upgrade_key, 0)
	if cur_lvl >= upg["max_level"]:
		return -1
	return int(upg["base_price"] * pow(1.5, cur_lvl))

func buy_upgrade(upgrade_key: String) -> bool:
	var price := get_upgrade_price(upgrade_key)
	if price < 0 or data["silver"] < price:
		return false
	data["silver"] -= price
	data["upgrades"][upgrade_key] += 1
	save_game()
	return true

func get_upgrade_bonuses() -> Dictionary:
	var bonuses := {
		"max_hp": 0, "extra_rune": 0, "damage_percent": 0,
		"tavern_regen": 0, "rune_luck": 0, "extra_walls": 0, "extra_towers": 0,
	}
	for key in data["upgrades"].keys():
		var lvl: int = data["upgrades"][key]
		if lvl <= 0 or not GameData.UPGRADES.has(key):
			continue
		var upg: Dictionary = GameData.UPGRADES[key]
		var eff: String = upg["effect"]
		if bonuses.has(eff):
			bonuses[eff] += upg["amount"] * lvl
	return bonuses
func is_monster_unlocked(mkey: String) -> bool:
	if not GameData.UNLOCKABLE_MONSTERS.has(mkey):
		return true
	return mkey in data.get("unlocked_monsters", [])

func is_rune_unlocked(rname: String) -> bool:
	if not GameData.UNLOCKABLE_RUNES.has(rname):
		return true
	return rname in data.get("unlocked_runes", [])

func is_recipe_unlocked(rkey: String) -> bool:
	if not GameData.UNLOCKABLE_RECIPES.has(rkey):
		return true
	return rkey in data.get("unlocked_recipes", [])

func get_unlocked_runes_list() -> Array[String]:
	var res: Array[String] = []
	for r: String in GameData.RUNES_CONFIG.keys():
		if is_rune_unlocked(r):
			res.append(r)
	return res

func get_unlocked_monsters_list() -> Array[String]:
	var res: Array[String] = []
	for m: String in GameData.enemy_types.keys():
		if is_monster_unlocked(m):
			res.append(m)
	return res

func buy_monster_unlock(mkey: String) -> bool:
	if not GameData.UNLOCKABLE_MONSTERS.has(mkey) or is_monster_unlocked(mkey):
		return false
	var price: int = int(GameData.UNLOCKABLE_MONSTERS[mkey]["price"])
	if int(data.get("silver", 0)) < price:
		return false
	data["silver"] = int(data["silver"]) - price
	var arr: Array = data.get("unlocked_monsters", [])
	arr.append(mkey)
	data["unlocked_monsters"] = arr
	save_game()
	return true

func get_achievement_progress(ach_id: String, extra_wave: int = 0, extra_dmg: float = 0.0) -> int:
	var cfg: Dictionary = GameData.ACHIEVEMENTS.get(ach_id, {})
	var skey: String = cfg.get("stat_key", "")
	var stats: Dictionary = data.get("stats", {})
	if skey == "silver":
		return int(data.get("silver", 0))
	if skey == "upgrades_count":
		var total := 0
		for v in data.get("upgrades", {}).values():
			total += int(v)
		return total
	if skey == "max_wave_reached":
		return maxi(int(stats.get("max_wave_reached", 0)), extra_wave)
	if skey == "total_damage":
		return int(stats.get("total_damage", 0)) + int(extra_dmg)
	return int(stats.get(skey, 0))

func evaluate_achievements(extra_wave: int = 0, extra_dmg: float = 0.0) -> Array[String]:
	var stats: Dictionary = data.get("stats", {})
	if extra_wave > int(stats.get("max_wave_reached", 0)):
		stats["max_wave_reached"] = extra_wave

	var done: Array = data.get("unlocked_achievements", [])
	var newly: Array[String] = []

	for ach_id: String in GameData.ACHIEVEMENTS.keys():
		if ach_id in done:
			continue
		var cfg: Dictionary = GameData.ACHIEVEMENTS[ach_id]
		if get_achievement_progress(ach_id, extra_wave, extra_dmg) >= int(cfg["target"]):
			done.append(ach_id)
			newly.append(str(cfg["name"]))

	data["unlocked_achievements"] = done

	var u_runes: Array = data.get("unlocked_runes", [])
	for rname: String in GameData.UNLOCKABLE_RUNES.keys():
		if GameData.UNLOCKABLE_RUNES[rname] in done and rname not in u_runes:
			u_runes.append(rname)
	data["unlocked_runes"] = u_runes

	var u_rec: Array = data.get("unlocked_recipes", [])
	for rkey: String in GameData.UNLOCKABLE_RECIPES.keys():
		if GameData.UNLOCKABLE_RECIPES[rkey] in done and rkey not in u_rec:
			u_rec.append(rkey)
	data["unlocked_recipes"] = u_rec

	if not newly.is_empty():
		save_game()
	return newly
