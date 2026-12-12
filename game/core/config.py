# ============================================================
#  CONFIG.PY — системная конфигурация игры Ale & Runes
#  Расположение: game/core/config.py
# ============================================================

import os
import json
from functools import lru_cache
import pygame

# Корень проекта и пути к ресурсам (assets)
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
ASSETS_DIR = os.path.join(PROJECT_ROOT, "assets")
IMAGES_DIR = os.path.join(ASSETS_DIR, "images")
MUSIC_DIR = os.path.join(ASSETS_DIR, "music")
SOUNDS_DIR = os.path.join(ASSETS_DIR, "sounds")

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

# ---------- НИЖНЯЯ ПОЛОСА ----------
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

FIELD_AREA_X = HAND_W
FIELD_AREA_Y = HUD_TOP
FIELD_AREA_W = SIDEBAR_X - HAND_W           # 1480
FIELD_AREA_H = HEIGHT - HUD_TOP             # 1030

FIELD_X = FIELD_AREA_X + (FIELD_AREA_W - FIELD_W) // 2
FIELD_Y = FIELD_AREA_Y + (FIELD_AREA_H - FIELD_H) // 2

# ---------- СТАТИСТИКА И DEBUG ----------
STATS_X = SIDEBAR_X + 10
STATS_Y = HUD_TOP + 10
STATS_W = SIDEBAR_W - 20
STATS_H = 456
STATS_WIDTH = STATS_W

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
COLOR_BG = (17, 26, 38)
COLOR_GRID = (69, 87, 98)
COLOR_TAVERN = (139, 69, 19)
COLOR_TAVERN_ROOF = (200, 100, 30)
COLOR_SPAWN = (200, 50, 50)
COLOR_TEXT = (225, 225, 213)
COLOR_TEXT_DIM = (158, 171, 173)
COLOR_UI_BG = (27, 38, 48)
COLOR_HUD_BG = (22, 32, 42)
COLOR_STATS_BG = (29, 42, 51)
COLOR_HP_BG = (60, 20, 20)
COLOR_HP_FG = (80, 220, 80)
COLOR_WALL = (110, 110, 120)
COLOR_WALL_BORDER = (70, 70, 80)
COLOR_CARD_BG = (35, 49, 56)
COLOR_CARD_BORDER = (153, 133, 94)
COLOR_CARD_HOVER = (55, 73, 76)
COLOR_OVERLAY = (0, 0, 0, 180)
COLOR_SPEED = (150, 220, 150)
COLOR_ERROR = (240, 80, 80)
COLOR_HIGHLIGHT = (218, 183, 112)

COLOR_BTN_BG = (43, 57, 62)
COLOR_BTN_HOVER = (65, 82, 82)
COLOR_BTN_BORDER = (151, 132, 96)
COLOR_BTN_TEXT = (230, 225, 206)
COLOR_BTN_START = (150, 128, 79)
COLOR_BTN_START_HOVER = (202, 174, 106)
COLOR_BTN_DISABLED = (53, 61, 64)

# ---------- РЕЖИМЫ ИГРЫ ----------
MODE_PLAYING = "playing"
MODE_CARD_SELECT = "card"
MODE_PAUSE = "pause"
MODE_WIN = "win"
MODE_LOSE = "lose"
MODE_RECIPES = "recipes"
MODE_PREPARE = "prepare"
MODE_SHOP = "shop"
MODE_BESTIARY = "bestiary"
MODE_SETTINGS = "settings"
MODE_LOBBY = "lobby"
MODE_ACHIEVEMENTS = "achievements"


# ---------- ШРИФТЫ С ФОЛБЭКОМ ----------
@lru_cache(maxsize=32)
def get_font(size, bold=False):
    """Возвращает шрифт с поддержкой кириллицы и безопасным фолбэком."""
    pygame.font.init()
    names = ["arial", "segoeui", "verdana", "tahoma", "dejavusans"]
    available = set(pygame.font.get_fonts())
    for name in names:
        if name in available:
            return pygame.font.SysFont(name, size, bold=bold)
    return pygame.font.Font(None, size + (4 if bold else 0))


# ---------- ЗАГРУЗКА ВРАГОВ ИЗ ПАПКИ game/enemies/ ----------
def load_enemy_types():
    file_path = os.path.join(PROJECT_ROOT, "game", "enemies", "enemies.json")
    if not os.path.exists(file_path):
        print(f"ВНИМАНИЕ: {file_path} не найден!")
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
