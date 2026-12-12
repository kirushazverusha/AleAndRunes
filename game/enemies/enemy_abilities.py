# ============================================================
#  ENEMY_ABILITIES.PY — единый центр управления способностями
#  Новые способности добавляются ТОЛЬКО в этот файл и в JSON!
# ============================================================

import math
import random
from game.core.config import CELL

# ------------------------------------------------------------
# 1. НАСТРОЙКИ БАЛАНСА АБИЛОК (правьте цифры здесь)
# ------------------------------------------------------------
ABILITY_SETTINGS = {
    "wooden_shield": {
        "damage_multiplier": 0.60,
    },
    "enrage": {
        "hp_threshold": 0.30,          # Порог здоровья (< 30% HP)
        "speed_multiplier": 1.75,      # Ускорение (+75% к скорости)
        "slow_immune": False,
    },
    "hex": {
        "range_cells": 2.0,
        "default_attack_factor": 0.7,
    },
    "regen": {
        "hp_percent_per_sec": 0.01,    # 1% от макс. HP в секунду
    },
    "split_rats": {
        "spawn_type": "small_rat",
        "count": 3,
    },
    "armor": {
        "damage_multiplier": 0.70,
    },
    "evasive": {
        "dodge_chance": 0.20,
        "min_wave": 4,
    },
    # --- Новые способности ---
    "poison_resist": {
        "damage_multiplier": 0.50,     # Аптерганг: получает 50% урона от яда
    },
    "periodic_shield": {
        "cooldown_frames": 360.0,      # Хёгбуй: 6 сек (6 * 60 кадров)
        "duration_frames": 60.0,       # Длительность иммунитета: 1 сек (60 кадров)
    },
    "projectile_dodge_25": {
        "dodge_chance": 0.25,          # Эйнхерий: 25% уклонение от снарядов
    },
    "phys_resist_25": {
        "damage_multiplier": 0.75,     # Варг: сопротивление физ. урону 25%
    },
    "magic_resist_25": {
        "damage_multiplier": 0.75,     # Сопротивление маг. урону 25%
    },
    "flying": {
        "aura_damage_multiplier": 0.50, # Летающие: -50% урона от аур
    },
    "nix_bond": {
        "heal_per_sec": 1.0,           # Никс: лечит всех Фоссегримов на 1 HP/сек
    },
    "aegir_tide": {
        "ward_types": ("nix", "fossegrim"),
    },
    "lindworm_scales": {
        "base_magic_mult": 0.75,       # Линдворм: -25% маг. урона (HP >= 50%)
        "low_hp_threshold": 0.50,      # Порог смены фазы (50% HP)
        "low_hp_magic_mult": 0.50,     # -50% маг. урона (HP < 50%)
        "low_hp_splash_dodge": 0.25,   # 25% уклонение от сплэша (HP < 50%)
    },
}

