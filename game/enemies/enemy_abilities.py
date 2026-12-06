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
    "nix_bond": {
        "heal_per_sec": 1.0,           # Никс: лечит всех Фоссегримов на 1 HP/сек
    },
    "lindworm_scales": {
        "base_magic_mult": 0.75,       # Линдворм: -25% маг. урона (HP >= 50%)
        "low_hp_threshold": 0.50,      # Порог смены фазы (50% HP)
        "low_hp_magic_mult": 0.50,     # -50% маг. урона (HP < 50%)
        "low_hp_splash_dodge": 0.25,   # 25% уклонение от сплэша (HP < 50%)
    },
}


# ------------------------------------------------------------
# 2. УНИВЕРСАЛЬНЫЕ ХУКИ
# ------------------------------------------------------------
def on_enemy_init(enemy, data):
    """Срабатывает при создании врага."""
    enemy.abilities = set(data.get("abilities", []))
    enemy.enraged = False
    enemy.death_abilities_done = False
    enemy.hex_attack_factor = data.get(
        "hex_attack_factor",
        ABILITY_SETTINGS["hex"]["default_attack_factor"]
    )

    # Таймеры для Хёгбуя (отсчёт 6 сек начинается сразу при появлении)
    enemy.shield_cd_timer = ABILITY_SETTINGS["periodic_shield"]["cooldown_frames"]
    enemy.shield_active_timer = 0.0

    # Флаг неуязвимости Никса (обновляется каждый кадр)
    enemy.nix_invulnerable = False

    if enemy.wave_number < ABILITY_SETTINGS["evasive"]["min_wave"]:
        enemy.abilities.discard("evasive")


def on_enemy_take_damage(enemy, amount, damage_school="physical", delivery="direct"):
    """Срабатывает перед получением урона с учётом школы и доставки."""
    if "periodic_shield" in enemy.abilities and getattr(enemy, "shield_active_timer", 0) > 0:
        return 0

    if "nix_bond" in enemy.abilities and getattr(enemy, "nix_invulnerable", False):
        return 0

    # Уклонение от снарядов (Волк и Эйнхерий)
    if delivery == "projectile":
        if "evasive" in enemy.abilities and random.random() < ABILITY_SETTINGS["evasive"]["dodge_chance"]:
            return 0
        if "projectile_dodge_25" in enemy.abilities and random.random() < ABILITY_SETTINGS["projectile_dodge_25"]["dodge_chance"]:
            return 0

    # Броня Тролля
    if "armor" in enemy.abilities and delivery != "poison":
        amount *= ABILITY_SETTINGS["armor"]["damage_multiplier"]

    # Варг: сопротивление физическому урону 25%
    if "phys_resist_25" in enemy.abilities and damage_school == "physical":
        amount *= ABILITY_SETTINGS["phys_resist_25"]["damage_multiplier"]

    # Линдворм: сопротивление магии + уклонение от сплэша при HP < 50%
    if "lindworm_scales" in enemy.abilities:
        cfg = ABILITY_SETTINGS["lindworm_scales"]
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
        regen_per_sec = enemy.max_hp * ABILITY_SETTINGS["regen"]["hp_percent_per_sec"]
        enemy.hp = min(enemy.max_hp, enemy.hp + (regen_per_sec / 60.0) * game_speed)

    # Хёгбуй: цикл 6 сек ожидания -> 1 сек иммунитета -> снова 6 сек ожидания
    if "periodic_shield" in enemy.abilities:
        cfg = ABILITY_SETTINGS["periodic_shield"]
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
            heal_tick = (ABILITY_SETTINGS["nix_bond"]["heal_per_sec"] / 60.0) * game_speed
            for f in fossegrims:
                if 0 < f.hp < f.max_hp:
                    f.hp = min(f.max_hp, f.hp + heal_tick)

    # Ярость берсерка
    speed_mult = 1.0
    if "enrage" in enemy.abilities:
        cfg = ABILITY_SETTINGS["enrage"]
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
        cfg = ABILITY_SETTINGS["split_rats"]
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
