class_name Enemy
extends Node2D

const EnemyFxAPI := preload("res://scripts/ui/EnemyFx.gd")
const HIT_DURATION := 0.13

signal died(enemy: Enemy)
signal reached_tavern(enemy: Enemy)
signal spawn_minion_requested(type_key: String, world_pos: Vector2, checkpoint_idx: int)
signal poison_damage_dealt(enemy: Enemy, dealt: float, source_type: String, source_key: String)

var type_key: String = ""
var enemy_name: String = ""
var wave_number: int = 1
var checkpoint_index: int = -1
var path_points: PackedVector2Array = PackedVector2Array()

var is_elite := false
var base_speed: float = 60.0
var speed: float = 60.0
var slow_resist: float = 0.0
var hp: float = 30.0
var max_hp: float = 30.0
var reward: int = 1
var abilities: Array[String] = []
var ability_params: Dictionary = {}
var alive: bool = true

var slow_timer: float = 0.0
var slow_factor: float = 1.0
var aura_slow_timer: float = 0.0
var aura_slow_factor: float = 1.0
var poison_timer: float = 0.0
var poison_dps: float = 0.0
var poison_stacks: int = 0
var poison_max_stacks: int = 1
var poison_spread_range: float = 0.0
var poison_source_type: String = ""
var poison_source_key: String = ""
var burn_timer: float = 0.0
var burn_dps: float = 0.0
var burn_source_type: String = ""
var burn_source_key: String = ""
var stun_timer: float = 0.0
var stun_immune_timer: float = 0.0
var stun_grace_after: float = 0.0
var mark_timer: float = 0.0
var mark_factor: float = 1.0
var mark_resist_shred: float = 0.0
var mark_no_dodge: bool = false
var mark_death_explosion_pct: float = 0.0
var antiheal_timer: float = 0.0
var antiheal_mult: float = 1.0
var fracture_stacks := 0
var fracture_timer := 0.0
var fracture_bonus := 0.0

var shield_cd: float = 6.0
var shield_active: float = 0.0
var nix_invulnerable: bool = false
var enraged: bool = false
var enrage_always_active: bool = false
var is_shadow_clone: bool = false
var event_resist_bonus: float = 0.0
var event_incoming_mult: float = 1.0

var animation_clock: float = 0.0
var animation_frame: int = 0
var animation_state: String = "idle"
var _hit_left := 0.0
var _hit_cooldown := 0.0
var _foot_y := 0.0
var _rest_scale := 1.0
var _idle_time := 0.0
var facing: float = 1.0
var fallback_visual := false
var fallback_radius := 18.0
var hit_radius := 18.0
var fallback_color := Color("#b45f78")
var boss_visual := false

@onready var sprite: Sprite2D = $Sprite2D
@onready var hp_bar: ProgressBar = $HpBar
@onready var hp_label: Label = $HpLabel

