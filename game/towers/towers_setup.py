# ============================================================
#  TOWERS_SETUP.PY — характеристики рун и рецепты башен
#  Расположение: game/towers/towers_setup.py
# ============================================================
SCHOOL_LABELS = {
    "physical": "Физический",
    "magic":    "Магический",
    "hybrid":   "50% физ / 50% маг",
}

MODE_LABELS = {
    "projectile": "Снаряды",
    "aura":       "Аура",
}

# ============================================================
#  ЕДИНЫЙ РЕЕСТР Т1-РУН (добавление новой Т1-руны = 1 запись здесь)
# ============================================================
RUNES_CONFIG = {
    "Уруз": {
        "color": (220, 60, 60),
        "sprite": "uruz.png",
        "kind": "uruz",
        "attack_mode": "projectile",
        "damage_school": "physical",
        "effect_desc": "Физ. снаряд (10% шанс крита ×2)",
        "levels": {
            1: {"damage": 10,  "range": 1.5, "attack_speed": 1.00, "effect": "crit", "crit_chance": 0.10, "crit_mult": 2.0},
            2: {"damage": 16,  "range": 1.8, "attack_speed": 1.10, "effect": "crit", "crit_chance": 0.10, "crit_mult": 2.0},
            3: {"damage": 32,  "range": 2.1, "attack_speed": 1.20, "effect": "crit", "crit_chance": 0.10, "crit_mult": 2.0},
            4: {"damage": 58,  "range": 2.4, "attack_speed": 1.30, "effect": "crit", "crit_chance": 0.10, "crit_mult": 2.0},
            5: {"damage": 95,  "range": 2.7, "attack_speed": 1.40, "effect": "crit", "crit_chance": 0.10, "crit_mult": 2.0},
        },
    },
    "Иса": {
        "color": (60, 140, 220),
        "sprite": "isa.png",
        "kind": "isa",
        "attack_mode": "aura",
        "damage_school": "magic",
        "effect_desc": "Аура холода (маг. урон + замедление)",
        "levels": {
            1: {"damage": 2,  "range": 1.5, "attack_speed": 0, "effect": "aura_slow", "slow_factor": 0.80, "aura_slow_factor": 0.80},
            2: {"damage": 4,  "range": 1.8, "attack_speed": 0, "effect": "aura_slow", "slow_factor": 0.70, "aura_slow_factor": 0.70},
            3: {"damage": 8,  "range": 2.1, "attack_speed": 0, "effect": "aura_slow", "slow_factor": 0.60, "aura_slow_factor": 0.60},
            4: {"damage": 16, "range": 2.4, "attack_speed": 0, "effect": "aura_slow", "slow_factor": 0.50, "aura_slow_factor": 0.50},
            5: {"damage": 32, "range": 2.7, "attack_speed": 0, "effect": "aura_slow", "slow_factor": 0.40, "aura_slow_factor": 0.40},
        },
    },
    "Эйваз": {
        "color": (60, 180, 80),
        "sprite": "eihwaz.png",
        "kind": "eihwaz",
        "attack_mode": "projectile",
        "damage_school": "hybrid",
        "effect_desc": "Гибрид-снаряд (50% физ / 50% маг) + яд",
        "levels": {
            1: {"damage": 3,  "range": 1.5, "attack_speed": 1.20, "effect": "poison", "poison_dps": 3,  "poison_duration": 600},
            2: {"damage": 6,  "range": 1.8, "attack_speed": 1.30, "effect": "poison", "poison_dps": 6,  "poison_duration": 600},
            3: {"damage": 12, "range": 2.1, "attack_speed": 1.40, "effect": "poison", "poison_dps": 12, "poison_duration": 900},
            4: {"damage": 20, "range": 2.4, "attack_speed": 1.50, "effect": "poison", "poison_dps": 20, "poison_duration": 1200},
            5: {"damage": 32, "range": 2.7, "attack_speed": 1.60, "effect": "poison", "poison_dps": 32, "poison_duration": 1200},
        },
    },
    "Совело": {
        "color": (220, 200, 60),
        "sprite": "sovelo.png",
        "kind": "sowilo",
        "attack_mode": "projectile",
        "damage_school": "magic",
        "effect_desc": "Быстрый маг. снаряд",
        "levels": {
            1: {"damage": 5,  "range": 1.5, "attack_speed": 2.50},
            2: {"damage": 10, "range": 1.8, "attack_speed": 2.80},
            3: {"damage": 18, "range": 2.1, "attack_speed": 3.10},
            4: {"damage": 30, "range": 2.4, "attack_speed": 3.40},
            5: {"damage": 48, "range": 2.7, "attack_speed": 3.80},
        },
    },
    "Альгиз": {
        "color": (160, 80, 200),
        "sprite": "algiz.png",
        "kind": "algiz",
        "attack_mode": "aura",
        "damage_school": "magic",
        "effect_desc": "Аура ускорения союзных башен",
        "levels": {
            1: {"range": 1.5, "effect": "aura_speed", "aura_attack_speed": 0.10},
            2: {"range": 1.8, "effect": "aura_speed", "aura_attack_speed": 0.15},
            3: {"range": 2.1, "effect": "aura_speed", "aura_attack_speed": 0.20},
            4: {"range": 2.4, "effect": "aura_speed", "aura_attack_speed": 0.25},
            5: {"range": 2.7, "effect": "aura_speed", "aura_attack_speed": 0.30},
        },
    },
    "Турисаз": {
        "color": (210, 125, 65),
        "sprite": "thurisaz.png",
        "kind": "thurisaz",
        "attack_mode": "projectile",
        "damage_school": "physical",
        "effect_desc": "Шипастый снаряд (25% шанс оглушения)",
        "levels": {
            1: {"damage": 14,  "range": 1.7, "attack_speed": 0.85, "effect": "stun", "stun_chance": 0.25, "stun_duration": 30},
            2: {"damage": 24,  "range": 2.0, "attack_speed": 0.95, "effect": "stun", "stun_chance": 0.25, "stun_duration": 35},
            3: {"damage": 42,  "range": 2.3, "attack_speed": 1.05, "effect": "stun", "stun_chance": 0.25, "stun_duration": 40},
            4: {"damage": 70,  "range": 2.6, "attack_speed": 1.15, "effect": "stun", "stun_chance": 0.25, "stun_duration": 45},
            5: {"damage": 110, "range": 2.9, "attack_speed": 1.25, "effect": "stun", "stun_chance": 0.25, "stun_duration": 50},
        },
    },
}


