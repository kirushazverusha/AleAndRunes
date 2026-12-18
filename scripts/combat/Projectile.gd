class_name Projectile
extends Node2D
const CombatVisualsAPI = preload("res://scripts/ui/CombatVisuals.gd")

signal hit_enemy(enemy: Enemy, damage: float, source_type: String, source_key: String)
signal critical_hit(enemy: Enemy, damage: float, source_type: String, source_key: String)
signal splash_triggered(pos: Vector2, radius_cells: float, damage: float, recipe_key: String, exclude: Enemy, school: String)
signal lightning_triggered(points: PackedVector2Array, color: Color)
signal killed_enemy(enemy: Enemy)
signal fire_zone_requested(pos: Vector2, radius_cells: float, dps: float, duration_sec: float, src_type: String, src_key: String)

var target: Enemy
var damage: float = 10.0
var source_type: String = "rune"
var source_key: String = ""
var damage_school: String = "physical"
var combat_stats: Dictionary = {}
var extra_crit_chance: float = 0.0
var speed: float = 480.0
var projectile_color := Color("#ffe678")

@onready var sprite: Sprite2D = $Sprite2D

func setup(start_pos: Vector2, tgt: Enemy, dmg: float, src_type: String, src_key: String, school: String, stats: Dictionary) -> void:
	global_position = start_pos
	target = tgt
	damage = dmg
	source_type = src_type
	source_key = src_key
	damage_school = school
	combat_stats = stats
	if sprite:
		projectile_color = stats.get("color", Color.WHITE)
		sprite.visible = false
		queue_redraw()

func _draw() -> void:
	var glow := Color(projectile_color, 0.18)
	draw_circle(Vector2.ZERO, 9.0, glow)
	draw_colored_polygon(PackedVector2Array([Vector2(7, 0), Vector2(0, 4), Vector2(-7, 0), Vector2(0, -4)]), projectile_color)
	draw_line(Vector2(-9, 0), Vector2(-3, 0), Color(projectile_color, 0.65), 2.0)

func _process(delta: float) -> void:
	if not MatchState.wave_in_progress:
		queue_free()
		return
	if target == null or not is_instance_valid(target) or not target.alive:
		queue_free()
		return

	var to_target := target.global_position - global_position
	var dist := to_target.length()
	var step := speed * delta * MatchState.game_speed

	if dist <= step:
		_on_impact()
		queue_free()
		return

	if source_key == "Уруз" and CombatVisualsAPI.effects_enabled:
		var parent_at: Vector2 = get_parent().to_local(global_position)
		var parent_end: Vector2 = get_parent().to_local(global_position + to_target.normalized() * step)
		CombatVisualsAPI.spawn_projectile_trail(get_parent(), parent_at, parent_end, projectile_color)
	global_position += to_target.normalized() * step
	rotation = to_target.angle()

func _get_effects() -> Array:
	if combat_stats.has("effects"):
		return combat_stats["effects"]
	if combat_stats.has("effect"):
		var eff: Variant = combat_stats["effect"]
		return eff if eff is Array else [eff]
	return []