func setup(etype: String, wave_num: int, start_pos: Vector2, start_cp_idx: int = -1, wave_hp_factor := 1.0) -> void:
	type_key = etype
	wave_number = wave_num
	position = start_pos
	checkpoint_index = start_cp_idx

	var data: Dictionary = GameData.enemy_types.get(etype, {})
	ability_params = data.get("ability_params", {})
	shield_cd = float(get_ability_cfg("periodic_shield").get("cooldown_frames", 360.0)) / 60.0
	enemy_name = data.get("name", etype)
	reward = int(data.get("reward", 1))
	abilities.clear()
	for ab in data.get("abilities", []):
		abilities.append(str(ab))
	if wave_number < int(get_ability_cfg("evasive").get("min_wave", 4)):
		abilities.erase("evasive")

	var model := preload("res://scripts/battle/WavePowerModel.gd")
	var hp_scale := model.hp_scale(wave_number) * wave_hp_factor
	if NetworkManager.is_mp and NetworkManager.mp_mode == "coop":
		hp_scale *= 2.2
	var spd_scale := model.speed_scale(wave_number)
	max_hp = roundf(float(data.get("hp", 30)) * hp_scale)
	hp = max_hp
	base_speed = float(data.get("speed", 1.0)) * 60.0 * spd_scale
	speed = base_speed

	var diff_cfg: Dictionary = GameData.DIFFICULTY_MODES.get(MatchState.difficulty, {})
	var god_cfg: Dictionary = GameData.PATRON_GODS.get(MatchState.patron_god, {})
	var weather_cfg: Dictionary = GameData.WEATHER_EVENTS.get(str(MatchState.active_weather), {})
	max_hp = roundf(max_hp * float(weather_cfg.get("enemy_hp_mult", 1.0)))
	if not is_shadow_clone and weather_cfg.has("split_hp_mult"):
		max_hp = maxf(1.0, roundf(max_hp * float(weather_cfg["split_hp_mult"])))
	hp = max_hp
	event_resist_bonus = float(weather_cfg.get("enemy_resist_bonus", 0.0))

	if weather_cfg.has("berserk_chance") and randf() < float(weather_cfg["berserk_chance"]):
		if "enrage" in abilities:
			enrage_always_active = true
			enraged = true
		else:
			abilities.append("enrage")
			hp = maxf(1.0, roundf(max_hp * float(weather_cfg.get("berserk_hp_ratio", 0.4))))

	base_speed *= diff_cfg.get("enemy_speed_mult", 1.0) * god_cfg.get("enemy_speed_mult", 1.0) * weather_cfg.get("enemy_speed_mult", 1.0)
	var base_res: float = diff_cfg.get("slow_resist", 0.0)
	var slow_eff: float = god_cfg.get("slow_effectiveness", 1.0)
	slow_resist = clampf(1.0 - (1.0 - base_res) * slow_eff, 0.0, 0.95)


	if MatchState.spawn_mark_duration > 0:
		apply_mark(MatchState.spawn_mark_duration / 60.0, MatchState.spawn_mark_factor)

	_load_visual(etype)
	recalculate_path()
	_update_hp_ui()

func _load_visual(etype: String) -> void:
	animation_state = "idle"
	animation_frame = 0
	animation_clock = 0.0
	_hit_left = 0.0
	_hit_cooldown = 0.0
	_idle_time = 0.0
	sprite.position = Vector2.ZERO
	sprite.modulate = Color.WHITE
	sprite.texture_filter = CanvasItem.TEXTURE_FILTER_PARENT_NODE
	hp_bar.position.y = -42.0
	hp_label.position.y = -62.0
	sprite.visible = true
	fallback_visual = false
	sprite.texture = EnemyVisual.icon_for(etype)

	var cs: float = float(GameData.CELL_SIZE)
	var data: Dictionary = GameData.enemy_types.get(etype, {})
	var rad: float = float(data.get("radius", 14.0))
	var is_boss: bool = bool(data.get("is_boss", false))
	boss_visual = is_boss
	var rad_factor: float = clampf(rad / 14.0, 0.75, 1.50)
	var target_px: float = cs * (1.58 if is_boss else 1.08 * rad_factor)
	hit_radius = target_px * 0.34

	if sprite.texture != null:
		var tsize: Vector2 = sprite.texture.get_size()
		var max_side: float = maxf(1.0, maxf(tsize.x, tsize.y))
		var sc: float = target_px / max_side
		sprite.scale = Vector2(sc, sc)
		_rest_scale = sc
		_foot_y = 0.5 * tsize.y * sc
		hp_bar.position.y = -_foot_y - cs * 0.12
		hp_label.position.y = hp_bar.position.y - 20.0
		if EnemyVisual.has_animation_set(etype):
			sprite.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR
	else:
		fallback_visual = true
		sprite.visible = false
		fallback_radius = target_px * 0.34
		hp_bar.position.y = -fallback_radius - cs * 0.16
		hp_label.position.y = hp_bar.position.y - 20.0
		var col_arr: Array = data.get("color", [180, 90, 110])
		if col_arr.size() >= 3:
			fallback_color = Color(float(col_arr[0]) / 255.0, float(col_arr[1]) / 255.0, float(col_arr[2]) / 255.0)