# Автогенерация производных словарей для обратной совместимости со всеми модулями
RUNE_COLORS = {k: v["color"] for k, v in RUNES_CONFIG.items()}
RUNE_EFFECTS = {k: v["effect_desc"] for k, v in RUNES_CONFIG.items()}
RUNE_COMBAT_PROPS = {
    k: {"attack_mode": v["attack_mode"], "damage_school": v["damage_school"]}
    for k, v in RUNES_CONFIG.items()
}
RUNE_STATS = {k: v["levels"] for k, v in RUNES_CONFIG.items()}

RECIPES = {
    "mjoelnir": {
        "name": "Мьёльнир",
        "rune_types": ["Совело", "Совело", "Совело"],
        "rune_level": 1,
        "damage": 24,
        "range": 2.1,
        "attack_speed": 1.35,
        "color": (255, 220, 80),
        "attack_mode": "projectile",
        "damage_school": "magic",
        "effect": "chain_lightning",
        "chain_count": 2,
        "chain_range": 1.5,
        "chain_decay": 0.65,
    },
    "fimbulwinter": {
        "name": "Фимбулвинтер",
        "rune_types": ["Иса", "Иса", "Иса"],
        "rune_level": 1,
        "damage": 18,
        "range": 2.3,
        "attack_speed": 0,
        "color": (120, 200, 255),
        "attack_mode": "aura",
        "damage_school": "magic",
        "effect": "aura_slow",
        "aura_slow_factor": 0.50,
    },
    "jormungandr": {
        "name": "Яд Ёрмунганда",
        "rune_types": ["Эйваз", "Эйваз", "Эйваз"],
        "rune_level": 1,
        "damage": 16,
        "range": 2.1,
        "attack_speed": 1.25,
        "color": (120, 220, 120),
        "attack_mode": "projectile",
        "damage_school": "hybrid",
        "effect": "poison",
        "poison_dps": 12,
        "poison_duration": 600,
    },
    "gridrvel": {
        "name": "Гридрвель",
        "rune_types": ["Альгиз", "Альгиз", "Альгиз"],
        "rune_level": 1,
        "damage": 38,
        "range": 2.8,
        "attack_speed": 1.20,
        "color": (200, 120, 240),
        "attack_mode": "projectile",
        "damage_school": "physical",
        "effect": "stun",
        "stun_chance": 0.35,
        "stun_duration": 45,
    },
    "plasma": {
        "name": "Плазма",
        "rune_types": ["Уруз", "Иса", "Совело"],
        "rune_level": 1,
        "damage": 48,
        "range": 2.8,
        "attack_speed": 1.50,
        "color": (255, 120, 220),
        "attack_mode": "projectile",
        "damage_school": "magic",
        "effect": "slow",
        "slow_factor": 0.75,
        "slow_duration": 90,
    },
    "ice_hammer": {
        "name": "Ледяной молот",
        "rune_types": ["Уруз", "Уруз", "Иса"],
        "rune_level": 1,
        "damage": 125,
        "range": 2.8,
        "attack_speed": 0.55,
        "color": (150, 200, 255),
        "attack_mode": "projectile",
        "damage_school": "magic",
        "effect": ["slow", "splash"],
        "slow_factor": 0.5,
        "slow_duration": 120,
        "splash_radius": 1.4,
    },
    "squall": {
        "name": "Шквал",
        "rune_types": ["Совело", "Совело", "Альгиз"],
        "rune_level": 1,
        "damage": 20,
        "range": 2.8,
        "attack_speed": 2.20,
        "color": (240, 240, 140),
        "attack_mode": "projectile",
        "damage_school": "magic",
        "effect": "stun",
        "stun_chance": 0.20,
        "stun_duration": 24,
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
        "damage": 6,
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
        "damage": 35,
        "range": 2.3,
        "attack_speed": 0,
        "color": (255, 140, 60),
        "attack_mode": "aura",
        "damage_school": "magic",
        "effect": "aura_damage",
    },
    "gungnir": {
        "name": "Гунгнир",
        "rune_types": ["Уруз", "Совело", "Альгиз"],
        "rune_level": 2,
        "damage": 85,
        "range": 3.0,
        "attack_speed": 1.05,
        "color": (255, 210, 110),
        "attack_mode": "projectile",
        "damage_school": "physical",
        "effect": ["crit", "armor_pierce"],
        "crit_chance": 0.20,
        "crit_mult": 2.0,
        "armor_pierce": 0.60,
    },
    "svartalf_twilight": {
        "name": "Сумерки Свартальфа",
        "rune_types": ["Уруз", "Эйваз", "Эйваз"],
        "rune_level": 2,
        "damage": 45,
        "range": 2.4,
        "attack_speed": 1.30,
        "color": (165, 115, 210),
        "attack_mode": "projectile",
        "damage_school": "hybrid",
        "effect": ["poison", "mark"],
        "poison_dps": 24,
        "poison_duration": 720,
        "mark_duration": 240,
        "mark_damage_factor": 1.25,
    },
    "nidhogg_eye": {
        "name": "Око Нидхёгга",
        "rune_types": ["Иса", "Иса", "Эйваз"],
        "rune_level": 2,
        "damage": 28,
        "range": 2.5,
        "attack_speed": 0,
        "color": (95, 225, 185),
        "attack_mode": "aura",
        "damage_school": "magic",
        "effect": ["aura_slow", "poison"],
        "aura_slow_factor": 0.45,
        "poison_dps": 16,
        "poison_duration": 180,
    },
    "skadi_bow": {
        "name": "Лук Скади",
        "rune_types": ["Иса", "Иса", "Альгиз"],
        "rune_level": 1,
        "damage": 52,
        "range": 3.5,
        "attack_speed": 1.15,
        "color": (140, 225, 255),
        "attack_mode": "projectile",
        "damage_school": "physical",
        "effect": ["slow", "armor_pierce"],
        "slow_factor": 0.65,
        "slow_duration": 120,
        "armor_pierce": 0.40,
    },
    "ragnarok": {
        "name": "Рагнарёк",
        "rune_types": ["Мьёльнир", "Камнелом", "Уруз", "Совело"],
        "rune_level": 5,
        "ingredients": [
            ("recipe", "mjoelnir"),
            ("recipe", "stonebreaker"),
            ("rune", "Уруз", 5),
            ("rune", "Совело", 5),
        ],
        "damage": 420,
        "range": 3.6,
        "attack_speed": 1.40,
        "color": (255, 95, 120),
        "attack_mode": "projectile",
        "damage_school": "magic",
        "effect": ["chain_lightning", "splash", "stun"],
        "chain_count": 5,
        "chain_range": 2.4,
        "chain_decay": 0.85,
        "splash_radius": 1.6,
        "stun_chance": 0.30,
        "stun_duration": 45,
    },
}

