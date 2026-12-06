# ============================================================
#  TOWER_EFFECTS.PY — реестр эффектов рун и рецептов башен
#  Новые механики башен добавляются ТОЛЬКО в этот файл!
# ============================================================

import math
from game.core.config import CELL


def on_tower_aura_tick(tower_cx, tower_cy, recipe, source_key, enemies,
                       aura_damage_callback, game_speed):
    """
    Обрабатывает пассивные ауры башен каждый кадр.
    Возвращает True, если башня является чисто аурой и не должна стрелять снарядами.
    """
    effect = recipe.get("effect")
    radius_px = recipe["range"] * CELL

    # --- Аура холода (Фимбулвинтер) ---
    if effect == "aura_slow":
        factor = recipe.get("aura_slow_factor", 0.7)
        for e in enemies:
            if e.alive and math.hypot(e.x - tower_cx, e.y - tower_cy) <= radius_px:
                e.apply_aura_slow(factor)
        return False  # башня также продолжает стрелять

    # --- Огненная аура (Огненный щит) ---
    if effect == "aura_damage":
        tick = recipe["damage"] / 60.0 * game_speed
        for e in enemies:
            if e.alive and math.hypot(e.x - tower_cx, e.y - tower_cy) <= radius_px:
                dealt = e.take_damage(tick, "aura")
                aura_damage_callback(dealt, "recipe", source_key, e)
                e.burning_timer = 3
                if e.hp <= 0:
                    e.alive = False
        return True   # башня не стреляет снарядами

    return False


def on_tower_instant_attack(tower_cx, tower_cy, target, damage, source_type,
                            source_key, recipe_stats, enemies,
                            damage_callback, lightning_effects):
    """
    Обрабатывает мгновенные атаки (без полёта снаряда, например Мьёльнир).
    Возвращает True, если атака выполнена мгновенно.
    """
    if source_type != "recipe":
        return False

    stats_r = recipe_stats.get(source_key, {})
    if stats_r.get("effect") != "chain_lightning":
        return False

    falloff = stats_r.get("chain_falloff", [1.0, 0.6, 0.3])
    chain_range_px = stats_r.get("chain_range", 1.8) * CELL
    points = [(tower_cx, tower_cy), (int(target.x), int(target.y))]

    def _hit(enemy, dmg_amount):
        dealt = enemy.take_damage(dmg_amount, "recipe")
        damage_callback(dealt, "recipe", source_key, enemy)
        if enemy.hp <= 0:
            enemy.alive = False

    _hit(target, damage)

    used = [target]
    current = target
    for i in range(1, len(falloff)):
        next_target = None
        next_dist = chain_range_px
        for e in enemies:
            if not e.alive or e in used:
                continue
            d = math.hypot(e.x - current.x, e.y - current.y)
            if d < next_dist:
                next_target = e
                next_dist = d
        if next_target is None:
            break
        _hit(next_target, damage * falloff[i])
        points.append((int(next_target.x), int(next_target.y)))
        used.append(next_target)
        current = next_target

    if lightning_effects is not None:
        lightning_effects.append({
            "points": points,
            "timer": 12,
            "color": (255, 224, 96),
        })
    return True


def on_projectile_hit(projectile, target, impact_damage, recipe, splash_callback):
    """Применяет эффекты рун и рецептов при попадании снаряда в цель."""
    # Эффекты обычных рун
    if projectile.source_type == "rune":
        if projectile.slow_factor is not None:
            target.apply_slow(projectile.slow_factor, projectile.slow_duration)
        if projectile.poison_dps is not None:
            target.apply_poison(
                projectile.poison_dps,
                projectile.poison_duration,
                source_type="rune",
                source_key=projectile.source_key,
            )
        return

    # Эффекты рецептов
    if projectile.source_type == "recipe":
        effect = recipe.get("effect")

        if effect == "splash":
            radius = recipe.get("splash_radius", 1.5)
            splash_callback(
                target.x, target.y,
                radius, impact_damage,
                projectile.source_key, target
            )
        elif effect == "slow":
            target.apply_slow(
                recipe.get("slow_factor", 0.5),
                recipe.get("slow_duration", 120)
            )
        elif effect == "aura_slow":
            target.apply_projectile_slow(
                recipe.get("projectile_slow_factor", 0.6),
                recipe.get("projectile_slow_duration", 90)
            )
        elif effect == "poison":
            target.apply_poison(
                recipe.get("poison_dps", 9),
                recipe.get("poison_duration", 200),
                source_type="recipe",
                source_key=projectile.source_key,
            )
        elif effect == "stun":
            target.apply_stun(recipe.get("stun_duration", 60))
        elif effect == "mark":
            target.apply_mark(
                recipe.get("mark_duration", 180),
                recipe.get("mark_damage_factor", 1.2),
            )