func show_pose(state: String, frame: int = 0) -> void:
	if animation_state == state and animation_frame == frame:
		return
	if state == "hit":
		_hit_left = HIT_DURATION
	animation_state = state
	animation_frame = frame
	sprite.position.x = 0.0
	sprite.scale.y = _rest_scale
	var tex := EnemyVisual.texture_for(type_key, frame, state)
	if tex != null:
		sprite.texture = tex
		if EnemyVisual.has_animation_set(type_key):
			# Keep the feet on the same baseline even for the low fallen pose.
			sprite.position.y = _foot_y - tex.get_height() * sprite.scale.y * 0.5

func _animate_pose(delta: float) -> void:
	if not EnemyVisual.has_animation_set(type_key):
		return
	if animation_state == "idle":
		_idle_time += delta
		sprite.scale.y = _rest_scale * (1.0 + 0.022 * sin(_idle_time * 3.5))
		sprite.position.y = _foot_y - sprite.texture.get_height() * sprite.scale.y * 0.5
	elif animation_state == "hit":
		sprite.position.x = (1.0 if sprite.flip_h else -1.0) * 4.0 * sin(PI * _hit_left / HIT_DURATION)

func recalculate_path() -> void:
	var next_idx := checkpoint_index + 1
	if next_idx >= GameData.CHECKPOINTS.size():
		path_points = PackedVector2Array()
		return
	var cur_cell := Vector2i(
		clampi(int(position.x / GameData.CELL_SIZE), 0, GameData.GRID_COLS - 1),
		clampi(int(position.y / GameData.CELL_SIZE), 0, GameData.GRID_ROWS - 1)
	)
	var goal_cell := GameData.CHECKPOINTS[next_idx]
	path_points = Pathfinder.get_segment_points(cur_cell, goal_cell, MatchState.placed_runes, "flying" in abilities)
	if path_points.size() > 1:
		path_points.remove_at(0)

func get_ability_cfg(key: String) -> Dictionary:
	var cfg: Dictionary = GameData.ABILITY_SETTINGS.get(key, {}).duplicate(true)
	cfg.merge(ability_params.get(key, {}), true)
	return cfg
func _defended_damage(amount: float, school: String, delivery: String, armor_pierce: float) -> float:
	if not alive or amount <= 0.0:
		return 0.0
	if "periodic_shield" in abilities and shield_active > 0.0:
		return 0.0
	if ("nix_bond" in abilities or "aegir_tide" in abilities) and nix_invulnerable:
		return 0.0

	if delivery == "projectile":
		if "evasive" in abilities and randf() < float(get_ability_cfg("evasive").get("dodge_chance", 0.20)):
			return 0.0
		if "projectile_dodge_25" in abilities and randf() < float(get_ability_cfg("projectile_dodge_25").get("dodge_chance", 0.25)):
			return 0.0
	if "wooden_shield" in abilities and school == "physical" and delivery == "projectile":
		var shield_mult: float = float(get_ability_cfg("wooden_shield").get("damage_multiplier", 0.60))
		amount *= 1.0 - (1.0 - shield_mult) * (1.0 - clampf(armor_pierce, 0.0, 1.0))

	if "armor" in abilities and delivery != "poison":
		var reduction := (1.0 - float(get_ability_cfg("armor").get("damage_multiplier", 0.70))) * maxf(0.0, 1.0 - armor_pierce)
		amount *= (1.0 - reduction)
	if "flying" in abilities and delivery == "aura":
		amount *= float(get_ability_cfg("flying").get("aura_damage_multiplier", 0.50))
	if "phys_resist_25" in abilities and school == "physical":
		amount *= float(get_ability_cfg("phys_resist_25").get("damage_multiplier", 0.75))
	if "magic_resist_25" in abilities and school == "magic":
		amount *= float(get_ability_cfg("magic_resist_25").get("damage_multiplier", 0.75))
	if "lindworm_scales" in abilities:
		var scales := get_ability_cfg("lindworm_scales")
		var low_hp := (hp / maxf(1.0, max_hp)) < float(scales.get("low_hp_threshold", 0.50))
		if low_hp and delivery == "splash" and randf() < float(scales.get("low_hp_splash_dodge", 0.25)):
			return 0.0
		if school == "magic":
			amount *= float(scales.get("low_hp_magic_mult", 0.50) if low_hp else scales.get("base_magic_mult", 0.75))
	if school == "physical" and fracture_stacks > 0 and delivery != "poison":
		amount *= 1.0 + fracture_stacks * fracture_bonus
	return amount
