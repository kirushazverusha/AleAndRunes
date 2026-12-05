# ============================================================
#  CONFIG.PY — настройки игры
#  Раскладка (вариант A — сайдбар справа):
#    [HUD]
#    [ПОЛЕ по центру области 1620×880] [САЙДБАР 300: статистика + мини-карта]
#    [РУКА 1620×150]
# ============================================================

import os                                               # для загрузки JSON
import json                                             # для загрузки JSON
import pygame                                           # для get_font (шрифты)

# Отладочный вывод: True — печатать служебные сообщения в консоль
DEBUG = False

# ---------- ОБЩИЕ ----------
WIDTH = 1920        # логический размер игры — всегда 1920×1080,
HEIGHT = 1080       # реальное окно растягивается в main.py (end_frame)
HUD_TOP = 50        # высота верхнего HUD

# ---------- САЙДБАР (правая колонка) ----------
SIDEBAR_W = 300                             # ширина колонки
SIDEBAR_X = WIDTH - SIDEBAR_W               # 1620

# ---------- РУКА (вертикальная панель слева) ----------
HAND_X = 0
HAND_Y = HUD_TOP
HAND_W = 140
HAND_H = HEIGHT - HUD_TOP

# ---------- НИЖНЯЯ ПОЛОСА (всплывающие панели выбора башни) ----------
UI_X = HAND_W
UI_W = SIDEBAR_X - HAND_W          # 1480
UI_HEIGHT = 50
UI_Y = HEIGHT - UI_HEIGHT          # 1030

# ---------- ПОЛЕ ----------
# ---------- ПОЛЕ (прямоугольная сетка 17x12) ----------
GRID_COLS = 19          # клеток по горизонтали
GRID_ROWS = 13          # клеток по вертикали
CELL = 77               # размер клетки, px
FIELD_W = GRID_COLS * CELL   # ширина поля, 1445 px
FIELD_H = GRID_ROWS * CELL   # высота поля, 1020 px
CELL = 77                                   # размер клетки (было 70)
# (FIELD_SIZE больше не используется: FIELD_W/FIELD_H выше)

# Область под поле — между рукой и сайдбаром, от HUD до низа экрана
FIELD_AREA_X = HAND_W
FIELD_AREA_Y = HUD_TOP
FIELD_AREA_W = SIDEBAR_X - HAND_W           # 1480
FIELD_AREA_H = HEIGHT - HUD_TOP             # 1030

# Поле центрируем в области
FIELD_X = 157
FIELD_Y = 55

# ---------- СТАТИСТИКА (сайдбар, верх) ----------
STATS_X = SIDEBAR_X + 10                    # 1630
STATS_Y = HUD_TOP + 10                      # 60
STATS_W = SIDEBAR_W - 20                    # 280
STATS_H = 560                               # до y=620


# ---------- DEBUG (полупрозрачный оверлей слева сверху) ----------
DEBUG_X = 150
DEBUG_Y = HUD_TOP + 10                      # 60
DEBUG_W = 300
DEBUG_H = 560

# ---------- ПСЕВДОНИМЫ ----------
STATS_WIDTH = STATS_W
FPS = 60

# Отладка
if DEBUG:
    print(f"[CONFIG] CELL = {CELL}, поле = {FIELD_W}x{FIELD_H}")
    print(f"[CONFIG] FIELD_X = {FIELD_X}, FIELD_Y = {FIELD_Y}")
    print(f"[CONFIG] STATS_X = {STATS_X}, DEBUG_X = {DEBUG_X}")

