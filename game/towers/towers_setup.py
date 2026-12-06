# ============================================================
#  TOWERS_SETUP.PY — характеристики рун и рецепты башен
#  Расположение: game/towers/towers_setup.py
# ============================================================

RUNE_COLORS = {
    "Уруз":   (220, 60, 60),
    "Иса":    (60, 140, 220),
    "Эйваз":  (60, 180, 80),
    "Совело": (220, 200, 60),
    "Альгиз": (160, 80, 200),
}

RUNE_EFFECTS = {
    "Уруз":   "Физ. снаряд по одной цели",
    "Иса":    "Аура холода (маг. урон + замедление)",
    "Эйваз":  "Гибрид-снаряд (50% физ / 50% маг) + яд",
    "Совело": "Быстрый маг. снаряд",
    "Альгиз": "Аура ускорения союзных башен",
}

# Для каждой руны указываем способ атаки ("projectile" / "aura") и тип урона ("physical" / "magic" / "hybrid")
RUNE_COMBAT_PROPS = {
    "Уруз":   {"attack_mode": "projectile", "damage_school": "physical"},
    "Иса":    {"attack_mode": "aura",       "damage_school": "magic"},
    "Эйваз":  {"attack_mode": "projectile", "damage_school": "hybrid"},
    "Совело": {"attack_mode": "projectile", "damage_school": "magic"},
    "Альгиз": {"attack_mode": "aura",       "damage_school": "magic"},
}

RUNE_STATS = {
    "Уруз": {
        1: {"damage": 10,  "range": 1.5, "attack_speed": 1.00},
        2: {"damage": 15,  "range": 1.8, "attack_speed": 1.10},
        3: {"damage": 30,  "range": 2.1, "attack_speed": 1.20},
        4: {"damage": 50,  "range": 2.4, "attack_speed": 1.30},
        5: {"damage": 70,  "range": 2.7, "attack_speed": 1.40},
    },
    "Иса": {
        # Аура: наносит damage магического урона в секунду и замедляет врагов
        1: {"damage": 8,  "range": 1.5, "attack_speed": 0, "slow_factor": 0.80},
        2: {"damage": 12, "range": 1.8, "attack_speed": 0, "slow_factor": 0.70},
        3: {"damage": 18, "range": 2.1, "attack_speed": 0, "slow_factor": 0.60},
        4: {"damage": 25, "range": 2.4, "attack_speed": 0, "slow_factor": 0.50},
        5: {"damage": 35, "range": 2.7, "attack_speed": 0, "slow_factor": 0.40},
    },
    "Эйваз": {
        1: {"damage": 6,  "range": 1.5, "attack_speed": 1.20, "poison_dps": 3},
        2: {"damage": 9,  "range": 1.8, "attack_speed": 1.30, "poison_dps": 6},
        3: {"damage": 14, "range": 2.1, "attack_speed": 1.40, "poison_dps": 11},
        4: {"damage": 20, "range": 2.4, "attack_speed": 1.50, "poison_dps": 17},
        5: {"damage": 30, "range": 2.7, "attack_speed": 1.60, "poison_dps": 25},
    },
    "Совело": {
        1: {"damage": 8,  "range": 1.5, "attack_speed": 2.50},
        2: {"damage": 12, "range": 1.8, "attack_speed": 2.80},
        3: {"damage": 18, "range": 2.1, "attack_speed": 3.10},
        4: {"damage": 26, "range": 2.4, "attack_speed": 3.40},
        5: {"damage": 38, "range": 2.7, "attack_speed": 3.80},
    },
    "Альгиз": {
        1: {"range": 1.5, "aura_attack_speed": 0.05},
        2: {"range": 1.8, "aura_attack_speed": 0.10},
        3: {"range": 2.1, "aura_attack_speed": 0.15},
        4: {"range": 2.4, "aura_attack_speed": 0.20},
        5: {"range": 2.7, "aura_attack_speed": 0.25},
    },
}