func take_damage(amount: float, school: String = "physical", delivery: String = "direct", armor_pierce: float = 0.0) -> float:
	if not alive or amount <= 0.0:
		return 0.0
	amount = DamageResolver.resolve_total_damage(self, amount, school, delivery, armor_pierce)
	var dealt := minf(hp, maxf(0.0, amount))
	hp -= dealt
	_update_hp_ui()

	if dealt > 0.0 and hp > 0.0 and _hit_cooldown <= 0.0:
		# Continuous damage must leave time for a full stride.
		_hit_cooldown = HIT_DURATION + 0.52
		show_pose("hit")
		sprite.modulate = Color(1.6, 1.2, 1.2)
		var tw := create_tween()
		tw.tween_property(sprite, "modulate", Color.WHITE, 0.1)

	if hp <= 0.0:
		_die()
	return dealt

func apply_slow(factor: float, duration_sec: float) -> void:
	if "slow_immune" in abilities:
		return
	slow_factor = minf(slow_factor, factor)
	slow_timer = maxf(slow_timer, duration_sec)

func apply_aura_slow(factor: float) -> void:
	if "slow_immune" in abilities:
		return
	aura_slow_factor = minf(aura_slow_factor, factor)
	aura_slow_timer = 0.1

func apply_poison(dps: float, duration_sec: float, src_type: String, src_key: String, max_stacks: int = 1, spread_cells: float = 0.0) -> void:
	if dps >= poison_dps or poison_stacks <= 0:
		poison_source_type = src_type
		poison_source_key = src_key
	poison_max_stacks = maxi(poison_max_stacks, max_stacks)
	if poison_timer > 0.0 and poison_max_stacks > 1:
		poison_stacks = mini(poison_max_stacks, poison_stacks + 1)
		poison_dps = maxf(poison_dps, dps)
	else:
		poison_stacks = 1
		poison_dps = maxf(poison_dps, dps)
	poison_spread_range = maxf(poison_spread_range, spread_cells)
	poison_timer = maxf(poison_timer, duration_sec)

func apply_burn(dps: float, duration_sec: float, src_type: String, src_key: String) -> void:
	if dps >= burn_dps:
		burn_source_type = src_type
		burn_source_key = src_key
	burn_dps = maxf(burn_dps, dps)
	burn_timer = maxf(burn_timer, duration_sec)

func apply_stun(duration_sec: float, grace_sec: float = 0.0) -> void:
	if "stun_immune" in abilities or stun_immune_timer > 0.0:
		return
	if stun_timer <= 0.0:
		stun_grace_after = grace_sec
	stun_timer = maxf(stun_timer, duration_sec)

func apply_mark(duration_sec: float, factor: float = 1.2, resist_shred: float = 0.0, no_dodge: bool = false, death_blast_pct: float = 0.0) -> void:
	mark_timer = maxf(mark_timer, duration_sec)
	mark_factor = maxf(mark_factor, factor)
	mark_resist_shred = maxf(mark_resist_shred, resist_shred)
	mark_no_dodge = mark_no_dodge or no_dodge
	mark_death_explosion_pct = maxf(mark_death_explosion_pct, death_blast_pct)

func apply_antiheal(factor: float, duration_sec: float = 0.25) -> void:
	antiheal_mult = minf(antiheal_mult, clampf(factor, 0.0, 1.0))
	antiheal_timer = maxf(antiheal_timer, duration_sec)

func apply_fracture(stats: Dictionary) -> void:
	if not alive:
		return
	fracture_stacks = mini(fracture_stacks + 1, int(stats.fracture_limit))
	fracture_bonus = float(stats.fracture_bonus)
	fracture_timer = float(stats.fracture_duration) / 60.0

