# ============================================================
#  ENEMY_ABILITIES.PY — единый центр управления способностями
#  Новые способности добавляются ТОЛЬКО в этот файл и в JSON!
# ============================================================

import math
import random
from game.config import CELL

# ------------------------------------------------------------
# 1. НАСТРОЙКИ БАЛАНСА АБИЛОК (правьте цифры здесь)
# ------------------------------------------------------------
ABILITY_SETTINGS = {
    "enrage": {
        "hp_threshold": 0.30,          # Порог здоровья (0.30 = меньше 30% HP)
        "speed_multiplier": 1.75,      # Ускорение (+75% к скорости)
        "slow_immune": False,          # True = в ярости не замедляется льдом
    },
    "hex": {
        "range_cells": 2.0,            # Радиус проклятия в клетках
        "default_attack_factor": 0.7,  # Множитель скорости атаки башен
    },
    "regen": {
        "hp_percent_per_sec": 0.01,    # Регенерация: 1% от макс. HP в секунду
    },
    "split_rats": {
        "spawn_type": "small_rat",     # Кого спавнить после смерти
        "count": 3,                    # Количество мелких крыс
    },
    "armor": {
        "damage_multiplier": 0.70,     # Получает 70% урона (кроме яда)
    },
    "evasive": {
        "dodge_chance": 0.20,          # 20% шанс уклониться от снаряда/молнии
        "min_wave": 4,                 # С какой волны работает уклонение
    },
}


# ------------------------------------------------------------
# 2. УНИВЕРСАЛЬНЫЕ ХУКИ (вызываются движком автоматически)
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

    # Уклонение отключается на ранних волнах
    if enemy.wave_number < ABILITY_SETTINGS["evasive"]["min_wave"]:
        enemy.abilities.discard("evasive")


def on_enemy_take_damage(enemy, amount, damage_type):
    """Срабатывает перед получением урона. Возвращает итоговый урон."""
    if "evasive" in enemy.abilities and damage_type in ("projectile", "chain"):
        if random.random() < ABILITY_SETTINGS["evasive"]["dodge_chance"]:
            return 0

    if "armor" in enemy.abilities and damage_type != "poison":
        amount *= ABILITY_SETTINGS["armor"]["damage_multiplier"]

    return amount

def on_enemy_apply_effect(enemy, effect_type, duration):
    """
    Срабатывает перед наложением эффекта (stun, slow, poison).
    Возвращает итоговую длительность эффекта (0 — если у врага иммунитет).
    """
    if effect_type == "stun" and "stun_immune" in enemy.abilities:
        return 0
    if effect_type == "slow" and "slow_immune" in enemy.abilities:
        return 0

    return duration

def on_enemy_update(enemy, final_slow_factor, game_speed, context):
    """
    Срабатывает каждый кадр.
    context содержит {"enemies": ..., "placed_runes": ..., "enemy_cls": ...}.
    Возвращает итоговый множитель скорости врага.
    """
    # Иммунитет к замедлению
    if "slow_immune" in enemy.abilities:
        final_slow_factor = 1.0

    # Регенерация здоровья
    if "regen" in enemy.abilities and 0 < enemy.hp < enemy.max_hp:
        regen_per_sec = enemy.max_hp * ABILITY_SETTINGS["regen"]["hp_percent_per_sec"]
        enemy.hp = min(enemy.max_hp, enemy.hp + (regen_per_sec / 60.0) * game_speed)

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

    # Сюда в будущем можно легко дописать любую новую механику в бою!
    return final_slow_factor * speed_mult


def on_enemy_death(enemy, context):
    """
    Срабатывает один раз в момент гибели врага.
    context содержит {"enemies": ..., "placed_runes": ..., "enemy_cls": ...}.
    """
    if getattr(enemy, "death_abilities_done", False):
        return
    enemy.death_abilities_done = True

    # Распад большой крысы на мелких
    if "split_rats" in enemy.abilities:
        cfg = ABILITY_SETTINGS["split_rats"]
        enemies_list = context["enemies"]
        placed_runes = context["placed_runes"]
        enemy_cls = context["enemy_cls"]
        offsets = [(-8, -6), (8, -6), (0, 8)]

        for i in range(cfg["count"]):
            child = enemy_cls(cfg["spawn_type"], placed_runes, enemy.wave_number)
            ox, oy = offsets[i % len(offsets)]
            child.x = enemy.x + ox
            child.y = enemy.y + oy
            child.checkpoint_index = enemy.checkpoint_index
            child.find_path(placed_runes)
            enemies_list.append(child)


def get_tower_debuff_factor(tower_cx, tower_cy, enemies):
    """Влияние вражеских аур на скорость атаки башни."""
    hex_radius_px = ABILITY_SETTINGS["hex"]["range_cells"] * CELL
    factor = 1.0

    for e in enemies:
        if e.alive and "hex" in getattr(e, "abilities", set()):
            if math.hypot(e.x - tower_cx, e.y - tower_cy) <= hex_radius_px:
                factor = min(factor, getattr(e, "hex_attack_factor", 0.7))

    return factor
