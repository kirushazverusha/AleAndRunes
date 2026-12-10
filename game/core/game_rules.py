# ============================================================
#  GAME_RULES.PY — основные правила и баланс матча
#  Расположение: game/core/game_rules.py
# ============================================================

# ---------- ВОЛНЫ И СКОРОСТЬ ----------
MAX_WAVES = 40
SPAWN_INTERVAL = 60
WAVE_SPAWN_INTERVALS = {2: 36, 4: 48, 6: 42, 10: 48}
SPEED_LEVELS = [1.0, 2.0, 3.0, 5.0]

# ---------- БАЗА МАТЧА И ТАВЕРНЫ ----------
START_TAVERN_HP = 100
MAX_TAVERN_HP_CAP = 999
START_MAX_WALLS = 4          # Единственная точка правки базового лимита стен за волну
TAVERN_DAMAGE_PER_ENEMY = 10

# ---------- ПРАВИЛА ПОСТРОЙКИ БАШЕН ----------
STARTING_TOWERS_LIMIT = 1
START_MAX_TOWERS = 16
TARGET_MODES = ["Авто", "Ближайший", "Сильнейший"]


# ---------- СКЕЙЛИНГ ВРАГОВ ПО ВОЛНАМ ----------
ENEMY_HP_PER_WAVE = 0.04
ENEMY_SPEED_PER_WAVE = 0.015

# ---------- ШАНСЫ УРОВНЕЙ РУН ПО ВОЛНАМ (рассчитано на 40 волн) ----------
WAVE_LEVEL_CHANCES = {
    (1, 3):   [(1, 100)],
    (4, 7):   [(1, 88), (2, 12)],
    (8, 12):  [(1, 70), (2, 26), (3, 4)],
    (13, 18): [(1, 48), (2, 38), (3, 12), (4, 2)],
    (19, 24): [(1, 28), (2, 42), (3, 22), (4, 7), (5, 1)],
    (25, 30): [(1, 14), (2, 34), (3, 34), (4, 14), (5, 4)],
    (31, 35): [(1, 5),  (2, 22), (3, 40), (4, 24), (5, 9)],
    (36, 999): [(2, 12), (3, 35), (4, 35), (5, 18)],
}

# ---------- АПГРЕЙДЫ ЛАВКИ И СЕРЕБРО ----------
UPGRADES = {
    "strong_tavern": {
        "name": "Крепкая таверна",
        "desc": "+20 к макс. HP таверны",
        "effect": "max_hp",
        "amount": 20,
        "base_price": 80,
        "max_level": 5,
        "icon": "🏠",
    },
    "ases_endurance": {
        "name": "Стойкость Асов",
        "desc": "+4 HP регена после волны",
        "effect": "tavern_regen",
        "amount": 4,
        "base_price": 100,
        "max_level": 5,
        "icon": "🛡",
    },
    "ancestors_wrath": {
        "name": "Ярость предков",
        "desc": "+5% урона всем башням",
        "effect": "damage_percent",
        "amount": 5,
        "base_price": 140,
        "max_level": 5,
        "icon": "⚔",
    },
    "rune_wisdom": {
        "name": "Мудрость рун",
        "desc": "+10% шанс рун выше уровнем",
        "effect": "rune_luck",
        "amount": 10,
        "base_price": 180,
        "max_level": 5,
        "icon": "🔮",
    },
    "stone_masonry": {
        "name": "Каменная кладка",
        "desc": "+1 стена за волну",
        "effect": "extra_walls",
        "amount": 1,
        "base_price": 220,
        "max_level": 2,
        "icon": "🧱",
    },
    "rune_bastion": {
        "name": "Бастион рун",
        "desc": "+1 к макс. башням на поле",
        "effect": "extra_towers",
        "amount": 1,
        "base_price": 260,
        "max_level": 2,
        "icon": "🗼",
    },
    "rich_hand": {
        "name": "Богатая рука",
        "desc": "+1 руна в руке",
        "effect": "extra_rune",
        "amount": 1,
        "base_price": 300,
        "max_level": 3,
        "icon": "✋",
    },
}


SILVER_PER_WAVE = 5
SILVER_WIN_BONUS = 80
SILVER_LOSE_BONUS = 0

# ---------- РЕЖИМЫ СЛОЖНОСТИ ----------
DIFFICULTY_MODES = {
    "normal": {
        "name": "Обычный",
        "desc": "Стандартные правила обороны",
        "enemy_speed_mult": 1.0,
        "slow_resist": 0.0,
        "silver_mult": 1.0,
        "endless": False,
    },
    "harsh_winter": {
        "name": "Суровая зима",
        "desc": "Враги +15% ск., -75% эффект замедления, +30% серебра",
        "enemy_speed_mult": 1.15,
        "slow_resist": 0.75,
        "silver_mult": 1.30,
        "endless": False,
    },
    "endless_ragnarok": {
        "name": "Бесконечный Рагнарёк",
        "desc": "Волны не кончаются — держись как можно дольше!",
        "enemy_speed_mult": 1.0,
        "slow_resist": 0.0,
        "silver_mult": 1.0,
        "endless": True,
    },
}

# ---------- РАЗРЕШЕНИЯ ЭКРАНА ----------
RESOLUTIONS = [
    ("3440x1440", 3440, 1440),
    ("2560x1440", 2560, 1440),
    ("1920x1440", 1920, 1440),
    ("1920x1200", 1920, 1200),
    ("1920x1080", 1920, 1080),
    ("1680x1050", 1680, 1050),
    ("1600x1200", 1600, 1200),
    ("1600x1024", 1600, 1024),
    ("1600x900", 1600, 900),
    ("1440x1080", 1440, 1080),
    ("1440x900", 1440, 900),
    ("1366x768", 1366, 768),
    ("1360x768", 1360, 768),
]