func _process(delta: float) -> void:
	if not alive:
		return
	_hit_left = maxf(0.0, _hit_left - delta)
	_hit_cooldown = maxf(0.0, _hit_cooldown - delta)
	if NetworkManager.is_coop_client():
		_animate_pose(delta)
		return
	var dt := delta * MatchState.game_speed
	if _hit_left > 0.0:
		show_pose("hit")
	elif not MatchState.wave_in_progress or stun_timer > 0.0 or path_points.is_empty():
		show_pose("idle")
	else:
		EnemyFxAPI.phase(self, dt)
	_animate_pose(delta)
	if not MatchState.wave_in_progress:
		return
	queue_redraw()

	if fracture_timer > 0.0:
		fracture_timer = maxf(0.0, fracture_timer - dt)
		if fracture_timer <= 0.0:
			fracture_stacks = 0
	if antiheal_timer > 0.0:
		antiheal_timer = maxf(0.0, antiheal_timer - dt)
		if antiheal_timer <= 0.0:
			antiheal_mult = 1.0
	else:
		antiheal_mult = 1.0

	if poison_timer > 0.0:
		# Do not apply a full tick after the status has expired during
		# this frame (important at higher game speeds).
		var active_poison_time := minf(dt, poison_timer)
		poison_timer = maxf(0.0, poison_timer - dt)
		var dealt := take_damage(poison_dps * float(maxi(1, poison_stacks)) * active_poison_time, "poison", "poison")
		if dealt > 0.0:
			emit_signal("poison_damage_dealt", self, dealt, poison_source_type, poison_source_key)
		if poison_timer <= 0.0:
			poison_dps = 0.0
			poison_stacks = 0
			poison_max_stacks = 1
			poison_spread_range = 0.0
			poison_source_type = ""
			poison_source_key = ""
		if not alive:
			return

	if burn_timer > 0.0:
		var active_burn_time := minf(dt, burn_timer)
		burn_timer = maxf(0.0, burn_timer - dt)
		var b_dealt := take_damage(burn_dps * active_burn_time, "magic", "direct")
		if b_dealt > 0.0:
			emit_signal("poison_damage_dealt", self, b_dealt, burn_source_type, burn_source_key)
		if burn_timer <= 0.0:
			burn_dps = 0.0
			burn_source_type = ""
			burn_source_key = ""
		if not alive:
			return

	if "regen" in abilities and hp < max_hp and antiheal_mult > 0.0:
		hp = minf(max_hp, hp + max_hp * float(get_ability_cfg("regen").get("hp_percent_per_sec", 0.01)) * antiheal_mult * dt)
		_update_hp_ui()

	if "periodic_shield" in abilities:
		if shield_active > 0.0:
			shield_active -= dt
			if shield_active <= 0.0:
				shield_cd = float(get_ability_cfg("periodic_shield").get("cooldown_frames", 360.0)) / 60.0
		else:
			shield_cd -= dt
			if shield_cd <= 0.0:
				shield_active = float(get_ability_cfg("periodic_shield").get("duration_frames", 60.0)) / 60.0

	if "nix_bond" in abilities or "aegir_tide" in abilities:
		var ward_list: Array = ["fossegrim"] if "nix_bond" in abilities else get_ability_cfg("aegir_tide").get("ward_types", ["nix", "fossegrim"])
		var found := false
		for node in get_tree().get_nodes_in_group("enemies"):
			var e := node as Enemy
			if e and e.alive and e.type_key in ward_list:
				found = true
				if "nix_bond" in abilities and e.hp < e.max_hp and e.antiheal_mult > 0.0:
					e.hp = minf(e.max_hp, e.hp + float(get_ability_cfg("nix_bond").get("heal_per_sec", 1.0)) * e.antiheal_mult * dt)
					e._update_hp_ui()
		nix_invulnerable = found

	if stun_immune_timer > 0.0:
		stun_immune_timer = maxf(0.0, stun_immune_timer - dt)

	var was_stunned := stun_timer > 0.0
	stun_timer = maxf(0.0, stun_timer - dt)
	if was_stunned and stun_timer <= 0.0 and stun_grace_after > 0.0:
		stun_immune_timer = stun_grace_after
		stun_grace_after = 0.0

	if mark_timer > 0.0:
		mark_timer = maxf(0.0, mark_timer - dt)
		if mark_timer <= 0.0:
			mark_factor = 1.0
			mark_resist_shred = 0.0
			mark_no_dodge = false
			mark_death_explosion_pct = 0.0


	if aura_slow_timer > 0.0:
		aura_slow_timer = maxf(0.0, aura_slow_timer - dt)
		if aura_slow_timer <= 0.0:
			aura_slow_factor = 1.0
	else:
		aura_slow_factor = 1.0

	if slow_timer > 0.0:
		slow_timer = maxf(0.0, slow_timer - dt)
		if slow_timer <= 0.0:
			slow_factor = 1.0
	else:
		slow_factor = 1.0

	var raw_slow := minf(slow_factor, aura_slow_factor)
	var final_slow := 1.0 - (1.0 - raw_slow) * (1.0 - slow_resist)
	if is_elite:
		final_slow = lerpf(final_slow, 1.0, GameData.WAVE_FEEDBACK.elite_slow_resistance)

	var enrage_mult := 1.0
	if "enrage" in abilities:
		var thresh: float = 1.01 if enrage_always_active else float(get_ability_cfg("enrage").get("hp_threshold", 0.30))
		if not enraged and (hp / maxf(1.0, max_hp)) < thresh:
			enraged = true
		if enraged:
			enrage_mult = float(get_ability_cfg("enrage").get("speed_multiplier", 1.75))
			if get_ability_cfg("enrage").get("slow_immune", false):
				final_slow = 1.0

	speed = base_speed * final_slow * enrage_mult
	if was_stunned:
		return

	if path_points.is_empty():
		if checkpoint_index >= GameData.CHECKPOINTS.size() - 1:
			alive = false
			emit_signal("reached_tavern", self)
			queue_free()
			return
		recalculate_path()
		return

	var target_pos := path_points[0]
	var to_target := target_pos - position
	var dist := to_target.length()
	var step := speed * dt

	if absf(to_target.x) > 0.5:
		facing = -1.0 if to_target.x < 0.0 else 1.0
		var faces_right := EnemyVisual.faces_right(type_key)
		sprite.flip_h = (to_target.x < 0.0) if faces_right else (to_target.x > 0.0)

	if dist <= step:
		position = target_pos
		path_points.remove_at(0)
		if path_points.is_empty():
			checkpoint_index += 1
			if checkpoint_index >= GameData.CHECKPOINTS.size() - 1:
				alive = false
				emit_signal("reached_tavern", self)
				queue_free()
				return
			recalculate_path()
	else:
		position += to_target.normalized() * step

