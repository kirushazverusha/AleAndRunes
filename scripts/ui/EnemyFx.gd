class_name EnemyFx
extends RefCounted

const BOSS_COLORS := {"aegir": Color("#4edfd4"), "dragon": Color("#ff733b"), "hel": Color("#c38dff")}

static func phase(enemy: Enemy, delta: float) -> void:
	if enemy == null:
		return
	enemy.animation_clock += delta
	if enemy.animation_state == "walk" and enemy.stun_timer <= 0.0:
		enemy.animation_frame = int(enemy.animation_clock * 8.0) % 4

static func draw_ground(enemy: Enemy, radius: float) -> void:
	if enemy == null:
		return
	# A deterministic ellipse keeps the shadow attached to the feet, not the sprite frame.
	enemy.draw_set_transform(Vector2(0, radius * 0.36), 0.0, Vector2(1.0, 0.34))
	enemy.draw_circle(Vector2.ZERO, radius, Color(0.01, 0.02, 0.03, 0.34))
	enemy.draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)
	if BOSS_COLORS.has(enemy.type_key) and CombatVisuals.effects_enabled:
		var pulse := 1.0 + sin(enemy.animation_clock * 3.0) * 0.06
		enemy.draw_arc(Vector2.ZERO, radius * 1.3 * pulse, 0.0, TAU, 32, Color(BOSS_COLORS[enemy.type_key], 0.42), 2.0)