# Единый реестр описаний способностей (подставляет цифры прямо из настроек баланса)
ABILITY_DESCRIPTIONS = {
    "wooden_shield":        lambda c: f"Деревянный щит: -{round((1 - c.get('damage_multiplier', 0.6)) * 100)}% физического урона от снарядов. Пробитие брони ослабляет щит; магия, яд, ауры и урон по площади обходят его",
    "slow_immune":         lambda c: "Иммунитет к замедлению",
    "stun_immune":         lambda c: "Иммунитет к оглушению",
    "regen":               lambda c: f"Регенерация {c.get('hp_percent_per_sec', 0.01) * 100:g}% макс. HP/сек",
    "split_rats":          lambda c: f"При смерти призывает {c.get('count', 3)} малых крыс",
    "fast":                lambda c: "Высокая скорость передвижения",
    "evasive":             lambda c: f"{int(c.get('dodge_chance', 0.2) * 100)}% уклонение от снарядов (с {c.get('min_wave', 4)} волны)",
    "tank":                lambda c: "Повышенный запас здоровья",
    "armor":               lambda c: f"Броня: -{int((1 - c.get('damage_multiplier', 0.7)) * 100)}% входящего урона (кроме яда)",
    "boss":                lambda c: "Босс волны",
    "enrage":              lambda c: f"Ярость: +{int((c.get('speed_multiplier', 1.75) - 1) * 100)}% скорости при HP < {int(c.get('hp_threshold', 0.3) * 100)}%",
    "hex":                 lambda c: f"Проклятие: -{int((1 - c.get('default_attack_factor', 0.7)) * 100)}% скорости атаки башен в радиусе {c.get('range_cells', 2.0):g} кл.",
    "poison_resist":       lambda c: f"Сопротивление яду: -{int((1 - c.get('damage_multiplier', 0.5)) * 100)}% урона от яда",
    "periodic_shield":     lambda c: f"Каждые {c.get('cooldown_frames', 360) / 60:g} сек получает щит неуязвимости на {c.get('duration_frames', 60) / 60:g} сек",
    "projectile_dodge_25": lambda c: f"{int(c.get('dodge_chance', 0.25) * 100)}% уклонение от снарядов",
    "phys_resist_25":      lambda c: f"Сопротивление физ. урону {int((1 - c.get('damage_multiplier', 0.75)) * 100)}%",
    "magic_resist_25":     lambda c: f"Сопротивление маг. урону {int((1 - c.get('damage_multiplier', 0.75)) * 100)}%",
    "flying":              lambda c: f"Полёт: игнорирует стены и башни на пути, -{int((1 - c.get('aura_damage_multiplier', 0.5)) * 100)}% урона от аур",
    "nix_bond":            lambda c: f"Неуязвим, пока жив Фоссегрим; лечит его на {c.get('heal_per_sec', 1.0):g} HP/сек",
    "aegir_tide":          lambda c: "Владыка пучины: неуязвим, пока жив хотя бы один Никс или Фоссегрим",
    "lindworm_scales":     lambda c: (
        f"Чешуя: -{int((1 - c.get('base_magic_mult', 0.75)) * 100)}% маг. урона "
        f"(-{int((1 - c.get('low_hp_magic_mult', 0.5)) * 100)}% и {int(c.get('low_hp_splash_dodge', 0.25) * 100)}% уклон от сплэша при HP < {int(c.get('low_hp_threshold', 0.5) * 100)}%)"
    ),
}


def get_ability_description(ability_key, enemy_data=None):
    """Возвращает готовое описание способности с учётом параметров врага в enemies.json."""
    if enemy_data:
        custom = enemy_data.get("ability_descriptions", {}).get(ability_key)
        if custom:
            return custom
    cfg = dict(ABILITY_SETTINGS.get(ability_key, {}))
    if enemy_data:
        cfg.update(enemy_data.get("ability_params", {}).get(ability_key, {}))
    formatter = ABILITY_DESCRIPTIONS.get(ability_key)
    return formatter(cfg) if formatter else ability_key

def get_ability_cfg(enemy, ability_key):
    """Возвращает настройки способности с учётом переопределений в enemies.json."""
    base = ABILITY_SETTINGS.get(ability_key, {})
    overrides = getattr(enemy, "ability_params", {}).get(ability_key)
    if not overrides:
        return base
    merged = dict(base)
    merged.update(overrides)
    return merged


# ------------------------------------------------------------
# 2. УНИВЕРСАЛЬНЫЕ ХУКИ
# ------------------------------------------------------------
def on_enemy_init(enemy, data):
    """Срабатывает при создании врага."""
    enemy.abilities = set(data.get("abilities", []))
    enemy.ability_params = data.get("ability_params", {})
    enemy.enraged = False
    enemy.death_abilities_done = False
    enemy.hex_attack_factor = data.get(
        "hex_attack_factor",
        get_ability_cfg(enemy, "hex").get("default_attack_factor", 0.7)
    )

    shield_cfg = get_ability_cfg(enemy, "periodic_shield")
    enemy.shield_cd_timer = shield_cfg.get("cooldown_frames", 360.0)
    enemy.shield_active_timer = 0.0
    enemy.nix_invulnerable = False

    evasive_cfg = get_ability_cfg(enemy, "evasive")
    if enemy.wave_number < evasive_cfg.get("min_wave", 4):
        enemy.abilities.discard("evasive")

