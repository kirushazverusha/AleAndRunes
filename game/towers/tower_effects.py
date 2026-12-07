# ============================================================
#  TOWER_EFFECTS.PY — реестр эффектов рун и рецептов башен
#  Расположение: game/towers/tower_effects.py
# ============================================================

import math
from game.core.config import CELL


def on_rune_aura_tick(tower_cx, tower_cy, rune_type, stats, enemies,
                      aura_damage_callback, game_speed):
    """
    Обрабатывает руны-ауры ("Иса", "Альгиз").
    Возвращает True, если руна является аурой и не должна стрелять снарядами.
    """
    if rune_type == "Альгиз":
        return True  # бонус скорости атаки союзников считается в get_aura_bonus

    if rune_type == "Иса":
        radius_px = stats.get("range", 1.5) * CELL
        slow_factor = stats.get("slow_factor", 0.8)
        tick_dmg = (stats.get("damage", 0) / 60.0) * game_speed

        for e in enemies:
            if e.alive and math.hypot(e.x - tower_cx, e.y - tower_cy) <= radius_px:
                e.apply_aura_slow(slow_factor)
                if tick_dmg > 0:
                    dealt = e.take_damage(tick_dmg, "magic", delivery="aura")
                    aura_damage_callback(dealt, "rune", "Иса", e)
                    if e.hp <= 0:
                        e.alive = False
        return True

    return False


def on_tower_aura_tick(tower_cx, tower_cy, recipe, source_key, enemies,
                       aura_damage_callback, game_speed):
    """
    Обрабатывает рецепты-ауры ("Фимбулвинтер", "Огненный щит").
    Возвращает True, если башня работает как аура.
    """
    if recipe.get("attack_mode") != "aura":
        return False

    effect = recipe.get("effect")
    radius_px = recipe["range"] * CELL
    tick_dmg = (recipe.get("damage", 0) / 60.0) * game_speed

    # --- Аура холода (Фимбулвинтер) ---
    if effect == "aura_slow":
        factor = recipe.get("aura_slow_factor", 0.55)
        for e in enemies:
            if e.alive and math.hypot(e.x - tower_cx, e.y - tower_cy) <= radius_px:
                e.apply_aura_slow(factor)
                if tick_dmg > 0:
                    dealt = e.take_damage(tick_dmg, "magic", delivery="aura")
                    aura_damage_callback(dealt, "recipe", source_key, e)
                    if e.hp <= 0:
                        e.alive = False
        return True

    # --- Огненная аура (Огненный щит) ---
    if effect == "aura_damage":
        for e in enemies:
            if e.alive and math.hypot(e.x - tower_cx, e.y - tower_cy) <= radius_px:
                dealt = e.take_damage(tick_dmg, "magic", delivery="aura")
                aura_damage_callback(dealt, "recipe", source_key, e)
                e.burning_timer = 3
                if e.hp <= 0:
                    e.alive = False
        return True

    # --- Аура рунической метки (Метка Норн) ---
    if effect == "mark":
        mark_dur = recipe.get("mark_duration", 180)
        mark_fac = recipe.get("mark_damage_factor", 1.2)
        for e in enemies:
            if e.alive and math.hypot(e.x - tower_cx, e.y - tower_cy) <= radius_px:
                e.apply_mark(mark_dur, mark_fac)
                if tick_dmg > 0:
                    dealt = e.take_damage(tick_dmg, "magic", delivery="aura")
                    aura_damage_callback(dealt, "recipe", source_key, e)
                    if e.hp <= 0:
                        e.alive = False
        return True

    return True



def on_projectile_hit(projectile, target, impact_damage, recipe, splash_callback):
    """Применяет эффекты рун и рецептов при попадании снаряда в цель.

    projectile — снаряд (знает источник и клетку-стрелка);
    target     — враг, в которого попали;
    recipe     — описание рецепта ({} для рунных снарядов);
    splash_callback — колбэк main.py для сплэш-урона.
    """
    # --- Руны: у снаряда руны свои свойства (замедление/яд), рецептов-эффектов нет ---
    if projectile.source_type == "rune":
        if projectile.slow_factor is not None:            # снаряд замедляет цель (если такой эффект у руны)
            target.apply_slow(projectile.slow_factor, projectile.slow_duration)
        if projectile.poison_dps is not None:             # снаряд травит цель (Яд Эйваза)
            target.apply_poison(
                projectile.poison_dps,
                projectile.poison_duration,
                source_type="rune",                       # источник — руна
                source_key=projectile.source_key,         # какая руна
                source_cell=getattr(projectile, "source_cell", None),  # с какой клетки (может не быть у старых снарядов)
            )
        return                                            # для рун остальное не применяется

    # --- Рецепты: эффекты читаем из описания рецепта ---
    if projectile.source_type == "recipe":
        # Эффекты могут быть списком, кортежем или одной строкой — нормализуем к списку
        raw_eff = recipe.get("effects") or recipe.get("effect")
        effects = list(raw_eff) if isinstance(raw_eff, (list, tuple, set)) else ([raw_eff] if raw_eff else [])

        if "splash" in effects:                           # сплэш: урон по площади вокруг точки попадания
            radius = recipe.get("splash_radius", 1.5)     # радиус в клетках
            splash_callback(
                target.x, target.y,                       # центр взрыва — место попадания
                radius, impact_damage,
                projectile.source_key, target,            # ключ рецепта и цель (не бить её дважды)
                projectile.damage_school,
                getattr(projectile, "source_cell", None), # НОВОЕ: клетка башни — для атрибуции урона
            )
        if "slow" in effects:                             # замедление от рецепта
            target.apply_slow(
                recipe.get("slow_factor", 0.5),
                recipe.get("slow_duration", 120)
            )
        if "poison" in effects:                           # яд от рецепта (Йормунганд)
            target.apply_poison(
                recipe.get("poison_dps", 9),
                recipe.get("poison_duration", 200),
                source_type="recipe",
                source_key=projectile.source_key,
                source_cell=getattr(projectile, "source_cell", None),
            )
        if "stun" in effects:                             # оглушение (Мьёльнир)
            target.apply_stun(recipe.get("stun_duration", 60))
        if "mark" in effects:                             # метка (Метка Норн)
            target.apply_mark(
                recipe.get("mark_duration", 180),
                recipe.get("mark_damage_factor", 1.2),
            )