# Единый реестр эффектов: ключ -> (название для карточки, функция уточнения)
# Чтобы добавить новый эффект в UI, достаточно дописать сюда 1 строчку!
EFFECT_REGISTRY = {
    "stun":            ("стан",           lambda d: f"{int(d.get('stun_chance', 1.0) * 100)}% шанс оглушить на {d.get('stun_duration', 60) / 60:.1f} сек"),
    "splash":          ("сплэш",          lambda d: f"Урон по площади в радиусе {d.get('splash_radius', 1.0)} кл."),
    "poison":          ("яд",             lambda d: f"{d.get('poison_dps', 9)} урона/сек на {d.get('poison_duration', 200) / 60:.1f} сек"),
    "slow":            ("замедление",     lambda d: f"Замедляет до ×{d.get('slow_factor', 0.6)} на {d.get('slow_duration', 90) / 60:.1f} сек"),
    "aura_slow":       ("аура холода",    lambda d: f"Замедляет врагов в радиусе до ×{d.get('aura_slow_factor', 0.55)}"),
    "aura_damage":     ("горение",        lambda d: f"Наносит {d.get('damage', 10)} маг. урона/сек вокруг себя"),
    "aura_speed":      ("аура скорости",  lambda d: f"+{int(d.get('aura_attack_speed', 0) * 100)}% к скорострельности союзников"),
    "execute":         ("добивание",      lambda d: f"Урон ×{d.get('execute_multiplier', 2.0)} по врагам ниже {int(d.get('execute_threshold', 0.35) * 100)}% HP"),
    "mark":            ("метка",          lambda d: f"Враги в ауре получают +{int((d.get('mark_damage_factor', 1.2) - 1) * 100)}% урона"),
    "chain_lightning": ("цепная молния",  lambda d: f"Бьёт до {d.get('chain_count', 3)} врагов по цепочке (рад. {d.get('chain_range', 1.8)} кл.)"),
    "crit":            ("крит. удар",     lambda d: f"{int(d.get('crit_chance', 0.10) * 100)}% шанс нанести ×{d.get('crit_mult', 2.0):g} урона"),
    "armor_pierce":    ("пробитие брони", lambda d: f"Игнорирует {int(d.get('armor_pierce', 0.5) * 100)}% брони врага"),
}