# ============================================================
#  ЦВЕТА
# ============================================================
COLOR_BG = (25, 25, 35)
COLOR_GRID = (45, 45, 60)
COLOR_TAVERN = (139, 69, 19)
COLOR_TAVERN_ROOF = (200, 100, 30)
COLOR_SPAWN = (200, 50, 50)
COLOR_TEXT = (230, 230, 230)
COLOR_TEXT_DIM = (150, 150, 170)
COLOR_UI_BG = (40, 40, 55)
COLOR_HUD_BG = (30, 30, 45)
COLOR_STATS_BG = (35, 35, 50)
COLOR_HP_BG = (60, 20, 20)
COLOR_HP_FG = (80, 220, 80)
COLOR_WALL = (110, 110, 120)
COLOR_WALL_BORDER = (70, 70, 80)
COLOR_CARD_BG = (55, 55, 75)
COLOR_CARD_BORDER = (200, 200, 220)
COLOR_CARD_HOVER = (90, 90, 120)
COLOR_OVERLAY = (0, 0, 0, 180)
COLOR_SPEED = (150, 220, 150)
COLOR_ERROR = (240, 80, 80)
COLOR_HIGHLIGHT = (255, 220, 100)

COLOR_BTN_BG = (55, 55, 75)
COLOR_BTN_HOVER = (80, 80, 110)
COLOR_BTN_BORDER = (150, 150, 170)
COLOR_BTN_TEXT = (220, 220, 220)
COLOR_BTN_START = (80, 180, 80)
COLOR_BTN_START_HOVER = (110, 220, 110)
COLOR_BTN_DISABLED = (60, 60, 70)

RUNE_COLORS = {
    "Уруз":   (220, 60, 60),
    "Иса":    (60, 140, 220),
    "Эйваз":  (60, 180, 80),
    "Совело": (220, 200, 60),
    "Альгиз": (160, 80, 200),
}

# ---------- ПОЗИЦИИ ----------
TAVERN_X, TAVERN_Y = GRID_COLS - 1, GRID_ROWS - 1
SPAWN_X, SPAWN_Y = 2, 0

# ---------- ЧЕКПОИНТЫ ----------
CHECKPOINTS = [
    (2, 2),     # 1 — левый край, середина
    (2, 6),    # 2 — правый край, середина
    (16, 6),    # 3 — правый край, выше
    (16, 2),     # 4 — центр, верхняя треть
    (9, 2),    # 5 — центр, низ
    (9, 10),    # 5 — центр, низ
    (18, 12),    # таверна — не рисуется    
]