func _on_impact() -> void:
	var impact_dmg := damage
	var effs: Array = _get_effects()

	if "anti_air" in effs and "flying" in target.abilities:
		impact_dmg *= float(combat_stats.get("anti_air_mult", 1.8))

	if "execute" in effs:
		var threshold: float = combat_stats.get("execute_threshold", 0.35)
		if target.hp <= target.max_hp * threshold:
			impact_dmg *= float(combat_stats.get("execute_multiplier", 2.0))

	var god_cfg: Dictionary = GameData.PATRON_GODS.get(MatchState.patron_god, {})
	var w_cfg: Dictionary = GameData.WEATHER_EVENTS.get(str(MatchState.active_weather), {})
	var global_crit: float = float(god_cfg.get("global_crit_bonus", 0.0)) + float(w_cfg.get("global_crit_bonus", 0.0))
	var crit_chance := extra_crit_chance + global_crit + (float(combat_stats.get("crit_chance", 0.10)) if "crit" in effs else 0.0)
	if "high_hp_crit" in effs and target.hp >= target.max_hp * float(combat_stats.get("high_hp_threshold", 0.70)):
		crit_chance = 1.0
	var confirmed_crit := false
	if crit_chance > 0.0 and randf() < crit_chance:
		confirmed_crit = true
		impact_dmg *= float(combat_stats.get("crit_mult", 2.0))

	var pierce: float = float(combat_stats.get("armor_pierce", 0.0)) if "armor_pierce" in effs else 0.0
	var hp_before: float = target.hp
	var hit_pos: Vector2 = target.global_position
	var dealt := target.take_damage(impact_dmg, damage_school, "projectile", pierce)
	if dealt <= 0.0:
		return
	if "fracture" in effs:
		target.apply_fracture(combat_stats)

	if source_key == "Уруз" and CombatVisualsAPI.effects_enabled:
		var burst := ImpactBurst.new()
		get_parent().add_child(burst)
		burst.setup(get_parent().to_local(hit_pos), projectile_color, confirmed_crit)
	AudioManager.play_impact(source_type, source_key)
	emit_signal("hit_enemy", target, dealt, source_type, source_key)
	if confirmed_crit:
		emit_signal("critical_hit", target, dealt, source_type, source_key)

	if not target.alive:
		emit_signal("killed_enemy", target)
		if "overkill_pierce" in effs and impact_dmg > hp_before:
			var overflow: float = impact_dmg - hp_before
			var next_e := _find_nearest_enemy(hit_pos, 2.0 * GameData.CELL_SIZE, [target])
			if next_e != null:
				var ov_dealt := next_e.take_damage(overflow, damage_school, "projectile", pierce)
				if ov_dealt > 0.0:
					emit_signal("hit_enemy", next_e, ov_dealt, source_type, source_key)

	if "splash" in effs:
		emit_signal("splash_triggered", hit_pos, float(combat_stats.get("splash_radius", 1.5)), impact_dmg, source_key, target, damage_school)
	if "fire_zone" in effs:
		var dot_mult: float = float(w_cfg.get("dot_aura_mult", 1.0))
		emit_signal("fire_zone_requested", hit_pos, float(combat_stats.get("splash_radius", 1.8)), float(combat_stats.get("fire_zone_dps", 30.0)) * dot_mult, float(combat_stats.get("fire_zone_duration", 180)) / 60.0, source_type, source_key)
	if "slow" in effs:
		var air_only: bool = bool(combat_stats.get("air_only_slow", false))
		if not air_only or "flying" in target.abilities:
			target.apply_slow(float(combat_stats.get("slow_factor", 0.5)), float(combat_stats.get("slow_duration", 120)) / 60.0)
	if "poison" in effs:
		var dot_mult: float = float(w_cfg.get("dot_aura_mult", 1.0))
		target.apply_poison(
			float(combat_stats.get("poison_dps", 3)) * dot_mult,
			float(combat_stats.get("poison_duration", 300)) / 60.0,
			source_type,
			source_key,
			int(combat_stats.get("poison_max_stacks", 1)),
			float(combat_stats.get("poison_spread_range", 0.0))
		)
	if "burn" in effs:
		var dot_mult: float = float(w_cfg.get("dot_aura_mult", 1.0))
		target.apply_burn(float(combat_stats.get("burn_dps", 12)) * dot_mult, float(combat_stats.get("burn_duration", 180)) / 60.0, source_type, source_key)
	if "stun" in effs:
		if randf() < float(combat_stats.get("stun_chance", 1.0)):
			target.apply_stun(float(combat_stats.get("stun_duration", 60)) / 60.0)
	if "mark" in effs:
		target.apply_mark(
			float(combat_stats.get("mark_duration", 180)) / 60.0,
			float(combat_stats.get("mark_damage_factor", 1.2)),
			float(combat_stats.get("mark_resist_shred", 0.0)),
			bool(combat_stats.get("mark_no_dodge", false)),
			float(combat_stats.get("mark_death_explosion_pct", 0.0))
		)
	if "chain_lightning" in effs:
		_apply_chain_lightning(impact_dmg, effs)

func _find_nearest_enemy(origin: Vector2, max_dist: float, exclude_list: Array[Enemy]) -> Enemy:
	var best: Enemy = null
	var best_d := INF
	for node in get_tree().get_nodes_in_group("enemies"):
		var e := node as Enemy
		if e == null or not e.alive or e in exclude_list:
			continue
		var d := e.global_position.distance_to(origin)
		if d <= max_dist + e.hit_radius and d < best_d:
			best_d = d
			best = e
	return best


func _apply_chain_lightning(base_dmg: float, effs: Array) -> void:
	var max_jumps: int = int(combat_stats.get("chain_count", 3))
	var jump_range: float = float(combat_stats.get("chain_range", 1.8)) * GameData.CELL_SIZE
	var decay: float = float(combat_stats.get("chain_decay", 0.75))

	var hit_list: Array[Enemy] = [target]
	var prev := target
	var chain_dmg := base_dmg * decay
	var points := PackedVector2Array([target.global_position])

	for i in range(max_jumps):
		var nxt := _find_nearest_enemy(prev.global_position, jump_range, hit_list)
		if nxt == null:
			break
		hit_list.append(nxt)
		var dealt := nxt.take_damage(chain_dmg, damage_school, "splash")
		if dealt > 0.0:
			points.append(nxt.global_position)
			emit_signal("hit_enemy", nxt, dealt, source_type, source_key)
			if "chain_stun" in effs and randf() < float(combat_stats.get("stun_chance", 0.25)):
				nxt.apply_stun(float(combat_stats.get("stun_duration", 30)) / 60.0)
			if "mark" in effs:
				nxt.apply_mark(
					float(combat_stats.get("mark_duration", 180)) / 60.0,
					float(combat_stats.get("mark_damage_factor", 1.2)),
					float(combat_stats.get("mark_resist_shred", 0.0)),
					bool(combat_stats.get("mark_no_dodge", false)),
					float(combat_stats.get("mark_death_explosion_pct", 0.0))
				)
		prev = nxt
		chain_dmg *= decay

	if points.size() >= 2:
		emit_signal("lightning_triggered", points, combat_stats.get("color", Color("#ffe678")))
