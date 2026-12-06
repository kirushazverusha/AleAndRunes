# ============================================================
#  CONFIG.PY — системная конфигурация игры Ale & Runes
#  Экран, сетка, координаты UI, палитра цветов, загрузка JSON
# ============================================================

import os
import json
import pygame

# Подключаем правила матча и баланс башен (для обратной совместимости импортов)
from game.game_rules import (
    MAX_WAVES,
    SPAWN_INTERVAL,
    SPEED_LEVELS,
    MAX_TAVERN_HP_CAP as MAX_TAVERN_HP_LIMIT,
)
from game.towers_setup import (
    RUNE_COLORS,
    RUNE_EFFECTS,
    RUNE_STATS,
    RECIPES,
    EFFECT_NAMES,
    EFFECT_DESCRIPTIONS,
    get_effect_description,
    get_effect_short_name,
)

# Отладочный вывод: True — печатать служебные сообщения в консоль
DEBUG = False

# ---------- ОБЩИЕ РАЗМЕРЫ ОКНА ----------
WIDTH = 1920
HEIGHT = 1080
HUD_TOP = 50
FPS = 60

# ---------- САЙДБАР (правая колонка) ----------
SIDEBAR_W = 300
SIDEBAR_X = WIDTH - SIDEBAR_W               # 1620

# ---------- РУКА (вертикальная панель слева) ----------
HAND_X = 0
HAND_Y = HUD_TOP
HAND_W = 140
HAND_H = HEIGHT - HUD_TOP

# ---------- НИЖНЯЯ ПОЛОСА (всплывающие панели выбора башни) ----------
UI_X = HAND_W
UI_W = SIDEBAR_X - HAND_W                   # 1480
UI_HEIGHT = 50
UI_Y = HEIGHT - UI_HEIGHT                   # 1030

# ---------- ПОЛЕ (прямоугольная сетка 19x13) ----------
GRID_COLS = 19
GRID_ROWS = 13
CELL = 77
FIELD_W = GRID_COLS * CELL                  # 1463 px
FIELD_H = GRID_ROWS * CELL                  # 1001 px

# Область под поле — между рукой и сайдбаром, от HUD до низа экрана
FIELD_AREA_X = HAND_W
FIELD_AREA_Y = HUD_TOP
FIELD_AREA_W = SIDEBAR_X - HAND_W           # 1480
FIELD_AREA_H = HEIGHT - HUD_TOP             # 1030

# Автоматическое центрирование поля в рабочей области
FIELD_X = FIELD_AREA_X + (FIELD_AREA_W - FIELD_W) // 2
FIELD_Y = FIELD_AREA_Y + (FIELD_AREA_H - FIELD_H) // 2

# ---------- СТАТИСТИКА (сайдбар, верх) ----------
STATS_X = SIDEBAR_X + 10
STATS_Y = HUD_TOP + 10
STATS_W = SIDEBAR_W - 20
STATS_H = 560
STATS_WIDTH = STATS_W

# ---------- DEBUG (полупрозрачный оверлей слева сверху) ----------
DEBUG_X = 150
DEBUG_Y = HUD_TOP + 10
DEBUG_W = 300
DEBUG_H = 560

# ---------- ПОЗИЦИИ И ЧЕКПОИНТЫ ----------
TAVERN_X, TAVERN_Y = GRID_COLS - 1, GRID_ROWS - 1
SPAWN_X, SPAWN_Y = 2, 0

CHECKPOINTS = [
    (2, 2),
    (2, 6),
    (16, 6),
    (16, 2),
    (9, 2),
    (9, 10),
    (18, 12),   # таверна
]

# ---------- ЦВЕТА ----------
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

# ---------- РЕЖИМЫ ИГРЫ ----------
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

# ---------- ШАНСЫ УРОВНЕЙ РУН И БАЛАНС ВОЛН ----------
WAVE_LEVEL_CHANCES = {
    (1, 1):   [(1, 100)],
    (2, 3):   [(1, 98), (2, 2)],
    (4, 5):   [(1, 85), (2, 14), (3, 1)],
    (6, 7):   [(1, 65), (2, 28), (3, 7)],
    (8, 9):   [(1, 35), (2, 45), (3, 17), (4, 3)],
    (10, 99): [(2, 25), (3, 45), (4, 25), (5, 5)],
}

WAVE_SPAWN_INTERVALS = {2: 36, 4: 48, 6: 42, 10: 48}
ENEMY_HP_PER_WAVE = 0.04
ENEMY_SPEED_PER_WAVE = 0.015

# ---------- АПГРЕЙДЫ ЛАВКИ И НАГРАДЫ ----------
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


# ---------- ШРИФТЫ С ФОЛБЭКОМ ----------
def get_font(size, bold=False):
    """Возвращает шрифт с поддержкой кириллицы и безопасным фолбэком."""
    pygame.font.init()
    names = ["arial", "segoeui", "verdana", "tahoma", "dejavusans"]
    available = set(pygame.font.get_fonts())
    for name in names:
        if name in available:
            return pygame.font.SysFont(name, size, bold=bold)
    return pygame.font.Font(None, size + (4 if bold else 0))


# ---------- ЗАГРУЗКА ВРАГОВ ИЗ JSON ----------
def load_enemy_types():
    root_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    file_path = os.path.join(root_dir, "enemies.json")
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
