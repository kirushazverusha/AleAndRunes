# ============================================================
#  PANTHEON.PY — Боги-покровители и погодные явления волн
#  Расположение: game/core/pantheon.py
# ============================================================

import random

# ============================================================
#  БОГИ-ПОКРОВИТЕЛИ (каждый даёт бонус и штраф)
# ============================================================
PATRON_GODS = {
    "none": {
        "name": "Без покровителя",
        "bonus_text": "Стандартные характеристики",
        "malus_text": "Без штрафов",
        "color": (190, 195, 205),
    },
    "odin": {
        "name": "Один",
        "bonus_text": "+15% к радиусу всех башен",
        "malus_text": "-10% к скорости атаки башен",
        "color": (130, 195, 255),
        "range_mult": 1.15,
        "attack_speed_mult": 0.90,
    },
    "thor": {
        "name": "Тор",
        "bonus_text": "+25% к урону всех башен",
        "malus_text": "-40% к силе всех замедлений",
        "color": (255, 215, 90),
        "damage_mult": 1.25,
        "slow_effectiveness": 0.60,
    },
    "freya": {
        "name": "Фрейя",
        "bonus_text": "+5 регена таверны и +15% редких карт",
        "malus_text": "-20% к макс. HP таверны",
        "color": (245, 145, 210),
        "regen_bonus": 5,
        "rare_card_bonus": 0.15,
        "max_hp_mult": 0.80,
    },
    "loki": {
        "name": "Локи",
        "bonus_text": "+15% к шансу крита всех башен",
        "malus_text": "+10% к скорости всех врагов",
        "color": (125, 230, 145),
        "global_crit_bonus": 0.15,
        "enemy_speed_mult": 1.10,
    },
}


def apply_patron_to_state(state):
    """Применяет модификаторы выбранного Бога при старте забега."""
    god = PATRON_GODS.get(getattr(state, "patron_god", "none"), {})
    if not god:
        return

    rng_mult = god.get("range_mult", 1.0)
    spd_mult = god.get("attack_speed_mult", 1.0)
    dmg_mult = god.get("damage_mult", 1.0)

    if rng_mult != 1.0 or spd_mult != 1.0 or dmg_mult != 1.0:
        for levels in state.rune_stats.values():
            for st in levels.values():
                if "range" in st and st["range"] > 0:
                    st["range"] = round(st["range"] * rng_mult, 2)
                if "attack_speed" in st and st["attack_speed"] > 0:
                    st["attack_speed"] = round(st["attack_speed"] * spd_mult, 2)
                if "damage" in st and st["damage"] > 0:
                    st["damage"] = max(1, int(round(st["damage"] * dmg_mult)))

        for recipe in state.recipe_stats.values():
            if "range" in recipe and recipe["range"] > 0:
                recipe["range"] = round(recipe["range"] * rng_mult, 2)
            if "attack_speed" in recipe and recipe["attack_speed"] > 0:
                recipe["attack_speed"] = round(recipe["attack_speed"] * spd_mult, 2)
            if "damage" in recipe and recipe["damage"] > 0:
                recipe["damage"] = max(1, int(round(recipe["damage"] * dmg_mult)))

    if god.get("regen_bonus", 0):
        state.tavern_regen += god["regen_bonus"]

    hp_mult = god.get("max_hp_mult", 1.0)
    if hp_mult != 1.0:
        state.max_tavern_hp = max(20, int(round(state.max_tavern_hp * hp_mult)))
        state.tavern_hp = min(state.tavern_hp, state.max_tavern_hp)


# ============================================================
#  ПОГОДНЫЕ ЯВЛЕНИЯ ВОЛН (10% шанс выпадения на волну)
# ============================================================
WEATHER_CHANCE = 0.10

WEATHER_EVENTS = {
    "blizzard": {
        "name": "Буран",
        "desc": "Враги -15% скорости, но радиус башен -15%",
        "color": (160, 220, 255),
        "enemy_speed_mult": 0.85,
        "tower_range_mult": 0.85,
    },
    "storm": {
        "name": "Грозовой фронт",
        "desc": "Молния бьёт врагов каждые 4с, но враги +12% ск.",
        "color": (255, 225, 110),
        "enemy_speed_mult": 1.12,
        "lightning_interval": 240.0,
        "lightning_damage": 45,
    },
    "blood_moon": {
        "name": "Кровавая луна",
        "desc": "+20% шанс крита башен, но нет регена после волны",
        "color": (245, 95, 95),
        "global_crit_bonus": 0.20,
        "disable_regen": True,
    },
    "dense_fog": {
        "name": "Густой туман",
        "desc": "+30% урона от аур и яда, но радиус башен -20%",
        "color": (150, 210, 175),
        "dot_aura_mult": 1.30,
        "tower_range_mult": 0.80,
    },
}


def roll_wave_weather():
    """С шансом 10% возвращает ключ погодного явления на волну, иначе None."""
    if random.random() < WEATHER_CHANCE:
        return random.choice(list(WEATHER_EVENTS.keys()))
    return None
