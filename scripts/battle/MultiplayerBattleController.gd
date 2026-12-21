class_name MultiplayerBattleController
extends RefCounted

var battle: Control
var local_ready: bool = false
var peer_ready: bool = false
var match_ended: bool = false

var versus_budget: int = 85
var _peer_max_budget: int = 85

var versus_send_queue: Array[String] = []
var versus_incoming_queue: Array[String] = []
var enemy_tavern_hp: int = 100
var prep_timer: float = -1.0

func _init(battle_node: Control) -> void:
	battle = battle_node
	var start_gold := GameData.get_versus_wave_income(0)
	versus_budget = start_gold
	_peer_max_budget = start_gold

func is_active() -> bool:
	return NetworkManager.is_mp

func is_coop() -> bool:
	return NetworkManager.is_mp and NetworkManager.mp_mode == "coop"

func is_versus() -> bool:
	return NetworkManager.is_mp and NetworkManager.mp_mode == "versus"

func try_hire_monster(mkey: String) -> bool:
	if match_ended or local_ready or not GameData.VERSUS_MONSTER_COSTS.has(mkey):
		return false
	var cost: int = int(GameData.VERSUS_MONSTER_COSTS[mkey])
	if versus_budget < cost:
		return false
	versus_budget -= cost
	versus_send_queue.append(mkey)
	return true

func refund_monster(mkey: String) -> bool:
	if match_ended or local_ready:
		return false
	var idx := versus_send_queue.rfind(mkey)
	if idx < 0:
		return false
	versus_send_queue.remove_at(idx)
	versus_budget += int(GameData.VERSUS_MONSTER_COSTS.get(mkey, 0))
	return true

func refund_all() -> void:
	if match_ended or local_ready:
		return
	for mkey in versus_send_queue:
		versus_budget += int(GameData.VERSUS_MONSTER_COSTS.get(mkey, 0))
	versus_send_queue.clear()

func on_wave_completed(completed_wave: int) -> void:
	if match_ended:
		return
	if is_versus():
		var income := GameData.get_versus_wave_income(completed_wave + 1)
		versus_budget += income
		_peer_max_budget += income

func consume_incoming_wave() -> Array[String]:
	var q := versus_incoming_queue.duplicate()
	for key in q:
		_peer_max_budget -= int(GameData.VERSUS_MONSTER_COSTS.get(key, 0))
	versus_incoming_queue.clear()
	return q

func reset_turn_state() -> void:
	local_ready = false
	peer_ready = false
	versus_send_queue.clear()
	prep_timer = -1.0

func _ensure_prep_timer() -> void:
	if is_versus() and prep_timer < 0.0:
		prep_timer = 60.0 + 5.0 * float(MatchState.wave_number + 1)

func toggle_ready() -> bool:
	if match_ended:
		return false
	local_ready = not local_ready
	var payload_queue: Array[String] = []
	if local_ready:
		payload_queue = versus_send_queue.duplicate()
		_ensure_prep_timer()

	NetworkManager.send_command({
		"act": "ready",
		"val": local_ready,
		"send_queue": payload_queue
	})
	return local_ready and peer_ready

func process_timer(delta: float) -> bool:
	if match_ended or not is_versus() or prep_timer <= 0.0:
		return false
	if local_ready or peer_ready:
		prep_timer = maxf(0.0, prep_timer - delta)
		if prep_timer <= 0.0:
			return true
	return false

func handle_command(cmd: Dictionary) -> void:
	if match_ended:
		return
	var act: String = str(cmd.get("act", ""))
	match act:
		"coop_cards":
			if NetworkManager.is_coop_client():
				battle._show_god_cards_popup(cmd.get("cards", []))
		"coop_choose_card":
			if is_coop() and NetworkManager.is_host:
				battle._apply_selected_card(str(cmd.get("card", "")))
		"coop_card_applied":
			if NetworkManager.is_coop_client():
				battle._apply_selected_card(str(cmd.get("card", "")))
		"coop_wave_finished":
			if NetworkManager.is_coop_client() and int(cmd.get("wave", 0)) > MatchState.completed_waves:
				MatchState.wave_number = int(cmd["wave"])
				MatchState.total_damage = float(cmd.get("damage", MatchState.total_damage))
				MatchState.tavern_hp = int(cmd.get("hp", MatchState.tavern_hp))
				battle._on_wave_finished()
		"coop_game_over":
			if NetworkManager.is_coop_client():
				MatchState.completed_waves = int(cmd.get("completed", 0))
				MatchState.wave_number = int(cmd.get("wave", MatchState.wave_number))
				MatchState.total_damage = float(cmd.get("damage", MatchState.total_damage))
				MatchState.damage_by_source.clear()
				var leaders = cmd.get("top_sources", [])
				if leaders is Array:
					for entry in leaders.slice(0, 3):
						if entry is Dictionary and entry.has("name") and entry.has("damage"):
							MatchState.damage_by_source[str(entry.name)] = float(entry.damage)
				battle._on_game_over(bool(cmd.get("won", false)))
		"wall", "tower", "downgrade", "delete":
			if not is_coop():
				return
			var c := Vector2i(int(cmd["x"]), int(cmd["y"]))
			match act:
				"wall": battle.net_apply_wall(c)
				"tower": battle.net_apply_tower(c, str(cmd["rune"]), int(cmd["lvl"]))
				"downgrade":
					if not NetworkManager.is_host or MatchState.spend_gold(GameData.DOWNGRADE_TOWER_COST):
						battle.net_apply_downgrade(c)
				"delete":
					if not NetworkManager.is_host or MatchState.spend_gold(GameData.DELETE_OBJ_COST):
						battle.net_apply_delete(c)
		"craft":
			if is_coop():
				var cells_list: Array[Vector2i] = []
				for pair in cmd.get("cells", []):
					cells_list.append(Vector2i(int(pair[0]), int(pair[1])))
				battle.net_apply_craft(str(cmd["rkey"]), cells_list, Vector2i(int(cmd["tx"]), int(cmd["ty"])))
		"merge":
			if is_coop():
				battle.net_apply_merge(Vector2i(int(cmd["tx"]), int(cmd["ty"])), Vector2i(int(cmd["sx"]), int(cmd["sy"])))
		"ready":
			peer_ready = bool(cmd.get("val", false))
			versus_incoming_queue.clear()
			if peer_ready:
				versus_incoming_queue = _sanitize_incoming_horde(cmd.get("send_queue", []))
				_ensure_prep_timer()
			battle.on_mp_ready_changed(local_ready and peer_ready)
		"versus_lost":
			if is_versus():
				match_ended = true
				battle.net_on_opponent_lost()

func _sanitize_incoming_horde(raw_list: Array) -> Array[String]:
	var valid: Array[String] = []
	var spent := 0
	for item in raw_list:
		var mkey := str(item)
		if not GameData.VERSUS_MONSTER_COSTS.has(mkey):
			continue
		var cost: int = int(GameData.VERSUS_MONSTER_COSTS[mkey])
		if spent + cost <= _peer_max_budget:
			spent += cost
			valid.append(mkey)
	return valid
