# ============================================================
#  TOWER_EFFECTS.PY — реестр эффектов рун и рецептов башен
#  Расположение: game/towers/tower_effects.py
# ============================================================

import math
from game.core.config import CELL


def _aura_slow(enemy, stats):
    enemy.apply_aura_slow(stats.get("aura_slow_factor", stats.get("slow_factor", 0.55)))


def _aura_damage(enemy, stats):
    enemy.burning_timer = 3


def _aura_mark(enemy, stats):
    enemy.apply_mark(stats.get("mark_duration", 180), stats.get("mark_damage_factor", 1.2))


# Единый реестр аур: ключ эффекта -> обработчик врага в радиусе
AURA_HANDLERS = {
    "aura_slow":   _aura_slow,
    "aura_damage": _aura_damage,
    "mark":        _aura_mark,
    "aura_speed":  None,  # пассивная аура ускорения союзников (считается в get_aura_bonus)
}


def process_aura_tick(tower_cx, tower_cy, source_type, source_key, source_cell,
                      stats, enemies, aura_damage_callback, game_speed):
    """Единый обработчик всех башен-аур (и рун, и рецептов).
    Возвращает True, если эффект ауры обработан."""
    effect = stats.get("effect")
    handler = AURA_HANDLERS.get(effect)
    if handler is None:
        return effect in AURA_HANDLERS

    radius_px = stats.get("range", 1.5) * CELL
    tick_dmg = (stats.get("damage", 0) / 60.0) * game_speed
    school = stats.get("damage_school", "magic")

    for e in enemies:
        if e.alive and math.hypot(e.x - tower_cx, e.y - tower_cy) <= radius_px:
            handler(e, stats)
            if tick_dmg > 0:
                dealt = e.take_damage(tick_dmg, school, delivery="aura")
                aura_damage_callback(dealt, source_type, source_key, e, source_cell)
                if e.hp <= 0:
                    e.alive = False
    return True


def on_projectile_hit(projectile, target, impact_damage, combat_stats, splash_callback):
    """Единая обработка попадания снаряда для рун и рецептов."""
    if not combat_stats:
        return

    raw_eff = combat_stats.get("effects") or combat_stats.get("effect")
    effects = list(raw_eff) if isinstance(raw_eff, (list, tuple, set)) else ([raw_eff] if raw_eff else [])
    source_cell = getattr(projectile, "source_cell", None)

    if "splash" in effects:
        splash_callback(
            target.x, target.y,
            combat_stats.get("splash_radius", 1.5),
            impact_damage,
            projectile.source_key,
            target,
            projectile.damage_school,
            source_cell,
        )
    if "slow" in effects:
        target.apply_slow(
            combat_stats.get("slow_factor", 0.5),
            combat_stats.get("slow_duration", 120),
        )
    if "poison" in effects:
        target.apply_poison(
            combat_stats.get("poison_dps", 3),
            combat_stats.get("poison_duration", 300),
            source_type=projectile.source_type,
            source_key=projectile.source_key,
            source_cell=source_cell,
        )
    if "stun" in effects:
        target.apply_stun(combat_stats.get("stun_duration", 60))
    if "mark" in effects:
        target.apply_mark(
            combat_stats.get("mark_duration", 180),
            combat_stats.get("mark_damage_factor", 1.2),
        )