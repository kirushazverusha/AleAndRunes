class_name TavernBetController
extends RefCounted

## Pure state machine for the first tavern bet, “Ещё бочку!”.

const OFFER_WAVES := [6, 12, 18, 24, 31, 35, 39]

var wave := 0
var offered := false
var accepted := false
var closed := false
var won := false
var original_count := 0
var extra_count := 0
var reward := ""
var rewards: Array[String] = ["smith_mark", "bottle_thunder"]

func prepare(next_wave: int, queue: Array) -> Dictionary:
	wave = next_wave
	offered = next_wave in OFFER_WAVES and _regular_count(queue) > 0
	accepted = false
	closed = not offered
	won = false
	reward = ""
	original_count = _regular_count(queue)
	extra_count = ceili(float(original_count) * 0.25) if offered else 0
	return snapshot()

func accept() -> bool:
	if not offered or closed or accepted:
		return false
	accepted = true
	return true

func source_spawned(count: int) -> void:
	if accepted and not closed and count >= ceili(float(original_count) * 0.5):
		closed = true

func report_leak() -> void:
	if not accepted:
		closed = true
		return
	won = false
	closed = true

func finish_wave(leaked_enemies: int) -> Dictionary:
	if accepted and leaked_enemies == 0:
		won = true
	else:
		won = false
	reward = "choice" if won else ""
	closed = true
	return {"accepted": accepted, "won": won, "extra_count": extra_count,
		"reward": reward, "rewards": rewards.duplicate() if won else []}

func reset_for_wave(next_wave: int, queue: Array) -> Dictionary:
	return prepare(next_wave, queue)

func close_on_breach() -> void:
	report_leak()

func finish(leaked_enemies: int) -> Dictionary:
	return finish_wave(leaked_enemies)

func choose_reward(kind: String) -> bool:
	if not won or reward != "choice":
		return false
	var normalized := kind
	if kind == "forge_mark":
		normalized = "smith_mark"
	elif kind == "thunder_bottle":
		normalized = "bottle_thunder"
	if normalized not in rewards:
		return false
	reward = normalized
	return true

func snapshot() -> Dictionary:
	return {"wave": wave, "offered": offered, "accepted": accepted, "closed": closed,
		"original_count": original_count, "extra_count": extra_count,
		"condition": "clear_without_leaks" if offered else "none"}

func _regular_count(queue: Array) -> int:
	var count := 0
	for key in queue:
		var name := str(key)
		if not (name in GameData.boss_types) and not bool(GameData.enemy_types.get(name, {}).get("elite", false)):
			count += 1
	return count
