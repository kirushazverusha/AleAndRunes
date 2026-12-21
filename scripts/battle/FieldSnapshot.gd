class_name FieldSnapshot
extends RefCounted

static func capture(battle: Control) -> Dictionary:
	var enemies: Array[Dictionary] = []
	for node in battle.enemies_layer.get_children():
		var enemy := node as Enemy
		if enemy != null and (enemy.alive or enemy.animation_state == "dead"):
			enemies.append({"type": enemy.type_key, "position": enemy.position, "hp": enemy.hp,
				"max_hp": enemy.max_hp, "checkpoint": enemy.checkpoint_index,
				"poison": enemy.poison_timer, "stun": enemy.stun_timer,
				"mark": enemy.mark_timer, "shield": enemy.shield_active,
				"fracture": enemy.fracture_stacks,
				"ward": enemy.nix_invulnerable, "flip": enemy.sprite.flip_h,
				"pose": enemy.animation_state, "frame": enemy.animation_frame,
				"alpha": enemy.modulate.a})
	return {"enemies": enemies, "placed": MatchState.placed_runes.duplicate(true),
		"hp": MatchState.tavern_hp, "max_hp": MatchState.max_tavern_hp,
		"gold": MatchState.gold,
		"wave": MatchState.wave_number, "active": MatchState.wave_in_progress,
		"damage": MatchState.total_damage, "sources": MatchState.damage_by_source.duplicate(),
		"weather": MatchState.active_weather, "speed": MatchState.game_speed,
		"patron_view": {"theme": MatchState.patron_god, "effects": _patron_effects(battle)}}

static func _patron_effects(battle: Control) -> Array:
	var fx := battle.get_node_or_null("FieldContainer/FxLayer/PatronFx")
	return fx.snapshot() if fx != null and fx.has_method("snapshot") else []

static func apply_enemies(battle: Control, snapshot: Dictionary) -> void:
	var existing: Array[Node] = battle.enemies_layer.get_children()
	var entries: Array = snapshot.get("enemies", [])
	for i in range(entries.size()):
		var entry: Dictionary = entries[i]
		var enemy: Enemy = existing[i] as Enemy if i < existing.size() else null
		if enemy == null:
			enemy = battle.ENEMY_SCENE.instantiate() as Enemy
			battle.enemies_layer.add_child(enemy)
		if enemy.type_key != str(entry["type"]):
			enemy.setup(str(entry["type"]), int(snapshot["wave"]), entry["position"], int(entry["checkpoint"]))
		enemy.position = entry["position"]
		enemy.hp = float(entry["hp"])
		enemy.max_hp = float(entry["max_hp"])
		enemy.checkpoint_index = int(entry["checkpoint"])
		enemy.poison_timer = float(entry["poison"])
		enemy.stun_timer = float(entry["stun"])
		enemy.mark_timer = float(entry["mark"])
		enemy.fracture_stacks = int(entry.get("fracture", 0))
		enemy.shield_active = float(entry["shield"])
		enemy.nix_invulnerable = bool(entry["ward"])
		enemy.sprite.flip_h = bool(entry["flip"])
		var pose := str(entry.get("pose", "idle" if enemy.stun_timer > 0 else "walk"))
		enemy.alive = pose != "dead"
		enemy.hp_bar.visible = enemy.alive
		enemy.hp_label.visible = enemy.alive
		enemy.modulate.a = float(entry.get("alpha", 1.0))
		enemy.show_pose(pose, int(entry.get("frame", int(Time.get_ticks_msec() / 125) % 4)))
		enemy._update_hp_ui()
		enemy.queue_redraw()
	for i in range(entries.size(), existing.size()):
		existing[i].queue_free()

static func apply_board(battle: Control, snapshot: Dictionary) -> void:
	var placed: Dictionary = snapshot.get("placed", {})
	for coord: Vector2i in MatchState.placed_runes.keys():
		if not placed.has(coord):
			battle.net_apply_delete(coord)
	for coord: Vector2i in placed:
		var remote: Dictionary = placed[coord]
		if remote == MatchState.placed_runes.get(coord, {}):
			continue
		battle.net_apply_delete(coord)
		if remote.get("type") == "wall":
			battle.net_apply_wall(coord)
		elif remote.get("type") == "tower":
			battle.net_apply_tower(coord, str(remote["rune"]), int(remote["level"]))
		elif remote.get("type") == "recipe_tower":
			MatchState.placed_runes[coord] = remote.duplicate(true)
			battle._spawn_tower_node(coord, "recipe_tower", str(remote["recipe"]), 1)
