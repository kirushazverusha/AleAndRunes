class_name Tower
extends Node2D

signal shoot_requested(start_pos: Vector2, target: Enemy, dmg: float, src_type: String, src_key: String, school: String, stats: Dictionary)
signal aura_damage_dealt(enemy: Enemy, dealt: float, src_type: String, src_key: String)

var cell: Vector2i = Vector2i.ZERO
var tower_type: String = "tower"
var rune_name: String = ""
var recipe_key: String = ""
var level: int = 1
var target_mode: String = "Авто"
var cooldown: float = 0.0
var disabled_timer: float = 0.0
var cached_aura_bonus: float = 0.0
var cached_aura_range_bonus: float = 0.0
var cached_aura_damage_bonus: float = 0.0
var is_hovered: bool = false
var is_selected: bool = false
var show_all_auras: bool = false
var fallback_visual := false
var fallback_color := Color("#dab770")

@onready var sprite: Sprite2D = $Sprite2D
@onready var level_label: Label = $LevelLabel

func _fit_tower_sprite(fallback_col: Color) -> void:
	fallback_color = fallback_col
	var cs: float = float(GameData.CELL_SIZE)
	# Основание башни чуть крупнее клетки, а верхушка заметно возвышается над сеткой
	var max_w: float = cs * 1.15
	var height: float = cs * (0.95 + 0.11 * float(level)) if tower_type == "tower" else cs * 1.60

	if sprite.texture != null:
		var tsize: Vector2 = sprite.texture.get_size()
		var sc := minf(max_w / tsize.x, height / tsize.y)
		sprite.scale = Vector2(sc, sc)
		sprite.position.y = cs * 0.44 - tsize.y * sc * 0.5
		sprite.texture_filter = TEXTURE_FILTER_LINEAR
		sprite.modulate = Color.WHITE
	else:
		fallback_visual = true
		fallback_color = fallback_col
		sprite.visible = false


func setup_rune(grid_cell: Vector2i, rname: String, lvl: int) -> void:
	cooldown = 0.0
	cell = grid_cell
	tower_type = "tower"
	rune_name = rname
	level = lvl
	if level_label:
		level_label.text = str(level)
		level_label.visible = true
	var cfg: Dictionary = GameData.RUNES_CONFIG.get(rname, {})
	var path := "res://assets/images/tower-%s.png" % cfg.get("kind", "uruz")
	var level_texture := TowerVisual.rune_texture(str(cfg.get("kind", "uruz")), level)
	if level_texture != null:
		sprite.texture = level_texture
	elif ResourceLoader.exists(path):
		sprite.texture = load(path)
	elif ResourceLoader.exists("res://assets/images/" + str(cfg.get("sprite", ""))):
		sprite.texture = load("res://assets/images/" + str(cfg["sprite"]))
	_fit_tower_sprite(cfg.get("color", Color.WHITE))
	queue_redraw()

func setup_recipe(grid_cell: Vector2i, rkey: String) -> void:
	cooldown = 0.0
	cell = grid_cell
	tower_type = "recipe_tower"
	recipe_key = rkey
	level = 1
	if level_label:
		level_label.visible = false
	var rec: Dictionary = MatchState.recipe_stats.get(rkey, {})
	sprite.texture = TowerVisual.recipe_texture(rkey)
	_fit_tower_sprite(rec.get("color", Color("#ffdc50")))
	queue_redraw()