# ---------- РУНЫ ----------
RUNE_STATS = {
    "Уруз": {
        1: {"damage": 10,  "range": 1.5, "attack_speed": 1.00},
        2: {"damage": 15,  "range": 1.8, "attack_speed": 1.10},
        3: {"damage": 30,  "range": 2.1, "attack_speed": 1.20},
        4: {"damage": 50,  "range": 2.4, "attack_speed": 1.30},
        5: {"damage": 70,  "range": 2.7, "attack_speed": 1.40},
    },
    "Иса": {
        1: {"damage": 8,  "range": 1.5, "attack_speed": 1.20, "slow_factor": 0.80},
        2: {"damage": 12, "range": 1.8, "attack_speed": 1.30, "slow_factor": 0.70},
        3: {"damage": 18, "range": 2.1, "attack_speed": 1.40, "slow_factor": 0.60},
        4: {"damage": 25, "range": 2.4, "attack_speed": 1.50, "slow_factor": 0.50},
        5: {"damage": 35, "range": 2.7, "attack_speed": 1.60, "slow_factor": 0.40},
    },
    "Эйваз": {
        1: {"damage": 6,  "range": 1.5, "attack_speed": 1.20, "poison_dps": 3},
        2: {"damage": 9,  "range": 1.8, "attack_speed": 1.30, "poison_dps": 6},
        3: {"damage": 14, "range": 2.1, "attack_speed": 1.40, "poison_dps": 11},
        4: {"damage": 20, "range": 2.4, "attack_speed": 1.50, "poison_dps": 17},
        5: {"damage": 30, "range": 2.7, "attack_speed": 1.60, "poison_dps": 25},
    },
    "Совело":{ 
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


WAVE_LEVEL_CHANCES = {
    (1, 1):   [(1, 100)],
    (2, 3):   [(1, 98), (2, 2)],
    (4, 5):   [(1, 85), (2, 14), (3, 1)],
    (6, 7):   [(1, 65), (2, 28), (3, 7)],
    (8, 9):   [(1, 35), (2, 45), (3, 17), (4, 3)],
    (10, 99): [(2, 25), (3, 45), (4, 25), (5, 5)],
}

# ---------- ШРИФТЫ С ФОЛБЭКОМ ----------
def get_font(size, bold=False):
    """
    Возвращает шрифт с осмысленным фолбэком.
    Пробует системные в порядке надёжности; если ни один не найден —
    встроенный шрифт pygame. Кириллица не «поедет» ни на одной системе.
    """
    pygame.font.init()
    names = ["arial", "segoeui", "verdana", "tahoma", "dejavusans"]
    available = set(pygame.font.get_fonts())
    for name in names:
        if name in available:
            return pygame.font.SysFont(name, size, bold=bold)
    return pygame.font.Font(None, size + (4 if bold else 0))


# ---------- ВРАГИ ----------
import json
import os

def load_enemy_types():
    file_path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "enemies.json")
    if not os.path.exists(file_path):
        print("ВНИМАНИЕ: enemies.json не найден!")
        return {}
    try:
        with open(file_path, "r", encoding="utf-8") as f:
            data = json.load(f)
    except (json.JSONDecodeError, IOError) as e:
        print(f"ОШИБКА чтения enemies.json: {e}")
        return {}
    for key in data:
        if "color" in data[key]:
            data[key]["color"] = tuple(data[key]["color"])
    if DEBUG:
        print(f"Загружено врагов: {len(data)}")
    return data

ENEMY_TYPES = load_enemy_types()

# ---------- РЕЦЕПТЫ ----------
RECIPES = {
    "mjoelnir": {
        "name": "Мьёльнир",
        "rune_types": ["Совело", "Совело", "Совело"],
        "rune_level": 1,
        "damage": 60,
        "range": 2.1,
        "attack_speed": 1.5,
        "color": (255, 220, 80),
        "effect": "chain_lightning",
        "chain_count": 3,
        "chain_falloff": [1.0, 0.6, 0.3],
        "chain_range": 1.8,
    },
    "fimbulwinter": {
        "name": "Фимбулвинтер",
        "rune_types": ["Иса", "Иса", "Иса"],
        "rune_level": 1,
        "damage": 20,                            # урон (было 40)
        "range": 1.8,                            # радиус (= радиус ауры)
        "attack_speed": 1.09,                    # скорость атаки
        "color": (120, 200, 255),                # цвет (голубой)
        "effect": "aura_slow",                   # эффект — аура + снаряд
        "aura_slow_factor": 0.7,                 # аура: замедление ×0.7
        "projectile_slow_factor": 0.6,           # снаряд: ×0.5
        "projectile_slow_duration": 90,         # снаряд: 2 сек
    },
    "jormungandr": {
        "name": "Яд Ёрмунганда",
        "rune_types": ["Эйваз", "Эйваз", "Эйваз"],
        "rune_level": 1,
        "damage": 15,
        "range": 2.1,
        "attack_speed": 1.20,
        "color": (120, 220, 120),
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
        "attack_speed": 1.1,
        "color": (190, 110, 230),
        "effect": "mark",
        "mark_duration": 180,
        "mark_damage_factor": 1.2,
    },
        "fire_shield": {
        "name": "Огненный щит",
        "rune_types": ["Уруз", "Эйваз", "Альгиз"],
        "rune_level": 2,
        "damage": 10,               # урон ауры в секунду (базовый)
        "range": 2.2,
        "attack_speed": 0,          # не стреляет
        "color": (255, 140, 60),
        "effect": "aura_damage",
    },
}

# ---------- ВОЛНЫ ----------
MAX_WAVES = 10
SPAWN_INTERVAL = 60
WAVE_SPAWN_INTERVALS = {2: 36, 4: 48, 6: 42, 10: 48}
ENEMY_HP_PER_WAVE = 0.04
ENEMY_SPEED_PER_WAVE = 0.015
SPEED_LEVELS = [1.0, 2.0, 3.0, 5.0]

# ---------- РЕЖИМЫ ----------
MODE_PLAYING = "playing"
MODE_CARD_SELECT = "card"
MODE_PAUSE = "pause"
MODE_WIN = "win"
MODE_LOSE = "lose"
MODE_RECIPES = "recipes"
MODE_PREPARE = "prepare"
MODE_SHOP = "shop"
MODE_INFO = "info"
MODE_SETTINGS = "settings"

# ---------- ЭФФЕКТЫ РУН ----------
RUNE_EFFECTS = {
    "Уруз":   "Урон по одной цели",
    "Иса":    "Замедление",
    "Эйваз":  "Яд",
    "Совело": "Быстрая стрельба",
    "Альгиз": "Аура скорости",
}

# ---------- АПГРЕЙДЫ ----------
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

MAX_TAVERN_HP_LIMIT = 999

# ---------- ВОЛНЫ ----------
def load_waves():
    file_path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "waves.json")
    if not os.path.exists(file_path):
        print("ВНИМАНИЕ: waves.json не найден!")
        return {}
    try:
        with open(file_path, "r", encoding="utf-8") as f:
            data = json.load(f)
    except (json.JSONDecodeError, IOError) as e:
        print(f"ОШИБКА чтения waves.json: {e}")
        return {}
    result = {}
    for key, value in data.items():
        result[int(key)] = value
    if DEBUG:
        print(f"Загружено волн: {len(result)}")
    return result

