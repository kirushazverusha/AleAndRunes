# ============================================================
#  COMBAT_HELPERS.PY — боевые расчёты, ауры, сплэш и погода
#  Расположение: game/core/combat_helpers.py
# ============================================================

import math
import random
from game.core.config import CELL, FIELD_X, FIELD_Y
from game.core.damage_stats import record_damage
from game.progression.pantheon import WEATHER_EVENTS
from game.towers.towers_setup import RECIPES, RUNE_COMBAT_PROPS
from game.towers.runes import get_recipe_cells
from game.towers.projectiles import find_target
from game.media.floating_text import FloatingText


def get_effective_tower_stats(state, data):
    """Current tower values, including temporary weather and health bonuses."""
    if data["type"] == "tower":
        stats = dict(state.rune_stats[data["rune"]][data.get("level", 1)])
        attack_mode = RUNE_COMBAT_PROPS[data["rune"]].get("attack_mode", "projectile")
    else:
        stats = dict(state.recipe_stats[data["recipe"]])
        attack_mode = stats.get("attack_mode", "projectile")
    weather = WEATHER_EVENTS.get(state.active_weather, {})
    stats["range"] = stats.get("range", 0) * weather.get("tower_range_mult", 1.0)
    missing_hp = max(0.0, 1.0 - state.tavern_hp / max(1, state.max_tavern_hp))
    damage_mult = 1.0 + state.desperation_damage_bonus * missing_hp
    if attack_mode != "aura" and data.get("target_mode") == "Сильнейший":
        damage_mult += state.strongest_target_bonus
    damage = stats.get("damage", 0) * damage_mult
    stats["damage"] = (damage * weather.get("dot_aura_mult", 1.0)
                       if attack_mode == "aura" else int(round(damage, 9)))
    return stats

def damage_callback(state, damage, source_type, source_key, target=None, source_cell=None, shown_damage=None,
                    hit_callback=None):
    """Единая точка учёта урона снарядов и периодического урона."""
    state.total_damage += damage
    record_damage(state, damage, source_type, source_key, source_cell, target)
    if hit_callback is not None:
        hit_callback(target, damage, "projectile")

    if target is not None:
        if source_type == "rune":
            color = (120, 220, 120) if source_key == "Эйваз" else \
                    (120, 180, 240) if source_key == "Иса" else (255, 255, 255)
        else:
            color = (255, 220, 100)
        val = int(shown_damage) if shown_damage is not None else max(1, int(round(damage)))
        state.floating_texts.append(FloatingText(target.x, target.y - 20, str(val), color))


def splash_callback(state, x, y, radius_cells, damage, recipe_key, exclude,
                    damage_school="physical", source_cell=None, hit_callback=None):
    """Сплэш-урон рецептов по площади."""
    radius_px = radius_cells * CELL
    recipe = RECIPES.get(recipe_key, {})
    state.splash_effects.append({
        "x": x,
        "y": y,
        "radius": radius_px,
        "timer": 12,
        "color": recipe.get("color", (255, 190, 90)),
    })
    for e in state.enemies:
        if not e.alive or e is exclude:
            continue
        if math.hypot(e.x - x, e.y - y) <= radius_px:
            dealt = e.take_damage(damage * 0.5, damage_school, delivery="splash")
            state.total_damage += dealt
            record_damage(state, dealt, "recipe", recipe_key, source_cell, e)
            if hit_callback is not None:
                hit_callback(e, dealt, "splash")
            if e.hp <= 0:
                e.alive = False


def aura_damage_callback(state, damage, source_type, source_key, target=None, source_cell=None):
    """Урон от аур стекается сюда."""
    if not isinstance(damage, (int, float)) or damage <= 0:
        return
    state.total_damage += damage
    record_damage(state, damage, source_type, source_key, source_cell, target)

    if target is not None and random.random() < 0.10:
        color = (120, 180, 240) if source_key == "Иса" else (255, 140, 60)
        shown_dmg = max(1, round(damage * 10))
        state.floating_texts.append(
            FloatingText(target.x, target.y - 20, str(shown_dmg), color)
        )


def get_available_recipes(cell, placed_runes, allowed_recipes=None):
    data = placed_runes.get(cell)
    if not data or data.get("type") not in ("tower", "recipe_tower"):
        return []
    return [
        rkey for rkey in RECIPES
        if (allowed_recipes is None or rkey in allowed_recipes)
        and get_recipe_cells(rkey, placed_runes, selected_cell=cell)
    ]


def pick_target(cx, cy, range_px, enemies, mode="Авто"):
    in_range = [e for e in enemies if e.alive and math.hypot(e.x - cx, e.y - cy) <= range_px]
    if not in_range:
        return None
    if mode == "Ближайший":
        return min(in_range, key=lambda e: math.hypot(e.x - cx, e.y - cy))
    if mode == "Сильнейший":
        return max(in_range, key=lambda e: getattr(e, "hp", 0))
    return find_target(cx, cy, range_px, in_range)


def get_aura_bonus(state, cell, placed_runes):
    data = placed_runes.get(cell)
    if not data or data.get("type") not in ("tower", "recipe_tower"):
        return 0.0
    if data.get("type") == "tower" and data.get("rune") == "Альгиз":
        return 0.0
    gx, gy = cell
    bonus = 0.0
    seen_levels = set()
    for (ogx, ogy), odata in placed_runes.items():
        if odata.get("type") != "tower" or odata["rune"] != "Альгиз":
            continue
        olvl = odata.get("level", 1)
        if olvl in seen_levels:
            continue
        ostats = get_effective_tower_stats(state, odata)
        if math.hypot(gx - ogx, gy - ogy) <= ostats.get("range", 0):
            seen_levels.add(olvl)
            bonus += ostats.get("aura_attack_speed", 0)
    return bonus * getattr(state, "aura_speed_multiplier", 1.0)


def process_weather_tick(state, gs):
    """Обрабатывает периодические эффекты погоды (например, удар молнии в Грозовой фронт)."""
    w_key = getattr(state, "active_weather", None)
    if not w_key:
        return
    w_cfg = WEATHER_EVENTS.get(w_key, {})
    interval = w_cfg.get("lightning_interval")
    if not interval:
        return

    state.weather_effect_timer -= gs
    if state.weather_effect_timer <= 0:
        state.weather_effect_timer = interval
        alive_enemies = [e for e in state.enemies if e.alive]
        if alive_enemies:
            target = random.choice(alive_enemies)
            dmg = w_cfg.get("lightning_damage", 45) + state.wave_number * 5
            dealt = target.take_damage(dmg, "magic", delivery="direct")
            if dealt > 0:
                state.total_damage += dealt
                state.floating_texts.append(
                    FloatingText(target.x, target.y - 24, f"⚡{int(dealt)}", (255, 235, 110))
                )
                state.lightning_effects.append({
                    "kind": "storm",
                    "points": [(target.x - 18, FIELD_Y), (target.x + 10, target.y - 60), (target.x, target.y)],
                    "timer": 14,
                    "color": (255, 235, 120),
                })
            if target.hp <= 0:
                target.alive = False