func _draw() -> void:
	var cs: float = float(GameData.CELL_SIZE)
	var tier := level if tower_type == "tower" else 4
	draw_set_transform(Vector2(0, cs * 0.43), 0, Vector2(1, 0.38))
	for i in range(6):
		draw_circle(Vector2.ZERO, cs * (0.30 + tier * 0.03) - i * 2.0, Color("#04090f", 0.2))
	draw_set_transform(Vector2(0, cs * 0.34), 0, Vector2(1, 0.49))
	for i in range(8):
		draw_circle(Vector2.ZERO, cs * 0.49 - i * (cs * 0.05), Color(fallback_color, 0.035 + tier * 0.009))
	draw_set_transform(Vector2.ZERO)
	if fallback_visual:
		var r_fb := cs * 0.32
		var pts := PackedVector2Array([Vector2(0, -r_fb), Vector2(r_fb * 0.85, 0), Vector2(0, r_fb), Vector2(-r_fb * 0.85, 0)])
		draw_colored_polygon(pts, Color(fallback_color, 0.28))
		draw_polyline(PackedVector2Array([pts[0], pts[1], pts[2], pts[3], pts[0]]), fallback_color, 3.0)
		draw_line(Vector2(-r_fb * 0.45, 0), Vector2(r_fb * 0.45, 0), fallback_color, 2.0)
		draw_line(Vector2(0, -r_fb * 0.45), Vector2(0, r_fb * 0.45), fallback_color, 2.0)
	if disabled_timer > 0.0:
		draw_arc(Vector2.ZERO, cs * 0.39, 0.0, TAU, 24, Color("#ffe16e", 0.85), 3.0)

	var stats := get_stats()
	if stats.get("attack_mode", "projectile") != "aura":
		return
	if not is_hovered and not is_selected and not show_all_auras:
		return

	var r_px: float = float(stats.get("range", 1.5)) * GameData.CELL_SIZE
	var col: Color = stats.get("color", Color("#78c8ff"))
	draw_circle(Vector2.ZERO, r_px, Color(col.r, col.g, col.b, 0.10))
	draw_arc(Vector2.ZERO, r_px, 0.0, TAU, 64, Color(col.r, col.g, col.b, 0.45), 2.0)
	if rune_name == "Иса":
		for i in 12:
			var a := TAU * float(i) / 12.0
			var inner := Vector2(cos(a), sin(a)) * (r_px - 3.0)
			var outer := Vector2(cos(a), sin(a)) * (r_px + (10.0 if i % 3 == 0 else 5.0))
			draw_line(inner, outer, Color("#b9efff", 0.45), 2.0)
	elif rune_name == "Эйваз":
		draw_arc(Vector2.ZERO, r_px * 0.9, -0.8, 1.4, 24, Color("#8ee66d", 0.5), 3.0)

func get_stats() -> Dictionary:
	var base: Dictionary
	if tower_type == "tower":
		base = MatchState.rune_stats[rune_name]["levels"][level].duplicate()
		var cfg: Dictionary = GameData.RUNES_CONFIG[rune_name]
		base["attack_mode"] = cfg["attack_mode"]
		base["damage_school"] = cfg["damage_school"]
		base["color"] = cfg["color"]
		# Level-specific effects override the shared rune definition.
		if not base.has("effect") and not base.has("effects"):
			if cfg.has("effects"):
				base["effects"] = cfg["effects"]
			elif cfg.has("effect"):
				base["effect"] = cfg["effect"]
	else:
		base = MatchState.recipe_stats[recipe_key].duplicate()

	var dmg_mult := 1.0 + cached_aura_damage_bonus
	if MatchState.desperation_damage_bonus > 0.0 and MatchState.max_tavern_hp > 0:
		var missing_ratio := clampf(1.0 - float(MatchState.tavern_hp) / float(MatchState.max_tavern_hp), 0.0, 1.0)
		dmg_mult += MatchState.desperation_damage_bonus * missing_ratio

	var w_cfg: Dictionary = GameData.WEATHER_EVENTS.get(str(MatchState.active_weather), {})
	var rng_mult: float = float(w_cfg.get("tower_range_mult", 1.0)) * (1.0 + cached_aura_range_bonus)
	if base.get("attack_mode", "projectile") == "aura":
		dmg_mult *= float(w_cfg.get("dot_aura_mult", 1.0))

	if base.has("damage") and float(base["damage"]) > 0.0:
		base["damage"] = float(base["damage"]) * dmg_mult
	if base.has("range") and float(base["range"]) > 0.0:
		base["range"] = snappedf(float(base["range"]) * rng_mult, 0.01)
	return base