RECIPES = {
    "mjoelnir": {
        "name": "Мьёльнир",
        "rune_types": ["Совело", "Совело", "Совело"],
        "rune_level": 1,
        "damage": 60,
        "range": 2.1,
        "attack_speed": 1.5,
        "color": (255, 220, 80),
        "attack_mode": "projectile",
        "damage_school": "magic",
        "effect": "splash",
        "splash_radius": 1.4,
    },
    "fimbulwinter": {
        "name": "Фимбулвинтер",
        "rune_types": ["Иса", "Иса", "Иса"],
        "rune_level": 1,
        "damage": 20,
        "range": 2.2,
        "attack_speed": 0,
        "color": (120, 200, 255),
        "attack_mode": "aura",
        "damage_school": "magic",
        "effect": "aura_slow",
        "aura_slow_factor": 0.55,
    },
    "jormungandr": {
        "name": "Яд Ёрмунганда",
        "rune_types": ["Эйваз", "Эйваз", "Эйваз"],
        "rune_level": 1,
        "damage": 15,
        "range": 2.1,
        "attack_speed": 1.20,
        "color": (120, 220, 120),
        "attack_mode": "projectile",
        "damage_school": "hybrid",
        "effect": "poison",
        "poison_dps": 9,
        "poison_duration": 200,
    },
    "gridrvel": {
        "name": "Гридрвель",
        "rune_types": ["Альгиз", "Альгиз", "Альгиз"],
        "rune_level": 1,
        "damage": 70,
        "range": 2.8,
        "attack_speed": 1.20,
        "color": (200, 120, 240),
        "attack_mode": "projectile",
        "damage_school": "physical",
        "effect": "stun",
        "stun_duration": 60,
    },
    "plasma": {
        "name": "Плазма",
        "rune_types": ["Уруз", "Иса", "Совело"],
        "rune_level": 1,
        "damage": 80,
        "range": 2.8,
        "attack_speed": 1.50,
        "color": (255, 120, 220),
        "attack_mode": "projectile",
        "damage_school": "magic",
        "effect": "slow",
        "slow_factor": 0.6,
        "slow_duration": 90,
    },
    "ice_hammer": {
        "name": "Ледяной молот",
        "rune_types": ["Уруз", "Уруз", "Иса"],
        "rune_level": 1,
        "damage": 120,
        "range": 2.8,
        "attack_speed": 1.09,
        "color": (150, 200, 255),
        "attack_mode": "projectile",
        "damage_school": "magic",
        "effect": "slow",
        "slow_factor": 0.5,
        "slow_duration": 120,
    },
    "squall": {
        "name": "Шквал",
        "rune_types": ["Совело", "Совело", "Альгиз"],
        "rune_level": 1,
        "damage": 60,
        "range": 2.8,
        "attack_speed": 3.00,
        "color": (240, 240, 140),
        "attack_mode": "projectile",
        "damage_school": "magic",
        "effect": "stun",
        "stun_duration": 30,
    },
    "stonebreaker": {
        "name": "Камнелом",
        "rune_types": ["Уруз", "Уруз", "Уруз"],
        "rune_level": 1,
        "damage": 32,
        "range": 2.0,
        "attack_speed": 0.85,
        "color": (220, 150, 90),
        "attack_mode": "projectile",
        "damage_school": "physical",
        "effect": "splash",
        "splash_radius": 1.0,
    },
    "fenrir_hunt": {
        "name": "Охота Фенрира",
        "rune_types": ["Уруз", "Уруз", "Эйваз"],
        "rune_level": 1,
        "damage": 42,
        "range": 2.2,
        "attack_speed": 1.0,
        "color": (220, 120, 120),
        "attack_mode": "projectile",
        "damage_school": "physical",
        "effect": "execute",
        "execute_threshold": 0.35,
        "execute_multiplier": 2.0,
    },
    "rune_mark": {
        "name": "Метка Норн",
        "rune_types": ["Иса", "Эйваз", "Альгиз"],
        "rune_level": 1,
        "damage": 24,
        "range": 2.3,
        "attack_speed": 0,
        "color": (190, 110, 230),
        "attack_mode": "aura",
        "damage_school": "magic",
        "effect": "mark",
        "mark_duration": 180,
        "mark_damage_factor": 1.2,
    },
    "fire_shield": {
        "name": "Огненный щит",
        "rune_types": ["Уруз", "Эйваз", "Альгиз"],
        "rune_level": 2,
        "damage": 10,
        "range": 2.2,
        "attack_speed": 0,
        "color": (255, 140, 60),
        "attack_mode": "aura",
        "damage_school": "magic",
        "effect": "aura_damage",
    },
}

EFFECT_NAMES = {
    "chain_lightning": "Молния",
    "aura_slow":       "Аура холода",
    "poison":          "Яд",
    "stun":            "Оглушение",
    "slow":            "Замедление",
    "splash":          "Урон по площади",
    "aura_damage":     "Огненная аура",
    "execute":         "Добивание",
    "mark":            "Руническая метка",
}

EFFECT_DESCRIPTIONS = {
    "chain_lightning": lambda r: (
        f"Молния по {r.get('chain_count', 3)} врагам "
        f"(откат {r.get('chain_falloff', [1.0, 0.6, 0.3])})"
    ),
    "aura_slow": lambda r: (
        f"Аура холода: замедление ×{r.get('aura_slow_factor', 0.55)} "
        f"и {r.get('damage', 20)} маг. урона/сек"
    ),
    "poison": lambda r: (
        f"Яд {r.get('poison_dps', 10)}/сек (50% физ / 50% маг), "
        f"длительность {r.get('poison_duration', 300) / 60:.1f} сек"
    ),
    "stun": lambda r: (
        f"Оглушение на {r.get('stun_duration', 60) / 60:.1f} сек"
    ),
    "slow": lambda r: (
        f"Замедление ×{r.get('slow_factor', 0.5)} "
        f"на {r.get('slow_duration', 120) / 60:.1f} сек"
    ),
    "splash": lambda r: (
        f"Урон по площади радиусом {r.get('splash_radius', 1.5)} клеток"
    ),
    "aura_damage": lambda r: (
        f"Огненная аура: {r.get('damage', 10)} маг. урона/сек "
        f"в радиусе {r.get('range', 2.2)} клеток"
    ),
    "execute": lambda r: (
        f"Урон ×{r.get('execute_multiplier', 2.0)} по врагам ниже "
        f"{r.get('execute_threshold', 0.35) * 100:.0f}% HP"
    ),
    "mark": lambda r: (
        f"Метка: цель получает +{(r.get('mark_damage_factor', 1.2) - 1) * 100:.0f}% урона "
        f"на {r.get('mark_duration', 180) / 60:.1f} сек"
    ),
}


def get_effect_description(recipe):
    effect = recipe.get("effect")
    if effect and effect in EFFECT_DESCRIPTIONS:
        name = EFFECT_NAMES.get(effect, effect)
        return f"{name} — {EFFECT_DESCRIPTIONS[effect](recipe)}"
    return "Обычный урон"


def get_effect_short_name(recipe):
    effect = recipe.get("effect")
    if effect and effect in EFFECT_NAMES:
        return EFFECT_NAMES[effect]
    return "Обычный урон"