def _get_effects_list(stats_dict):
    """Возвращает список эффектов башни (поддерживает и список, и одиночную строку)."""
    raw = stats_dict.get("effects") or stats_dict.get("effect")
    if not raw:
        return []
    if isinstance(raw, (list, tuple, set)):
        return list(raw)
    return [raw]


def get_effect_ui_pair(stats_dict):
    """Возвращает ('Особый эффект: ...', 'Уточнение') для одного или нескольких эффектов."""
    effs = [e for e in _get_effects_list(stats_dict) if e in EFFECT_REGISTRY]
    if not effs:
        return "Особый эффект: нет", "Обычная атака"

    names = [EFFECT_REGISTRY[e][0] for e in effs]
    details = [EFFECT_REGISTRY[e][1](stats_dict) for e in effs]
    return f"Особый эффект: {', '.join(names)}", "; ".join(details)


def get_effect_short_name(recipe):
    effs = [e for e in _get_effects_list(recipe) if e in EFFECT_REGISTRY]
    if not effs:
        return "Обычный урон"
    return " + ".join(EFFECT_REGISTRY[e][0].capitalize() for e in effs)


def get_effect_description(recipe):
    effs = [e for e in _get_effects_list(recipe) if e in EFFECT_REGISTRY]
    if not effs:
        return "Обычный урон"
    return "; ".join(
        f"{EFFECT_REGISTRY[e][0].capitalize()} — {EFFECT_REGISTRY[e][1](recipe)}"
        for e in effs
    )