func recalculate_aura_bonus() -> void:
	var spd_bonus := 0.0
	var rng_bonus := 0.0
	var dmg_bonus := 0.0
	var w_cfg: Dictionary = GameData.WEATHER_EVENTS.get(str(MatchState.active_weather), {})
	var rng_mult: float = float(w_cfg.get("tower_range_mult", 1.0))

	for other_cell: Vector2i in MatchState.placed_runes.keys():
		if other_cell == cell:
			continue
		var d: Dictionary = MatchState.placed_runes[other_cell]
		var st: Dictionary = {}
		if d.get("type") == "tower" and d.get("rune") == "Альгиз":
			st = MatchState.rune_stats["Альгиз"]["levels"][int(d.get("level", 1))]
		elif d.get("type") == "recipe_tower":
			st = MatchState.recipe_stats.get(str(d.get("recipe", "")), {})
		if st.is_empty():
			continue
		var aura_spd: float = float(st.get("aura_attack_speed", 0.0))
		var aura_rng: float = float(st.get("aura_range_bonus", 0.0))
		var aura_dmg: float = float(st.get("aura_damage_bonus", 0.0))
		if aura_spd <= 0.0 and aura_rng <= 0.0 and aura_dmg <= 0.0:
			continue
		var rng_px: float = float(st.get("range", 1.5)) * rng_mult * GameData.CELL_SIZE
		var other_pos := (Vector2(other_cell) + Vector2(0.5, 0.5)) * float(GameData.CELL_SIZE)
		if position.distance_squared_to(other_pos) <= rng_px * rng_px:
			spd_bonus += aura_spd * MatchState.aura_speed_multiplier
			rng_bonus += aura_rng * MatchState.aura_speed_multiplier
			dmg_bonus += aura_dmg * MatchState.aura_speed_multiplier
	cached_aura_bonus = spd_bonus
	cached_aura_range_bonus = rng_bonus
	cached_aura_damage_bonus = dmg_bonus


func _get_hex_debuff() -> float:
	var factor := 1.0
	for node in get_tree().get_nodes_in_group("enemies"):
		var e := node as Enemy
		if e and e.alive and "hex" in e.abilities:
			var hex_rng_sq := pow(float(e.get_ability_cfg("hex").get("range_cells", 2.0)) * GameData.CELL_SIZE, 2.0)
			if e.global_position.distance_squared_to(global_position) <= hex_rng_sq:
				factor = minf(factor, float(e.get_ability_cfg("hex").get("default_attack_factor", 0.70)))
	return factor

func disable_for(sec: float) -> void:
	disabled_timer = maxf(disabled_timer, sec)
	queue_redraw()

func set_aura_visibility(hovered_state: bool, selected_state: bool, show_all: bool) -> void:
	if is_hovered == hovered_state and is_selected == selected_state and show_all_auras == show_all:
		return
	is_hovered = hovered_state
	is_selected = selected_state
	show_all_auras = show_all
	queue_redraw()

func _process(delta: float) -> void:
	if NetworkManager.is_coop_client():
		return
	if not MatchState.wave_in_progress:
		return
	var dt := delta * MatchState.game_speed
	if disabled_timer > 0.0:
		disabled_timer = maxf(0.0, disabled_timer - dt)
		if disabled_timer <= 0.0:
			queue_redraw()
		return

	var stats := get_stats()
	var mode: String = stats.get("attack_mode", "projectile")
	var src_type := "rune" if tower_type == "tower" else "recipe"
	var src_key := rune_name if tower_type == "tower" else recipe_key

	if mode == "aura":
		_process_aura(dt, stats, src_type, src_key)
		return

	var atk_spd: float = float(stats.get("attack_speed", 0.0)) * (1.0 + cached_aura_bonus) * _get_hex_debuff()
	if MatchState.rage_buff_timer > 0.0:
		atk_spd *= 1.0 + GameData.RAGE_BASE_SPEED_BONUS + 0.10 * float(int(SaveManager.get_upgrade_bonuses().get("upgrade_rage", 0)))
	if atk_spd <= 0.0:
		return

	if dt <= 0.0:
		return
	cooldown -= dt
	var effs: Array = GameData.get_effects(stats)
	var prefer_air: bool = "anti_air" in effs
	var rng_px: float = float(stats.get("range", 1.5)) * GameData.CELL_SIZE
	var shot_count: int = maxi(1, int(stats.get("projectile_count", 1)))
	while cooldown <= 0.0:
		var targets := _find_targets(rng_px, shot_count, prefer_air)
		if targets.is_empty():
			cooldown = 0.0
			return
		AudioManager.play_attack(src_type, src_key)
		for tgt in targets:
			emit_signal("shoot_requested", global_position, tgt, float(stats.get("damage", 0)), src_type, src_key, stats.get("damage_school", "physical"), stats)
		cooldown += 1.0 / atk_spd


