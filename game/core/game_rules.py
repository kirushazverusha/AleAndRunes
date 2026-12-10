# ============================================================
#  GAME_RULES.PY — основные правила и баланс матча
#  Расположение: game/core/game_rules.py
# ============================================================

# ---------- ВОЛНЫ И СКОРОСТЬ ----------
MAX_WAVES = 10
SPAWN_INTERVAL = 60
WAVE_SPAWN_INTERVALS = {2: 36, 4: 48, 6: 42, 10: 48}
SPEED_LEVELS = [1.0, 2.0, 3.0, 5.0]

# ---------- БАЗА МАТЧА И ТАВЕРНЫ ----------
START_TAVERN_HP = 100
MAX_TAVERN_HP_CAP = 999
START_MAX_WALLS = 5
TAVERN_DAMAGE_PER_ENEMY = 10

# ---------- ПРАВИЛА ПОСТРОЙКИ БАШЕН ----------
STARTING_TOWERS_LIMIT = 1
TARGET_MODES = ["Авто", "Ближайший", "Сильнейший"]

# ---------- СКЕЙЛИНГ ВРАГОВ ПО ВОЛНАМ ----------
ENEMY_HP_PER_WAVE = 0.04
ENEMY_SPEED_PER_WAVE = 0.015

# ---------- ШАНСЫ УРОВНЕЙ РУН ПО ВОЛНАМ ----------
WAVE_LEVEL_CHANCES = {
    (1, 1):   [(1, 100)],
    (2, 3):   [(1, 98), (2, 2)],
    (4, 5):   [(1, 85), (2, 14), (3, 1)],
    (6, 7):   [(1, 65), (2, 28), (3, 7)],
    (8, 9):   [(1, 35), (2, 45), (3, 17), (4, 3)],
    (10, 99): [(2, 25), (3, 45), (4, 25), (5, 5)],
}

# ---------- АПГРЕЙДЫ ЛАВКИ И СЕРЕБРО ----------
UPGRADES = {
    "strong_tavern": {
        "name": "Крепкая таверна",
        "desc": "+20 к макс. HP таверны",
        "effect": "max_hp",
        "amount": 20,
        "base_price": 100,
        "max_level": 5,
        "icon": "🏠",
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
    "ancestors_wrath": {
        "name": "Ярость предков",
        "desc": "+5% урона всем башням",
        "effect": "damage_percent",
        "amount": 5,
        "base_price": 200,
        "max_level": 5,
        "icon": "⚔",
    },
    "ases_endurance": {
        "name": "Стойкость Асов",
        "desc": "+5 HP регена после волны",
        "effect": "tavern_regen",
        "amount": 5,
        "base_price": 150,
        "max_level": 5,
        "icon": "🛡",
    },
    "rune_wisdom": {
        "name": "Мудрость рун",
        "desc": "+10% шанс рун выше уровнем",
        "effect": "rune_luck",
        "amount": 10,
        "base_price": 250,
        "max_level": 5,
        "icon": "🔮",
    },
}

SILVER_PER_WAVE = 10
SILVER_WIN_BONUS = 50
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