def on_enemy_take_damage(enemy, amount, damage_school="physical", delivery="direct", armor_pierce=0.0):
    """Срабатывает перед получением урона с учётом школы и доставки."""
    if "periodic_shield" in enemy.abilities and getattr(enemy, "shield_active_timer", 0) > 0:
        return 0

    if "nix_bond" in enemy.abilities and getattr(enemy, "nix_invulnerable", False):
        return 0

    if "aegir_tide" in enemy.abilities and getattr(enemy, "nix_invulnerable", False):
        return 0

    # Уклонение от снарядов (Волк и Эйнхерий)
    if delivery == "projectile":
        if "evasive" in enemy.abilities and random.random() < get_ability_cfg(enemy, "evasive")["dodge_chance"]:
            return 0
        if "projectile_dodge_25" in enemy.abilities and random.random() < get_ability_cfg(enemy, "projectile_dodge_25")["dodge_chance"]:
            return 0

    # Щит скелета защищает только от физической части снарядов.
    # Гибридный урон уже разделён на школы в Enemy.take_damage.
    if "wooden_shield" in enemy.abilities and damage_school == "physical" and delivery == "projectile":
        base_mult = get_ability_cfg(enemy, "wooden_shield")["damage_multiplier"]
        pierce = max(0.0, min(1.0, armor_pierce))
        amount *= 1.0 - (1.0 - base_mult) * (1.0 - pierce)

    # Броня Тролля (с учётом возможного пробития брони)
    if "armor" in enemy.abilities and delivery != "poison":
        base_mult = get_ability_cfg(enemy, "armor")["damage_multiplier"]
        reduction = (1.0 - base_mult) * max(0.0, 1.0 - armor_pierce)
        amount *= (1.0 - reduction)


    # Летающие: -50% урона от аур
    if "flying" in enemy.abilities and delivery == "aura":
        amount *= get_ability_cfg(enemy, "flying")["aura_damage_multiplier"]

    # Варг: сопротивление физическому урону 25%
    if "phys_resist_25" in enemy.abilities and damage_school == "physical":
        amount *= get_ability_cfg(enemy, "phys_resist_25")["damage_multiplier"]

    # Сопротивление магическому урону 25%
    if "magic_resist_25" in enemy.abilities and damage_school == "magic":
        amount *= get_ability_cfg(enemy, "magic_resist_25")["damage_multiplier"]

    # Линдворм: сопротивление магии + уклонение от сплэша при HP < 50%
    if "lindworm_scales" in enemy.abilities:
        cfg = get_ability_cfg(enemy, "lindworm_scales")
        is_low_hp = enemy.max_hp > 0 and (enemy.hp / enemy.max_hp) < cfg["low_hp_threshold"]

        if is_low_hp and delivery == "splash":
            if random.random() < cfg["low_hp_splash_dodge"]:
                return 0

        if damage_school == "magic":
            mult = cfg["low_hp_magic_mult"] if is_low_hp else cfg["base_magic_mult"]
            amount *= mult

    return amount



def on_enemy_apply_effect(enemy, effect_type, duration):
    """Срабатывает перед наложением эффекта (stun, slow, poison)."""
    if effect_type == "stun" and "stun_immune" in enemy.abilities:
        return 0
    if effect_type == "slow" and "slow_immune" in enemy.abilities:
        return 0
    return duration