func _process_aura(dt: float, stats: Dictionary, src_type: String, src_key: String) -> void:
	var effs: Array = GameData.get_effects(stats)
	if "aura_speed" in effs and float(stats.get("damage", 0.0)) <= 0.0 and not ("aura_slow" in effs) and not ("poison" in effs):
		return
	var rng_px: float = float(stats.get("range", 1.5)) * GameData.CELL_SIZE
	var tick_dmg: float = float(stats.get("damage", 0.0)) * dt
	if src_key == "Иса":
		var frost := get_node_or_null("CombatAuraFrost")
		if frost == null and preload("res://scripts/ui/CombatVisuals.gd").effects_enabled:
			frost = preload("res://scripts/ui/CombatVisuals.gd").spawn_aura_frost(self, Vector2.ZERO, rng_px)
			if frost != null:
				frost.name = "CombatAuraFrost"
				frost.add_to_group("combat_fx_frost")
		if frost != null:
			frost.visible = preload("res://scripts/ui/CombatVisuals.gd").effects_enabled and MatchState.wave_in_progress and (is_hovered or is_selected or show_all_auras)
	var school: String = stats.get("damage_school", "magic")
	var w_cfg: Dictionary = GameData.WEATHER_EVENTS.get(str(MatchState.active_weather), {})
	var dot_mult: float = float(w_cfg.get("dot_aura_mult", 1.0))

	var pulse_freeze := false
	if "aura_pulse_freeze" in effs:
		cooldown -= dt
		if cooldown <= 0.0:
			pulse_freeze = true
			cooldown = float(stats.get("freeze_interval", 4.0))

	for node in get_tree().get_nodes_in_group("enemies"):
		var e := node as Enemy
		if e == null or not e.alive:
			continue
		if e.global_position.distance_to(global_position) <= rng_px + e.hit_radius:
			if "aura_slow" in effs:
				e.apply_aura_slow(float(stats.get("aura_slow_factor", 0.55)))
			if "mark" in effs:
				e.apply_mark(float(stats.get("mark_duration", 180)) / 60.0, float(stats.get("mark_damage_factor", 1.2)), float(stats.get("mark_resist_shred", 0.0)), bool(stats.get("mark_no_dodge", false)), float(stats.get("mark_death_explosion_pct", 0.0)))
			if "poison" in effs:
				e.apply_poison(float(stats.get("poison_dps", 10)) * dot_mult, float(stats.get("poison_duration", 180)) / 60.0, src_type, src_key, int(stats.get("poison_max_stacks", 1)), float(stats.get("poison_spread_range", 0.0)))
			if "burn" in effs:
				e.apply_burn(float(stats.get("burn_dps", 12)) * dot_mult, float(stats.get("burn_duration", 120)) / 60.0, src_type, src_key)
			if "antiheal" in effs:
				e.apply_antiheal(float(stats.get("antiheal_mult", 0.75)), 0.25)
			if pulse_freeze:
				e.apply_stun(float(stats.get("freeze_duration", 1.0)), float(stats.get("freeze_grace", 2.0)))
			if tick_dmg > 0.0:
				var dealt := e.take_damage(tick_dmg, school, "aura")
				if dealt > 0.0:
					emit_signal("aura_damage_dealt", e, dealt, src_type, src_key)


func _find_targets(rng_px: float, count: int = 1, prefer_air: bool = false) -> Array[Enemy]:
	var candidates: Array[Enemy] = []
	for node in get_tree().get_nodes_in_group("enemies"):
		var e := node as Enemy
		if e and e.alive and e.global_position.distance_to(global_position) <= rng_px + e.hit_radius:
			candidates.append(e)
	if candidates.is_empty():
		return []

	candidates.sort_custom(func(a: Enemy, b: Enemy) -> bool:
		if prefer_air:
			var a_fly := "flying" in a.abilities
			var b_fly := "flying" in b.abilities
			if a_fly != b_fly:
				return a_fly
		if target_mode == "Ближайший":
			return a.global_position.distance_to(global_position) < b.global_position.distance_to(global_position)
		elif target_mode == "Сильнейший":
			return a.hp > b.hp
		return a.checkpoint_index > b.checkpoint_index
	)
	return candidates.slice(0, mini(count, candidates.size()))
