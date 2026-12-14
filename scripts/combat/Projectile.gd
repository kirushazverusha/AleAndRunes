class_name Projectile
extends Node2D
const CombatVisualsAPI = preload("res://scripts/ui/CombatVisuals.gd")

signal hit_enemy(enemy: Enemy, damage: float, source_type: String, source_key: String)
signal critical_hit(enemy: Enemy, damage: float, source_type: String, source_key: String)
signal splash_triggered(pos: Vector2, radius_cells: float, damage: float, recipe_key: String, exclude: Enemy, school: String)
signal lightning_triggered(points: PackedVector2Array, color: Color)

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

	if "execute" in effs:
		var threshold: float = combat_stats.get("execute_threshold", 0.35)
		if target.hp <= target.max_hp * threshold:
			impact_dmg *= float(combat_stats.get("execute_multiplier", 2.0))

	var god_cfg: Dictionary = GameData.PATRON_GODS.get(MatchState.patron_god, {})
	var w_cfg: Dictionary = GameData.WEATHER_EVENTS.get(str(MatchState.active_weather), {})
	var global_crit: float = float(god_cfg.get("global_crit_bonus", 0.0)) + float(w_cfg.get("global_crit_bonus", 0.0))
	var crit_chance := extra_crit_chance + global_crit + (float(combat_stats.get("crit_chance", 0.10)) if "crit" in effs else 0.0)
	var confirmed_crit := false
	if crit_chance > 0.0 and randf() < crit_chance:
		confirmed_crit = true
		impact_dmg *= float(combat_stats.get("crit_mult", 2.0))


	var pierce: float = float(combat_stats.get("armor_pierce", 0.0)) if "armor_pierce" in effs else 0.0
	var dealt := target.take_damage(impact_dmg, damage_school, "projectile", pierce)
	if dealt <= 0.0:
		return
	if "fracture" in effs:
		target.apply_fracture(combat_stats)

	if source_key == "Уруз" and CombatVisualsAPI.effects_enabled:
		var burst := ImpactBurst.new()
		get_parent().add_child(burst)
		burst.setup(get_parent().to_local(target.global_position), projectile_color, confirmed_crit)
	AudioManager.play_impact(source_type, source_key)
	emit_signal("hit_enemy", target, dealt, source_type, source_key)
	if confirmed_crit:
		emit_signal("critical_hit", target, dealt, source_type, source_key)

	if "splash" in effs:
		emit_signal("splash_triggered", target.global_position, float(combat_stats.get("splash_radius", 1.5)), impact_dmg, source_key, target, damage_school)
	if "slow" in effs:
		target.apply_slow(float(combat_stats.get("slow_factor", 0.5)), float(combat_stats.get("slow_duration", 120)) / 60.0)
	if "poison" in effs:
		var dot_mult: float = float(w_cfg.get("dot_aura_mult", 1.0))
		target.apply_poison(float(combat_stats.get("poison_dps", 3)) * dot_mult, float(combat_stats.get("poison_duration", 300)) / 60.0, source_type, source_key)
	if "stun" in effs:
		if randf() < float(combat_stats.get("stun_chance", 1.0)):
			target.apply_stun(float(combat_stats.get("stun_duration", 60)) / 60.0)
	if "mark" in effs:
		target.apply_mark(float(combat_stats.get("mark_duration", 180)) / 60.0, float(combat_stats.get("mark_damage_factor", 1.2)))
	if "chain_lightning" in effs:
		_apply_chain_lightning(impact_dmg)

func _apply_chain_lightning(base_dmg: float) -> void:
	var max_jumps: int = int(combat_stats.get("chain_count", 3))
	var jump_range: float = float(combat_stats.get("chain_range", 1.8)) * GameData.CELL_SIZE
	var decay: float = float(combat_stats.get("chain_decay", 0.75))

	var hit_list: Array[Enemy] = [target]
	var prev := target
	var chain_dmg := base_dmg * decay
	var points := PackedVector2Array([target.global_position])

	for i in range(max_jumps):
		var nxt: Enemy = null
		var best_dist := jump_range
		for node in get_tree().get_nodes_in_group("enemies"):
			var e := node as Enemy
			if e == null or not e.alive or e in hit_list:
				continue
			var d := e.global_position.distance_to(prev.global_position)
			if d <= best_dist:
				best_dist = d
				nxt = e
		if nxt == null:
			break
		hit_list.append(nxt)
		var dealt := nxt.take_damage(chain_dmg, damage_school, "splash")
		if dealt > 0.0:
			points.append(nxt.global_position)
			emit_signal("hit_enemy", nxt, dealt, source_type, source_key)
		prev = nxt
		chain_dmg *= decay

	if points.size() >= 2:
		emit_signal("lightning_triggered", points, combat_stats.get("color", Color("#ffe678")))