func _update_hp_ui() -> void:
	if hp_bar:
		hp_bar.max_value = max_hp
		hp_bar.value = maxf(0.0, hp)
	if hp_label:
		hp_label.text = ("★ " if is_elite else "") + str(int(ceilf(maxf(0.0, hp))))
		if is_elite:
			hp_label.add_theme_color_override("font_color", Color("#ffcf66"))

func _die() -> void:
	if not alive:
		return
	alive = false
	if not NetworkManager.is_coop_client():
		MatchState.add_gold(int(GameData.enemy_types.get(type_key, {}).get("reward", 1)))
	if mark_timer > 0.0 and mark_death_explosion_pct > 0.0:
		var blast_dmg: float = max_hp * mark_death_explosion_pct
		var blast_rng: float = 1.6 * GameData.CELL_SIZE
		for node in get_tree().get_nodes_in_group("enemies"):
			var other := node as Enemy
			if other != null and other != self and other.alive and other.global_position.distance_to(global_position) <= blast_rng + other.hit_radius:
				var dealt := other.take_damage(blast_dmg, "magic", "splash")
				if dealt > 0.0:
					emit_signal("poison_damage_dealt", other, dealt, "recipe", "odin_eye_tower")
	if poison_timer > 0.0 and poison_spread_range > 0.0:
		var spread_px: float = poison_spread_range * GameData.CELL_SIZE
		for node in get_tree().get_nodes_in_group("enemies"):
			var other := node as Enemy
			if other != null and other != self and other.alive and other.global_position.distance_to(global_position) <= spread_px:
				other.apply_poison(poison_dps, poison_timer, poison_source_type, poison_source_key, poison_max_stacks, 0.0)
	AudioManager.play_sfx("death", 200, 0.6)

	var w_cfg: Dictionary = GameData.WEATHER_EVENTS.get(str(MatchState.active_weather), {})
	if not is_shadow_clone and w_cfg.has("split_copies"):
		var offsets := [Vector2(-10, -8), Vector2(10, -8), Vector2(0, 10)]
		var copies: int = int(w_cfg.get("split_copies", 3))
		for i in range(copies):
			emit_signal("spawn_minion_requested", type_key, position + offsets[i % offsets.size()], checkpoint_index)
	elif not is_shadow_clone and "split_rats" in abilities:
		var offsets := [Vector2(-8, -6), Vector2(8, -6), Vector2(0, 8)]
		var cfg := get_ability_cfg("split_rats")
		for i in range(int(cfg.get("count", 3))):
			emit_signal("spawn_minion_requested", str(cfg.get("spawn_type", "small_rat")), position + offsets[i % offsets.size()], checkpoint_index)

	emit_signal("died", self)
	hp_bar.hide()
	hp_label.hide()
	show_pose("dead")
	queue_redraw()
	var fade := create_tween().set_parallel(true)
	fade.tween_property(self, "modulate:a", 0.0, 0.4)
	fade.chain().tween_callback(queue_free)