WAVES = load_waves()

# ============================================================
#  ОПИСАНИЯ ЭФФЕКТОВ (генерация из данных рецепта)
#  Чтобы изменить описание — меняй значение в RECIPES,
#  а не текст здесь. Всё подтянется автоматически.
# ============================================================

# Короткие названия эффектов (для панели выбора башни)
EFFECT_NAMES = {
    "chain_lightning": "Молния",
    "aura_slow":       "Аура холода + снаряд",
    "poison":          "Яд",
    "stun":            "Оглушение",
    "slow":            "Замедление",
    "splash":          "Урон по площади",
    "aura_damage":     "Огненная аура",
    "execute":         "Добивание",
    "mark":            "Руническая метка",
}

# Генераторы полных описаний — берут значения из самого рецепта
EFFECT_DESCRIPTIONS = {
    "chain_lightning": lambda r: (
        f"Молния по {r.get('chain_count', 3)} врагам "
        f"(откат {r.get('chain_falloff', [1.0, 0.6, 0.3])})"
    ),
    "aura_slow": lambda r: (
        f"Аура: замедление ×{r.get('aura_slow_factor', 0.7)}; "
        f"снаряд: ×{r.get('projectile_slow_factor', 0.6)} "
        f"на {r.get('projectile_slow_duration', 120) / 60:.1f} сек"
    ),
    "poison": lambda r: (
        f"Яд {r.get('poison_dps', 10)}/сек, "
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
        f"Огненная аура: {r.get('damage', 10)} урона/сек "
        f"в радиусе {r.get('range', 2.8)} клеток"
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
    """
    Возвращает полное описание эффекта рецепта.
    Если эффекта нет — "Обычный урон".
    """
    effect = recipe.get("effect")
    if effect and effect in EFFECT_DESCRIPTIONS:
        name = EFFECT_NAMES.get(effect, effect)
        return f"{name} — {EFFECT_DESCRIPTIONS[effect](recipe)}"
    return "Обычный урон"


def get_effect_short_name(recipe):
    """
    Возвращает короткое имя эффекта (для панели выбора башни).
    """
    effect = recipe.get("effect")
    if effect and effect in EFFECT_NAMES:
        return EFFECT_NAMES[effect]
    return "Обычный урон"