def on_enemy_update(enemy, final_slow_factor, game_speed, context):
    """Срабатывает каждый кадр. Возвращает итоговый множитель скорости врага."""
    enemies_list = context.get("enemies", [])

    # Иммунитет к замедлению
    if "slow_immune" in enemy.abilities:
        final_slow_factor = 1.0

    # Регенерация здоровья (Йотун)
    if "regen" in enemy.abilities and 0 < enemy.hp < enemy.max_hp:
        regen_per_sec = enemy.max_hp * get_ability_cfg(enemy, "regen")["hp_percent_per_sec"]
        enemy.hp = min(enemy.max_hp, enemy.hp + (regen_per_sec / 60.0) * game_speed)

    # Хёгбуй: цикл 6 сек ожидания -> 1 сек иммунитета -> снова 6 сек ожидания
    if "periodic_shield" in enemy.abilities:
        cfg = get_ability_cfg(enemy, "periodic_shield")
        if enemy.shield_active_timer > 0:
            enemy.shield_active_timer -= game_speed
            if enemy.shield_active_timer <= 0:
                enemy.shield_active_timer = 0.0
                enemy.shield_cd_timer = cfg["cooldown_frames"]
        else:
            enemy.shield_cd_timer -= game_speed
            if enemy.shield_cd_timer <= 0:
                enemy.shield_active_timer = cfg["duration_frames"]

    # Никс: проверка живых Фоссегримов + лечение на 1 HP/сек
    if "nix_bond" in enemy.abilities:
        fossegrims = [
            e for e in enemies_list
            if e.alive and getattr(e, "type_key", "") == "fossegrim"
        ]
        enemy.nix_invulnerable = len(fossegrims) > 0
        if fossegrims:
            heal_tick = (get_ability_cfg(enemy, "nix_bond")["heal_per_sec"] / 60.0) * game_speed
            for f in fossegrims:
                if 0 < f.hp < f.max_hp:
                    f.hp = min(f.max_hp, f.hp + heal_tick)

    # Эгир: неуязвим, пока жив хотя бы один Никс или Фоссегрим
    if "aegir_tide" in enemy.abilities:
        ward_types = set(get_ability_cfg(enemy, "aegir_tide").get("ward_types", ("nix", "fossegrim")))
        has_wards = any(
            e.alive and getattr(e, "type_key", "") in ward_types
            for e in enemies_list
        )
        enemy.nix_invulnerable = has_wards

    # Ярость берсерка
    speed_mult = 1.0
    if "enrage" in enemy.abilities:
        cfg = get_ability_cfg(enemy, "enrage")
        if not enemy.enraged and enemy.hp > 0:
            if (enemy.hp / enemy.max_hp) < cfg["hp_threshold"]:
                enemy.enraged = True
        if enemy.enraged:
            speed_mult *= cfg["speed_multiplier"]
            if cfg.get("slow_immune", False):
                final_slow_factor = 1.0

    return final_slow_factor * speed_mult


def on_enemy_death(enemy, spawn_minion=None):
    """Срабатывает один раз в момент гибели врага."""
    if getattr(enemy, "death_abilities_done", False):
        return
    enemy.death_abilities_done = True

    if "split_rats" in enemy.abilities and spawn_minion is not None:
        cfg = get_ability_cfg(enemy, "split_rats")
        offsets = [(-8, -6), (8, -6), (0, 8)]

        for i in range(cfg["count"]):
            ox, oy = offsets[i % len(offsets)]
            spawn_minion(
                cfg["spawn_type"],
                enemy.x + ox,
                enemy.y + oy,
                enemy.checkpoint_index,
            )


def get_tower_debuff_factor(tower_cx, tower_cy, enemies):
    """Влияние вражеских аур на скорость атаки башни."""
    hex_radius_px = ABILITY_SETTINGS["hex"]["range_cells"] * CELL
    factor = 1.0

    for e in enemies:
        if e.alive and "hex" in getattr(e, "abilities", set()):
            if math.hypot(e.x - tower_cx, e.y - tower_cy) <= hex_radius_px:
                factor = min(factor, getattr(e, "hex_attack_factor", 0.7))

    return factor