func _draw() -> void:
	EnemyFxAPI.draw_ground(self, maxf(14.0, fallback_radius * 1.8))
	if not alive:
		return
	if fallback_visual:
		var body := Color(fallback_color, 0.95)
		draw_circle(Vector2(0, 0), fallback_radius, body)
		draw_circle(Vector2(-fallback_radius * 0.55, -fallback_radius * 0.65), fallback_radius * 0.42, body)
		draw_circle(Vector2(fallback_radius * 0.55, -fallback_radius * 0.65), fallback_radius * 0.42, body)
		draw_circle(Vector2(-fallback_radius * 0.32, -fallback_radius * 0.12), fallback_radius * 0.12, Color("#211b25"))
		draw_circle(Vector2(fallback_radius * 0.32, -fallback_radius * 0.12), fallback_radius * 0.12, Color("#211b25"))
		draw_line(Vector2(fallback_radius * 0.72, fallback_radius * 0.2), Vector2(fallback_radius * 1.35, fallback_radius * 0.05), body, 2.0)
	if preload("res://scripts/ui/CombatVisuals.gd").effects_enabled and (slow_timer > 0.0 or aura_slow_timer > 0.0):
		draw_arc(Vector2.ZERO, 27.0, 0.0, TAU, 32, Color(0.45, 0.75, 1.0, 0.65), 2.0)
	if shield_active > 0.0 or nix_invulnerable:
		draw_arc(Vector2.ZERO, 29.0, 0.0, TAU, 32, Color(0.35, 0.75, 1.0, 0.7), 2.0)
	if poison_timer > 0.0:
		draw_circle(Vector2(-12, -30), 4.0, Color("#68ba64"))
	if mark_timer > 0.0:
		draw_arc(Vector2.ZERO, 25.0, 0.0, TAU, 24, Color("#c579db"), 1.5)
	for i in range(fracture_stacks):
		var at := Vector2((i - (fracture_stacks - 1) * 0.5) * 6, -30)
		draw_line(at + Vector2(-1, 3), at + Vector2(1, -3), Color("#ffb35c"), 3)
	if stun_timer > 0.0:
		draw_circle(Vector2(12, -30), 4.0, Color("#ffe16e"))
