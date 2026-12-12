# ============================================================
#  TOWER_EFFECTS.PY — реестр эффектов рун и рецептов башен
#  Расположение: game/towers/tower_effects.py
# ============================================================

import math
import random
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
def _aura_poison(enemy, stats, source_type=None, source_key=None, source_cell=None):
    enemy.apply_poison(
        stats.get("poison_dps", 10),
        stats.get("poison_duration", 180),
        source_type=source_type,
        source_key=source_key,
        source_cell=source_cell,
    )


def process_aura_tick(tower_cx, tower_cy, source_type, source_key, source_cell,
                      stats, enemies, aura_damage_callback, game_speed, effect_callback=None):
    """Единый обработчик всех башен-аур (и рун, и рецептов).
    Поддерживает как одиночный эффект, так и список эффектов."""
    raw_eff = stats.get("effects") or stats.get("effect")
    effects = list(raw_eff) if isinstance(raw_eff, (list, tuple, set)) else ([raw_eff] if raw_eff else [])
    if not effects:
        return False

    radius_px = stats.get("range", 1.5) * CELL
    tick_dmg = (stats.get("damage", 0) / 60.0) * game_speed
    school = stats.get("damage_school", "magic")

    for e in enemies:
        if e.alive and math.hypot(e.x - tower_cx, e.y - tower_cy) <= radius_px:
            for eff in effects:
                if eff == "poison":
                    _aura_poison(e, stats, source_type, source_key, source_cell)
                else:
                    handler = AURA_HANDLERS.get(eff)
                    if handler is not None:
                        was_marked = e.mark_timer > 0 if eff == "mark" else False
                        handler(e, stats)
                        if eff == "mark" and not was_marked and e.mark_timer > 0 and effect_callback:
                            effect_callback("mark")

            if tick_dmg > 0:
                dealt = e.take_damage(tick_dmg, school, delivery="aura")
                aura_damage_callback(dealt, source_type, source_key, e, source_cell)
                if e.hp <= 0:
                    e.alive = False
    return True
def _hit_splash(ctx):
    proj = ctx["projectile"]
    target = ctx["target"]
    stats = ctx["stats"]
    ctx["splash_callback"](
        target.x, target.y,
        stats.get("splash_radius", 1.5),
        ctx["impact_damage"],
        proj.source_key,
        target,
        proj.damage_school,
        ctx["source_cell"],
    )


def _hit_slow(ctx):
    stats = ctx["stats"]
    ctx["target"].apply_slow(
        stats.get("slow_factor", 0.5),
        stats.get("slow_duration", 120),
    )


def _hit_poison(ctx):
    proj = ctx["projectile"]
    stats = ctx["stats"]
    ctx["target"].apply_poison(
        stats.get("poison_dps", 3),
        stats.get("poison_duration", 300),
        source_type=proj.source_type,
        source_key=proj.source_key,
        source_cell=ctx["source_cell"],
    )

def _hit_stun(ctx):
    stats = ctx["stats"]
    chance = stats.get("stun_chance", 1.0)
    if chance >= 1.0 or random.random() < chance:
        ctx["target"].apply_stun(stats.get("stun_duration", 60))

def _hit_mark(ctx):
    stats = ctx["stats"]
    ctx["target"].apply_mark(
        stats.get("mark_duration", 180),
        stats.get("mark_damage_factor", 1.2),
    )


def _hit_chain_lightning(ctx):
    enemies = ctx["enemies"]
    if enemies is None:
        return
    proj = ctx["projectile"]
    target = ctx["target"]
    stats = ctx["stats"]
    damage_callback = ctx["damage_callback"]
    lightning_list = ctx["lightning_list"]
    source_cell = ctx["source_cell"]

    max_jumps = stats.get("chain_count", 3)
    jump_range_px = stats.get("chain_range", 1.8) * CELL
    decay = stats.get("chain_decay", 0.75)

    hit_set = {target}
    prev_target = target
    chain_dmg = ctx["impact_damage"] * decay
    points = [(target.x, target.y)]

    for _ in range(max_jumps):
        nxt = None
        best_d = jump_range_px
        for e in enemies:
            if not e.alive or e in hit_set:
                continue
            d = math.hypot(e.x - prev_target.x, e.y - prev_target.y)
            if d <= best_d:
                best_d = d
                nxt = e
        if nxt is None:
            break

        hit_set.add(nxt)
        chain_delivery = stats.get("chain_delivery", "splash")
        dealt = nxt.take_damage(chain_dmg, proj.damage_school, delivery=chain_delivery)
        if dealt > 0 and damage_callback is not None:
            damage_callback(dealt, proj.source_type, proj.source_key, nxt, source_cell)
        if nxt.hp <= 0:
            nxt.alive = False

        points.append((nxt.x, nxt.y))
        prev_target = nxt
        chain_dmg *= decay

    if lightning_list is not None and len(points) >= 2:
        lightning_list.append({
            "kind": "mjoelnir" if proj.source_key == "mjoelnir" else "chain",
            "points": points,
            "timer": 10,
            "color": getattr(proj, "color", (255, 230, 120)),
        })


# Единый реестр эффектов попадания снаряда: ключ эффекта -> обработчик(ctx)
PROJECTILE_HIT_HANDLERS = {
    "splash":          _hit_splash,
    "slow":            _hit_slow,
    "poison":          _hit_poison,
    "stun":            _hit_stun,
    "mark":            _hit_mark,
    "chain_lightning": _hit_chain_lightning,
}


def on_projectile_hit(projectile, target, impact_damage, combat_stats,
                      splash_callback, enemies=None, damage_callback=None, lightning_list=None):
    """Единая обработка попадания снаряда через реестр PROJECTILE_HIT_HANDLERS."""
    if not combat_stats:
        return

    raw_eff = combat_stats.get("effects") or combat_stats.get("effect")
    effects = list(raw_eff) if isinstance(raw_eff, (list, tuple, set)) else ([raw_eff] if raw_eff else [])
    if not effects:
        return

    ctx = {
        "projectile": projectile,
        "target": target,
        "impact_damage": impact_damage,
        "stats": combat_stats,
        "splash_callback": splash_callback,
        "enemies": enemies,
        "damage_callback": damage_callback,
        "lightning_list": lightning_list,
        "source_cell": getattr(projectile, "source_cell", None),
    }
    for eff in effects:
        handler = PROJECTILE_HIT_HANDLERS.get(eff)
        if handler is not None:
            handler(ctx)

