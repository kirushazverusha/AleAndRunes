# ============================================================
#  MAIN.PY — точка входа игры Ale & Runes
#  Версия 0.25.4 —рецепты по составу поля, инфо-панель под статистикой
# ============================================================

import pygame
import ctypes
import math
import random
from game import config


from game.config import (
    WIDTH, HEIGHT,
    GRID_COLS, GRID_ROWS, CELL,
    FIELD_W, FIELD_H, FIELD_X, FIELD_Y,
    HUD_TOP,
    HAND_X, HAND_Y, HAND_W, HAND_H,
    UI_X, UI_Y, UI_W, UI_HEIGHT,
    STATS_X, STATS_Y, STATS_W, STATS_H,
    SIDEBAR_X,
    DEBUG_X, DEBUG_Y, DEBUG_W, DEBUG_H,
    TAVERN_X, TAVERN_Y,
    SPAWN_X, SPAWN_Y,
    WAVE_SPAWN_INTERVALS,
    MAX_WAVES, SPAWN_INTERVAL,
    SPEED_LEVELS,
    RUNE_STATS,
    RECIPES,
    RUNE_COLORS,
    ENEMY_TYPES,
    MODE_PLAYING, MODE_CARD_SELECT,
    MODE_PAUSE, MODE_WIN, MODE_LOSE,
    MODE_RECIPES, MODE_PREPARE, MODE_SHOP, MODE_SETTINGS,
    COLOR_BG, COLOR_TAVERN, COLOR_TAVERN_ROOF,
    COLOR_SPAWN, COLOR_WALL, COLOR_WALL_BORDER,
    COLOR_HIGHLIGHT, COLOR_TEXT,
    CHECKPOINTS,WAVES,
    UPGRADES,
    get_font,
)

from game.runes import (
    generate_hand,
    random_level,
    get_recipe_cells,
    find_available_recipe,
    get_all_recipe_cells,
)


from game.enemies import Enemy, set_pygame_draw_funcs
from game.towers import (Projectile, find_target,
                    apply_aura_slow, apply_aura_damage, fire_chain_lightning)
from game.floating_text import FloatingText
from game.logic import (
    is_path_valid,
    build_wave_queue,
    can_start_wave,
    create_recipe_tower,
)

from ui import ui
from game import save
from game import meta

from game.sound import SoundManager
from game.sprites_loader import (
    get_rune_sprite, get_sprite, get_enemy_sprite, get_tower_sprite,
)


# ============================================================
#  ИНИЦИАЛИЗАЦИЯ PYGAME
# ============================================================
pygame.init()

# DPI-awareness: без этого Windows при масштабе 125% растягивает окно,
# и оно вылезает за монитор — игрок видит только середину кадра.
def _enable_dpi_awareness():
    try:
        # 2 = PROCESS_PER_MONITOR_DPI_AWARE (Windows 8.1+)
        ctypes.windll.shcore.SetProcessDpiAwareness(2)
    except Exception:
        try:
            # старые Windows (8 и ниже)
            ctypes.windll.user32.SetProcessDPIAware()
        except Exception:
            pass

_enable_dpi_awareness()


save_data = save.load_save()


# ============================================================
#  ДИСПЛЕЙ: полный экран и разрешение окна
#  Игра всегда рисует в логический холст WIDTH×HEIGHT,
#  а end_frame() растягивает готовый кадр на реальное окно.
#  Так разрешение меняется без правки всех координат игры.
# ============================================================
RESOLUTIONS = [
    ("3440x1440", 3440, 1440),   # ультраширокий
    ("2560x1440", 2560, 1440),
    ("1920x1440", 1920, 1440),   # 4:3, с полями по бокам
    ("1920x1200", 1920, 1200),   # 16:10, с полями
    ("1920x1080", 1920, 1080),
    ("1680x1050", 1680, 1050),   # 16:10
    ("1600x1200", 1600, 1200),   # 4:3
    ("1600x1024", 1600, 1024),
    ("1600x900", 1600, 900),
    ("1440x1080", 1440, 1080),   # 4:3
    ("1440x900", 1440, 900),     # 16:10
    ("1366x768", 1366, 768),
    ("1360x768", 1360, 768),
]

# Размер рабочего стола — захватываем ДО первого set_mode,
# помечаем совпадающее разрешение как рекомендуемое
_desktop_info = pygame.display.Info()
DESKTOP_SIZE = (_desktop_info.current_w, _desktop_info.current_h)


def get_resolution_labels():
    """Метки разрешений для списка; совпадающее с рабочим столом — «рекомендуется»."""
    labels = []
    for label, w, h in RESOLUTIONS:
        if (w, h) == DESKTOP_SIZE:
            labels.append(f"{label}  (рекомендуется)")
        else:
            labels.append(label)
    return labels

real_screen = None        # реальная поверхность окна (её видно на мониторе)
logical_surface = None    # логический холст — в него рисует вся игра
is_fullscreen = False
resolution_index = 1


def init_display(fullscreen, res_idx):
    """Создать окно при старте игры. Возвращает логический холст для рисования."""
    global logical_surface
    logical_surface = pygame.Surface((WIDTH, HEIGHT))
    apply_display_mode(fullscreen, res_idx)
    return logical_surface


def apply_display_mode(fullscreen, res_idx):
    """Переключить режим окна. Полный экран — по размеру рабочего стола,
    окно — по выбранному разрешению из RESOLUTIONS."""
    global real_screen, is_fullscreen, resolution_index
    resolution_index = max(0, min(res_idx, len(RESOLUTIONS) - 1))
    is_fullscreen = fullscreen
    label, w, h = RESOLUTIONS[resolution_index]
    if fullscreen:
        # Пробуем переключить монитор на выбранное разрешение;
        # если монитор его не принял (или режим недоступен) — полный экран рабочего стола
        try:
            real_screen = pygame.display.set_mode((w, h), pygame.FULLSCREEN)
            if tuple(real_screen.get_size()) != (w, h):
                real_screen = pygame.display.set_mode(DESKTOP_SIZE, pygame.FULLSCREEN)
                print(f"[Display] Режим {w}x{h} не поддерживается — "
                      f"фулскрин {DESKTOP_SIZE[0]}x{DESKTOP_SIZE[1]}")
        except Exception:
            real_screen = pygame.display.set_mode(DESKTOP_SIZE, pygame.FULLSCREEN)
    else:
        # Окно не может быть больше рабочего стола — иначе Windows его обрежет
        dw, dh = DESKTOP_SIZE
        if w > dw or h > dh:
            print(f"[Display] Окно {w}x{h} больше рабочего стола "
                  f"{dw}x{dh} — уменьшаю")
            w, h = min(w, dw), min(h, dh)
        real_screen = pygame.display.set_mode((w, h))
    w, h = real_screen.get_size()
    print(f"[Display] {'Полный экран' if fullscreen else 'Окно'} {w}x{h} "
          f"(рабочий стол {DESKTOP_SIZE[0]}x{DESKTOP_SIZE[1]})")


def get_frame_rect():
    """Прямоугольник (x, y, w, h), куда вписывается кадр в окне."""
    w, h = real_screen.get_size()
    scale = min(w / WIDTH, h / HEIGHT)
    tw, th = int(WIDTH * scale), int(HEIGHT * scale)
    return ((w - tw) // 2, (h - th) // 2, tw, th)


def end_frame():
    """Завершить кадр: растянуть логический холст на окно и показать.
    Вызывается вместо end_frame()."""
    if real_screen is None or logical_surface is None:
        return
    ox, oy, tw, th = get_frame_rect()
    if (tw, th) == (WIDTH, HEIGHT):
        frame = logical_surface          # масштаб 1:1 — smoothscale не нужен
    else:
        frame = pygame.transform.smoothscale(logical_surface, (tw, th))
    real_screen.fill((0, 0, 0))          # чёрные поля, если пропорции другие
    real_screen.blit(frame, (ox, oy))
    pygame.display.flip()


def window_to_logical(pos):
    """Перевести координаты мыши из окна в координаты игры (с клипом по краям)."""
    if real_screen is None:
        return pos
    ox, oy, tw, th = get_frame_rect()
    if tw == 0 or th == 0:
        return (0, 0)
    x, y = pos
    lx = max(0, min(WIDTH - 1, int((x - ox) * WIDTH / tw)))
    ly = max(0, min(HEIGHT - 1, int((y - oy) * HEIGHT / th)))
    return (lx, ly)


_fullscreen = save_data.get("settings", {}).get("fullscreen", False)
_resolution_idx = save_data.get("settings", {}).get("resolution", 1)

# screen — логический холст; реальное окно создаёт apply_display_mode внутри
screen = init_display(_fullscreen, _resolution_idx)

# Подменяем pygame.mouse.get_pos: все проверки ховера в ui.py получат
# координаты уже в логической системе — править ui.py построчно не нужно
_orig_mouse_pos = pygame.mouse.get_pos
def _logical_mouse_pos():
    return window_to_logical(_orig_mouse_pos())
pygame.mouse.get_pos = _logical_mouse_pos

pygame.display.set_caption("Ale & Runes — 0.25.4")

clock = pygame.time.Clock()
ui.init_ui()
sound = SoundManager()   # глобальный модуль звука — виден во всех функциях файла
# Громкость из сохранения (если ключей ещё нет — берём дефолт)
sound.set_music_volume(save_data.get("settings", {}).get("music_volume", 0.5))
sound.set_sfx_volume(save_data.get("settings", {}).get("sfx_volume", 0.8))

# ============================================================
#  НАЧАЛЬНОЕ СОСТОЯНИЕ
# ============================================================
def make_initial_state():
    return {
        "placed_runes": {},
        "hand_runes": [],
        "selected_rune_index": -1,
        "walls_placed": 0,
        "tower_placed": False,
        "max_walls": 5,
        "tavern_hp": 100,
        "max_tavern_hp": 100,
        "tavern_regen": 0,
        "enemies": [],
        "projectiles": [],
        "splash_effects": [],
        "floating_texts": [],
        "lightning_effects": [],
        "tower_cooldowns": {},
        "damage_stats": {"Уруз": 0, "Иса": 0, "Эйваз": 0, "Совело": 0, "Альгиз": 0},
        "recipe_damage_stats": {},
        "total_damage": 0,
        "wave_number": 0,
        "enemies_to_spawn": 0,
        "spawn_queue": [],
        "spawn_timer": 0,
        "spawn_interval": SPAWN_INTERVAL,
        "wave_message": "",
        "wave_message_timer": 0,
        "wave_rewarded": False,
        "wave_in_progress": False,
        "error_message": "",
        "error_message_timer": 0,
        "tavern_flash": 0.0,
        "wave_log": [],
        "wave_total": 0,
        "wave_tavern_damage": 0,
        "game_speed": 1.0,
        "speed_level_index": 0,
        "game_mode": MODE_PLAYING,
        "active_cards": [],
        "hovered_hud_button": -1,
        "hovered_menu_button": -1,
        "hovered_end_button": -1,
        "hovered_card": -1,
        "rune_stats": {t: {l: dict(v) for l, v in levels.items()}
                       for t, levels in RUNE_STATS.items()},
        "recipe_stats": {k: dict(v) for k, v in RECIPES.items()},
        "choice_panel_open": False,
        "choice_panel_cells": [],
        "choice_panel_selected": None,
        "choice_panel_recipes": [],
        "choice_panel_rune_summary": "",
        "hovered_choice": -1,
        "meta_bonuses": {},
        "card_bonuses": {},
        "shop_upgrades": list(UPGRADES.keys()),
        "hovered_shop": -1,
        "hovered_prepare": -1,
        "info_panel_open": False,
        "info_cell": None,
        "hovered_settings": -1,
        "settings_from": "menu",    # откуда открыты настройки: "menu" или "pause"
        "volume_drag": None,        # какой ползунок тянут: "music" / "sfx" / None
        "resolution_open": False,   # открыт ли выпадающий список разрешений
        "resolution_scroll": 0,     # прокрутка выпадающего списка (индекс первого видимого пункта)
        "debug_open": False,
        "debug_scroll": 0,
        "debug_selected": None,
        "debug_hovered": -1,
        "debug_items": [],
    }


state = make_initial_state()
state["hand_runes"] = []
state["game_mode"] = MODE_PREPARE


# ============================================================
#  КАРТОЧКИ БОНУСОВ
# ============================================================
def _card_delta(st, key, requested, cap):
    bonuses = st.setdefault("card_bonuses", {})
    current = bonuses.get(key, 0)
    delta = max(0, min(requested, cap - current))
    bonuses[key] = current + delta
    return delta


def apply_damage_boost(st, amount=3):
    delta = _card_delta(st, "damage_percent", amount, 15)
    # Усиливаем руны
    for rune_type in st["rune_stats"]:
        for lvl in st["rune_stats"][rune_type]:
            stats = st["rune_stats"][rune_type][lvl]
            if "damage" in stats:
                stats["damage"] = max(1, int(stats["damage"] * (1 + delta / 100)))
    # Усиливаем рецепты (они в state["recipe_stats"])
    if "recipe_stats" in st:
        for rkey in st["recipe_stats"]:
            if "damage" in st["recipe_stats"][rkey]:
                st["recipe_stats"][rkey]["damage"] = max(
                    1, int(st["recipe_stats"][rkey]["damage"] * (1 + delta / 100))
                )

def apply_range_boost(st, amount=0.2):
    delta = _card_delta(st, "range", amount, 0.6)
    for rune_type in st["rune_stats"]:
        for lvl in st["rune_stats"][rune_type]:
            stats = st["rune_stats"][rune_type][lvl]
            if "range" in stats:
                stats["range"] += delta
    for recipe in st.get("recipe_stats", {}).values():
        if "range" in recipe:
            recipe["range"] += delta


def apply_speed_boost(st, amount=4):
    delta = _card_delta(st, "speed_percent", amount, 20)
    multiplier = 1 + delta / 100
    for rune_type in st["rune_stats"]:
        for lvl in st["rune_stats"][rune_type]:
            stats = st["rune_stats"][rune_type][lvl]
            if "attack_speed" in stats:
                stats["attack_speed"] *= multiplier
    for recipe in st.get("recipe_stats", {}).values():
        if "attack_speed" in recipe:
            recipe["attack_speed"] *= multiplier


def apply_tavern_heal(st, amount=15):
    st["tavern_hp"] = min(st["max_tavern_hp"], st["tavern_hp"] + amount)


def apply_tavern_regen(st, amount=2):
    delta = _card_delta(st, "tavern_regen", amount, 6)
    st["tavern_regen"] += delta


def apply_max_hp(st, amount=10):
    delta = _card_delta(st, "max_hp", amount, 30)
    st["max_tavern_hp"] = min(999, st["max_tavern_hp"] + delta)
    st["tavern_hp"] += delta


CARDS_POOL = [
    ("Ярость Уруза",    "+3% урона всем башням (лимит +15%)", apply_damage_boost,  "permanent", 3),
    ("Взор Хеймдалля",  "+0.2 к радиусу башен (лимит +0.6)", apply_range_boost,   "permanent", 0.2),
    ("Скорость Совело", "+4% к скорости атаки (лимит +20%)", apply_speed_boost,   "permanent", 4),
    ("Милость Фрейи",   "+15 HP таверны",                   apply_tavern_heal,   "instant",   15),
    ("Стойкость Асов",  "+2 HP регена после волны (лимит +6)", apply_tavern_regen,  "permanent", 2),
    ("Щит Валгаллы",    "+10 к макс. HP таверны (лимит +30)", apply_max_hp,        "permanent", 10),
]


def show_cards():
    state["active_cards"] = random.sample(CARDS_POOL, 3)
    state["game_mode"] = MODE_CARD_SELECT


def pick_card(index):
    if 0 <= index < len(state["active_cards"]):
        name, desc, func, ctype, amount = state["active_cards"][index]
        func(state, amount)
        print(f"Выбрана карта: {name} — {desc}")
    state["game_mode"] = MODE_PLAYING


# ============================================================
#  СТАТИСТИКА
# ============================================================
def damage_callback(damage, source_type, source_key, target=None):
    state["total_damage"] += damage
    if source_type == "rune":
        state["damage_stats"][source_key] += damage
    elif source_type == "recipe":
        state["recipe_damage_stats"][source_key] = (
            state["recipe_damage_stats"].get(source_key, 0) + damage
        )

    if target is not None:
        if source_type == "rune":
            if source_key == "Эйваз": color = (120, 220, 120)
            elif source_key == "Иса": color = (120, 180, 240)
            else: color = (255, 255, 255)
        else: color = (255, 220, 100)

        text = str(int(damage))
        state["floating_texts"].append(
            FloatingText(target.x, target.y - 20, text, color)
        )


def splash_callback(x, y, radius_cells, damage, recipe_key, exclude):
    radius_px = radius_cells * CELL
    for e in state["enemies"]:
        if not e.alive or e is exclude: continue
        d = math.hypot(e.x - x, e.y - y)
        if d <= radius_px:
            dealt = e.take_damage(damage * 0.5, "splash")
            state["total_damage"] += dealt
            state["recipe_damage_stats"][recipe_key] = (
                state["recipe_damage_stats"].get(recipe_key, 0) + dealt
            )
            if e.hp <= 0: e.alive = False

def aura_damage_callback(damage, *args):
    """Урон огненной ауры: статистика + редкие всплывающие цифры.
    Порядок аргументов из towers.py не известен точно, поэтому
    разбираем их по типам: строка 'recipe'/'rune' — тип источника,
    другая строка — ключ рецепта, объект с x/y — враг."""
    if not isinstance(damage, (int, float)):
        return
    state["total_damage"] += damage

    source_key = None
    target = None
    for a in args:
        if isinstance(a, str):
            if a in ("recipe", "rune"):
                continue          # это тип источника, не ключ
            source_key = a
        elif hasattr(a, "x") and hasattr(a, "y"):
            target = a

    if source_key:
        state["recipe_damage_stats"][source_key] = (
            state["recipe_damage_stats"].get(source_key, 0) + damage
        )

    if target is not None and random.random() < 0.15:
        state["floating_texts"].append(
            FloatingText(target.x, target.y - 20,
                         str(int(damage)), (255, 140, 60))
        )


# ============================================================
#  СТАРТ ВОЛНЫ
# ============================================================
def start_wave():
    if state["wave_number"] >= MAX_WAVES: return
    state["wave_number"] += 1
    state["spawn_queue"] = build_wave_queue(state["wave_number"])
    state["enemies_to_spawn"] = len(state["spawn_queue"])
    state["wave_total"] = len(state["spawn_queue"])
    state["wave_tavern_damage"] = 0
    state["spawn_timer"] = 0
    state["spawn_interval"] = WAVE_SPAWN_INTERVALS.get(
        state["wave_number"], SPAWN_INTERVAL
    )
    state["wave_message"] = f"Волна {state['wave_number']} / {MAX_WAVES}"
    state["wave_message_timer"] = 120
    state["wave_rewarded"] = False
    state["wave_in_progress"] = True
    state["selected_rune_index"] = -1


# ============================================================
#  ПЕРЕЗАПУСК
# ============================================================
def restart_game():
    global state
    state = make_initial_state()
    state["hand_runes"] = []
    state["game_mode"] = MODE_PREPARE


def start_new_run():
    global state
    state = make_initial_state()
    meta.apply_bonuses_to_state(state, save_data)
    from game.meta import get_extra_runes, get_rune_luck
    extra = get_extra_runes(save_data)
    luck = get_rune_luck(save_data)
    state["hand_runes"] = generate_hand(1, extra, luck)
    state["game_mode"] = MODE_PLAYING

def can_build_recipe(rkey, placed_runes):
    """True, если все руны рецепта стоят на поле: правильного типа,
    правильного уровня и в нужном количестве."""
    return bool(get_recipe_cells(rkey, placed_runes))
def get_available_recipes(cell, placed_runes):
    """Рецепты для клетки cell: руна клетки подходит рецепту по типу И уровню,
    остальные компоненты есть на поле."""
    data = placed_runes.get(cell)
    if not data or data.get("type") != "tower":
        return []
    out = []
    for rkey in RECIPES:
        if data["rune"] in RECIPES[rkey]["rune_types"]:
            cells = get_recipe_cells(rkey, placed_runes, selected_cell=cell)
            if cells:
                out.append(rkey)
    return out


# ============================================================
#  ПАНЕЛЬ ВЫБОРА БАШНИ
# ============================================================
def open_choice_panel(cells, selected_cell=None):
    available = []
    rune_types = []
    for cell in cells:
        data = state["placed_runes"].get(cell)
        if data and data["type"] == "tower":
            rune_types.append(data["rune"])

    for rkey, recipe in RECIPES.items():
        needed = list(recipe["rune_types"])
        for rt in rune_types:
            if rt in needed: needed.remove(rt)
        if not needed: available.append(rkey)

    counts = {}
    for rt in rune_types: counts[rt] = counts.get(rt, 0) + 1
    summary = "  ".join(f"{rt} ×{c}" for rt, c in counts.items())

    state["choice_panel_open"] = True
    state["choice_panel_cells"] = cells
    state["choice_panel_selected"] = selected_cell
    state["choice_panel_recipes"] = available
    state["choice_panel_rune_summary"] = summary
    state["selected_rune_index"] = -1


def close_choice_panel():
    state["choice_panel_open"] = False
    state["choice_panel_cells"] = []
    state["choice_panel_selected"] = None
    state["choice_panel_recipes"] = []
    state["choice_panel_rune_summary"] = ""
    state["hovered_choice"] = -1
    state["selected_rune_index"] = -1


# ============================================================
#  ОБРАБОТКА КЛАВИШ
# ============================================================
def handle_keydown(event):
    if event.key == pygame.K_ESCAPE:
        if state["info_panel_open"]:
            state["info_panel_open"] = False
            state["info_cell"] = None
        if state["choice_panel_open"]:
            close_choice_panel()
        elif state["game_mode"] == MODE_SETTINGS:
            if state.get("resolution_open"):
                state["resolution_open"] = False   # Esc сначала закрывает список
            elif state["settings_from"] == "pause":
                state["game_mode"] = MODE_PAUSE
            else:
                state["game_mode"] = MODE_PREPARE
        elif state["game_mode"] == MODE_RECIPES:
            state["game_mode"] = MODE_PLAYING
        elif state["game_mode"] == MODE_PAUSE:
            state["game_mode"] = MODE_PLAYING
        elif state["game_mode"] == MODE_PLAYING:
            if state["selected_rune_index"] >= 0:
                state["selected_rune_index"] = -1
            else:
                state["game_mode"] = MODE_PAUSE
        elif state["game_mode"] == MODE_SHOP:
            state["game_mode"] = MODE_PREPARE

    elif event.key == pygame.K_f:
        idx = (state["speed_level_index"] + 1) % len(SPEED_LEVELS)
        state["speed_level_index"] = idx
        state["game_speed"] = SPEED_LEVELS[idx]

    elif event.key == pygame.K_d:
        state["debug_open"] = not state["debug_open"]
        if not state["debug_open"]:
            state["debug_selected"] = None

    elif event.key == pygame.K_m:
        # Вкл/выкл всего звука (эффекты + музыка)
        enabled = sound.toggle()
        print(f"[Sound] {'ON' if enabled else 'OFF'}")

    elif event.key == pygame.K_SPACE:
        # Старт волны — как кнопка «Старт» (работает и в книге рецептов)
        if state["game_mode"] in (MODE_PLAYING, MODE_RECIPES):
            if can_start_wave(state["tower_placed"], state["wave_in_progress"],
                              state["enemies_to_spawn"], state["enemies"],
                              state["wave_number"], MAX_WAVES):
                start_wave()

    elif event.key in (pygame.K_1, pygame.K_2, pygame.K_3,
                       pygame.K_4, pygame.K_5):
        # Выбор руны из руки цифрами (повторное нажатие снимает выбор)
        if state["game_mode"] == MODE_PLAYING:
            idx = event.key - pygame.K_1  # K_1=0 ... K_5=4
            if 0 <= idx < len(state["hand_runes"]):
                if state["selected_rune_index"] == idx:
                    state["selected_rune_index"] = -1
                else:
                    state["selected_rune_index"] = idx


# ============================================================
#  ОБРАБОТКА КЛИКОВ
# ============================================================
def set_volume_from_mouse(slider, mouse_x):
    """Ставит громкость по позиции мыши на дорожке ползунка и пишет в сохранение."""
    rect = slider["rect"]
    value = (mouse_x - rect.x) / max(1, rect.w)   # 0.0 у левого края, 1.0 у правого
    value = max(0.0, min(1.0, value))             # клип: клик мимо дорожки = край
    if slider["action"] == "music":
        sound.set_music_volume(value)
        save_data["settings"]["music_volume"] = round(value, 2)
    else:
        sound.set_sfx_volume(value)
        save_data["settings"]["sfx_volume"] = round(value, 2)

def handle_click(event):
    global screen
    mx, my = pygame.mouse.get_pos()
    mode = state["game_mode"]

    # --- DEBUG-панель (полупрозрачный оверлей слева сверху) ---
    if state["debug_open"]:
        if pygame.Rect(DEBUG_X, DEBUG_Y, DEBUG_W, DEBUG_H).collidepoint((mx, my)):
            hovered = state.get("debug_hovered", -1)
            items = state.get("debug_items", [])
            if event.button == 1 and 0 <= hovered < len(items):
                state["debug_selected"] = items[hovered]
            return None

        if event.button == 1 and state["debug_selected"] is not None:
            if FIELD_Y <= my < FIELD_Y + FIELD_H and FIELD_X <= mx < FIELD_X + FIELD_W:

                gx = (mx - FIELD_X) // CELL
                gy = (my - FIELD_Y) // CELL
                sel = state["debug_selected"]

                # Нельзя на чекпоинт
                if (gx, gy) in CHECKPOINTS:
                    return None

                # Нужна клетка-стена (пустую нельзя, башню нельзя)
                cell_data = state["placed_runes"].get((gx, gy))
                if cell_data is None:
                    state["error_message"] = "Сначала поставь стену!"
                    state["error_message_timer"] = 90
                    return None
                if cell_data["type"] != "wall":
                    state["error_message"] = "Можно только на стену!"
                    state["error_message_timer"] = 90
                    return None

                # Ставим башню из debug на стену
                if sel["kind"] == "rune":
                    state["placed_runes"][(gx, gy)] = {
                        "type": "tower",
                        "rune": sel["rune"],
                        "level": sel["level"],
                    }
                    state["tower_cooldowns"][(gx, gy)] = 0
                    state["tower_placed"] = True
                elif sel["kind"] == "recipe":
                    state["placed_runes"][(gx, gy)] = {
                        "type": "recipe_tower",
                        "recipe": sel["rkey"],
                        "rune": None,
                        "level": 0,
                    }
                    state["tower_cooldowns"][(gx, gy)] = 0
                    state["tower_placed"] = True

                state["debug_selected"] = None
                return None

    # --- Подготовка ---
    if mode == MODE_PREPARE:
        if event.button == 1 and state["hovered_prepare"] >= 0:
            action = ui.get_prepare_buttons()[state["hovered_prepare"]]["action"]
            if action == "start_run": start_new_run()
            elif action == "shop": state["game_mode"] = MODE_SHOP
            elif action == "settings": state["game_mode"] = MODE_SETTINGS
            elif action == "quit": return "quit"
        return None

    # --- Лавка ---
    if mode == MODE_SHOP:
        if event.button == 1:
            back_btn = ui.get_shop_back_button()
            if back_btn["rect"].collidepoint(mx, my):
                state["game_mode"] = MODE_PREPARE
                return None
            if state["hovered_shop"] >= 0:
                ukey = state["shop_upgrades"][state["hovered_shop"]]
                if save.buy_upgrade(save_data, ukey):
                    if config.DEBUG:
                        print(f"Куплен апгрейд: {ukey}")
        return None

    # --- Настройки ---
    if mode == MODE_SETTINGS:
        if event.button == 1:
            res_labels = get_resolution_labels()

            # Выпадающий список разрешений открыт — он обрабатывается первым
            if state.get("resolution_open"):
                for item in ui.get_resolution_items(res_labels, scroll=state.get("resolution_scroll", 0)):
                    if item["rect"].collidepoint((mx, my)):
                        idx = item["idx"]
                        save_data["settings"]["resolution"] = idx
                        save.save_game(save_data)
                        # Применяем сразу — и в окне, и в полном экране
                        apply_display_mode(
                            save_data["settings"].get("fullscreen", False), idx
                        )
                        state["resolution_open"] = False
                        return None
                # Клик по кнопке или мимо списка — просто закрываем список
                state["resolution_open"] = False

            # Ползунки: клик по дорожке — начать перетаскивание
            for slider in ui.get_settings_sliders():
                area = slider["rect"].inflate(20, 40)   # расширенная зона клика
                if area.collidepoint((mx, my)):
                    state["volume_drag"] = slider["action"]
                    set_volume_from_mouse(slider, mx)
                    return None
            if state["hovered_settings"] >= 0:
                action = ui.get_settings_buttons()[state["hovered_settings"]]["action"]
                if action == "resolution":
                    # Открыть/закрыть выпадающий список
                    state["resolution_open"] = not state.get("resolution_open", False)
                elif action == "fullscreen":
                    fs = not save_data["settings"]["fullscreen"]
                    save_data["settings"]["fullscreen"] = fs
                    save.save_game(save_data)
                    apply_display_mode(fs, save_data["settings"].get("resolution", 1))
                elif action == "back":
                    # Возврат туда, откуда открыли настройки
                    if state["settings_from"] == "pause":
                        state["game_mode"] = MODE_PAUSE
                    else:
                        state["game_mode"] = MODE_PREPARE
        return None


    # --- Панель выбора башни ---
    if state["choice_panel_open"]:
        if event.button == 1:
            panel_y = UI_Y
            if my > panel_y:
                rects = ui.get_recipe_choice_rects(len(state["choice_panel_recipes"]))
                for i, rect in enumerate(rects):
                    if rect.collidepoint(mx, my):
                        rkey = state["choice_panel_recipes"][i]
                        cells = state["choice_panel_cells"]
                        selected_cell = state["choice_panel_selected"]
                        create_recipe_tower(rkey, cells, state["placed_runes"],
                                            state["tower_cooldowns"],
                                            selected_cell=selected_cell)
                        close_choice_panel()
                        return None
                return None

            if FIELD_Y <= my < panel_y and mx < FIELD_X + FIELD_W:
                gx = (mx - FIELD_X) // CELL
                gy = (my - FIELD_Y) // CELL
                rkey, cells = find_available_recipe(
                    state["placed_runes"],
                    selected_cell=(gx, gy),
                )
                if rkey and (gx, gy) in cells:
                    open_choice_panel(cells, selected_cell=(gx, gy))
                    return None
                if (gx, gy) in state["placed_runes"]:
                    close_choice_panel()
                    state["info_panel_open"] = True
                    state["info_cell"] = (gx, gy)
                    state["selected_rune_index"] = -1
                    return None
                close_choice_panel()
                return None
        return None

    # --- Пауза ---
    if mode == MODE_PAUSE:
        if event.button == 1 and state["hovered_menu_button"] >= 0:
            action = ui.get_menu_buttons()[state["hovered_menu_button"]]["action"]
            if action == "resume": state["game_mode"] = MODE_PLAYING
            elif action == "restart": start_new_run()
            elif action == "settings":
                state["settings_from"] = "pause"
                state["game_mode"] = MODE_SETTINGS
            elif action == "main_menu":
                meta.reward_after_run(state, save_data, won=False)
                restart_game()
            elif action == "quit": return "quit"
        return None

    # --- Победа/поражение ---
    if mode in (MODE_WIN, MODE_LOSE):
        if event.button == 1 and state["hovered_end_button"] >= 0:
            action = ui.get_end_buttons()[state["hovered_end_button"]]["action"]
            if action == "restart": restart_game()
            elif action == "quit": return "quit"
        return None

    # --- Карточки ---
    if mode == MODE_CARD_SELECT:
        if event.button == 1 and state["hovered_card"] >= 0:
            pick_card(state["hovered_card"])
        return None

    # --- Книга рецептов ---
    if mode == MODE_RECIPES:
        if event.button == 1:
            back_btn = ui.get_recipes_back_button()
            if back_btn["rect"].collidepoint(mx, my):
                state["game_mode"] = MODE_PLAYING
                return None
            if my < HUD_TOP and state["hovered_hud_button"] >= 0:
                action = ui.get_hud_buttons()[state["hovered_hud_button"]]["action"]
                if action == "recipes": state["game_mode"] = MODE_PLAYING
                elif action == "menu": state["game_mode"] = MODE_PAUSE
                elif action == "start":
                    if can_start_wave(state["tower_placed"], state["wave_in_progress"],
                                      state["enemies_to_spawn"], state["enemies"],
                                      state["wave_number"], MAX_WAVES):
                        start_wave()
                elif action == "speed":
                    idx = (state["speed_level_index"] + 1) % len(SPEED_LEVELS)
                    state["speed_level_index"] = idx
                    state["game_speed"] = SPEED_LEVELS[idx]
        return None

    # --- Игра ---
    if mode == MODE_PLAYING:
        # HUD
        if my < HUD_TOP:
            if event.button == 1 and state["hovered_hud_button"] >= 0:
                action = ui.get_hud_buttons()[state["hovered_hud_button"]]["action"]
                if action == "start":
                    if can_start_wave(state["tower_placed"], state["wave_in_progress"],
                                      state["enemies_to_spawn"], state["enemies"],
                                      state["wave_number"], MAX_WAVES):
                        start_wave()
                elif action == "menu": state["game_mode"] = MODE_PAUSE
                elif action == "recipes": state["game_mode"] = MODE_RECIPES
                elif action == "speed":
                    idx = (state["speed_level_index"] + 1) % len(SPEED_LEVELS)
                    state["speed_level_index"] = idx
                    state["game_speed"] = SPEED_LEVELS[idx]
            return None

        # ЛКМ
        if event.button == 1:
            panel_y = UI_Y
            field_top = FIELD_Y
            field_bottom = FIELD_Y + FIELD_H

            if state["info_panel_open"]:
                # --- Клик только по правому сайдбару ---
                if STATS_X <= mx < STATS_X + STATS_W and my > STATS_Y + STATS_H:
                    # Кнопки синей зоны
                    for btn in ui.get_info_buttons():
                        if event.button == 1 and btn["rect"].collidepoint((mx, my)):
                            cell = state["info_cell"]
                            data = state["placed_runes"].get(cell)
                            if btn["action"] == "delete" and data:
                                if data["type"] == "wall":
                                    state["walls_placed"] = max(0, state["walls_placed"] - 1)
                                else:
                                    state["tower_placed"] = False
                                del state["placed_runes"][cell]
                                state["info_panel_open"] = False
                                state["info_cell"] = None
                                return None
                            if btn["action"] == "target" and data and data["type"] in ("tower", "recipe_tower"):
                                modes = ["Авто", "Ближайший", "Сильнейший"]
                                cur = data.get("target_mode", "Авто")
                                data["target_mode"] = modes[(modes.index(cur) + 1) % len(modes)]
                                return None
                    # Карточки «можно собрать»
                    info_cell = state["info_cell"]
                    available = get_available_recipes(info_cell, state["placed_runes"])
                    if available:
                        rects = ui.get_info_recipe_rects(len(available))
                        for i, rect in enumerate(rects):
                            if rect.collidepoint(mx, my):
                                cells = get_recipe_cells(available[i],
                                                         state["placed_runes"],
                                                         selected_cell=info_cell)
                                if not cells:
                                    return None
                                create_recipe_tower(available[i], cells,

                                                    state["placed_runes"],
                                                    state["tower_cooldowns"],
                                                    selected_cell=info_cell)

                                state["info_panel_open"] = False
                                state["info_cell"] = None
                                return None
                    return None


            if mx < HAND_W:
                for i in range(len(state["hand_runes"])):
                    cx = HAND_X + 45
                    y = HAND_Y + 50 + i * 105
                    if cx - 30 <= mx <= cx + 30 and y <= my <= y + 90:
                        if state["selected_rune_index"] == i:
                            state["selected_rune_index"] = -1
                        else:
                            state["selected_rune_index"] = i
                        break
                return None

            if field_top <= my < field_bottom and mx < FIELD_X + FIELD_W:
                gx = (mx - FIELD_X) // CELL
                gy = (my - FIELD_Y) // CELL

                if (gx, gy) in CHECKPOINTS:
                    return None

                cell_data = state["placed_runes"].get((gx, gy))

                # --- Если в руке выбрана руна — ставим её ТОЛЬКО на стену ---
                placed_towers = sum(
                    1 for placed in state["placed_runes"].values()
                    if placed.get("type") in ("tower", "recipe_tower")
                )
                can_place_starting_tower = (
                    state["wave_number"] == 0 and placed_towers < 2
                )
                if (0 <= state["selected_rune_index"] < len(state["hand_runes"])
                        and (not state["tower_placed"] or can_place_starting_tower)):
                    # На стену
                    if cell_data is not None and cell_data["type"] == "wall":
                        rune = state["hand_runes"][state["selected_rune_index"]]
                        state["placed_runes"][(gx, gy)] = {
                            "type": "tower",
                            "rune": rune["type"],
                            "level": rune["level"],
                        }
                        state["tower_cooldowns"][(gx, gy)] = 0
                        state["tower_placed"] = True
                        state["hand_runes"].pop(state["selected_rune_index"])
                        state["selected_rune_index"] = -1
                        return None
                    # На башню — открываем инфо
                    elif cell_data is not None:
                        state["info_panel_open"] = True
                        state["info_cell"] = (gx, gy)
                        state["selected_rune_index"] = -1
                        return None
                    # На пустую — ничего (подсказка)
                    else:
                        state["error_message"] = "Сначала поставь стену!"
                        state["error_message_timer"] = 90
                        return None

                # --- Руна НЕ выбрана — открываем инфо (если занято) ---
                if cell_data is not None:
                    state["info_panel_open"] = True
                    state["info_cell"] = (gx, gy)
                    state["selected_rune_index"] = -1
                    return None

                # --- Пустая клетка, руна не выбрана ---
                state["info_panel_open"] = False
                state["info_cell"] = None
                return None

        # ПКМ — стена
        if event.button == 3:
            if FIELD_Y <= my < FIELD_Y + FIELD_H and FIELD_X <= mx < FIELD_X + FIELD_W:

                if state["walls_placed"] < state["max_walls"]:
                    gx = (mx - FIELD_X) // CELL
                    gy = (my - FIELD_Y) // CELL
                    if (gx, gy) in CHECKPOINTS:
                        state["error_message"] = "Нельзя на контрольную точку!"
                        state["error_message_timer"] = 90
                        return None
                    if (gx, gy) not in state["placed_runes"]:
                        if (gx, gy) != (TAVERN_X, TAVERN_Y) and (gx, gy) != (SPAWN_X, SPAWN_Y):
                            if is_path_valid(state["placed_runes"], extra_block=(gx, gy)):
                                state["placed_runes"][(gx, gy)] = {"type": "wall", "rune": "стена", "level": 0}
                                state["walls_placed"] += 1
                            else:
                                state["error_message"] = "Путь заблокирован!"
                                state["error_message_timer"] = 90
            return None

    return None


# ============================================================
#  ЛОГИКА
# ============================================================
def pick_target(cx, cy, range_px, enemies, mode="Авто"):
    """Выбор цели с учётом режима башни.
    Авто — как раньше (find_target); Ближайший — мин. дистанция;
    Сильнейший — максимум HP в радиусе."""
    in_range = [e for e in enemies
                if e.alive and math.hypot(e.x - cx, e.y - cy) <= range_px]
    if not in_range:
        return None
    if mode == "Ближайший":
        return min(in_range, key=lambda e: math.hypot(e.x - cx, e.y - cy))
    if mode == "Сильнейший":
        return max(in_range, key=lambda e: getattr(e, "hp", 0))
    return find_target(cx, cy, range_px, in_range)
def get_aura_bonus(cell, placed_runes):
    """Суммарный бонус скорости от Альгизов, чья аура накрывает клетку cell.
    Радиус ауры — собственный радиус Альгиза, один бонус на уровень."""
    data = placed_runes.get(cell)
    if not data or data.get("type") != "tower" or data["rune"] == "Альгиз":
        return 0.0
    gx, gy = cell
    bonus = 0.0
    seen_levels = set()
    for (ogx, ogy), odata in placed_runes.items():
        if odata.get("type") != "tower" or odata["rune"] != "Альгиз":
            continue
        olvl = odata.get("level", 1)
        if olvl in seen_levels:
            continue
        ostats = state["rune_stats"]["Альгиз"][olvl]
        aura_r = ostats.get("range", 0)
        if math.hypot(gx - ogx, gy - ogy) <= aura_r:
            seen_levels.add(olvl)
            bonus += ostats.get("aura_attack_speed", 0)
    return bonus

def update_logic(gs=None):
    if gs is None:
        gs = state["game_speed"]

    if state["spawn_queue"] and state["enemies_to_spawn"] > 0:
        state["spawn_timer"] -= gs
        if state["spawn_timer"] <= 0:
            etype = state["spawn_queue"].pop(0)
            state["enemies"].append(Enemy(
                etype, state["placed_runes"], state["wave_number"]
            ))
            state["enemies_to_spawn"] -= 1
            state["spawn_timer"] = state.get("spawn_interval", SPAWN_INTERVAL)

    for e in state["enemies"][:]:
        if not e.alive or e.hp <= 0:
            if (e.hp <= 0 and e.death_timer <= 0
                    and e.animation_state != "death"):
                e.start_death()
            if e.death_timer > 0:
                if not getattr(e, "death_sound_played", False):
                    sound.play("death", pygame.time.get_ticks())
                    e.death_sound_played = True
                e.update(gs, state["placed_runes"])
                continue
            state["enemies"].remove(e)
            continue
        poison_tick = e.get_poison_tick(gs)
        if poison_tick > 0:
            dealt_poison = e.take_damage(poison_tick, "poison")
            state["total_damage"] += dealt_poison
            # Начисляем в правильный счётчик — руна или рецепт
            if e.poison_source_type == "recipe" and e.poison_source_key:
                k = e.poison_source_key
                state["recipe_damage_stats"][k] = (
                    state["recipe_damage_stats"].get(k, 0) + dealt_poison
                )
            else:
                state["damage_stats"]["Эйваз"] += dealt_poison
            if int(e.poison_timer) % 30 == 0:
                text = str(int(dealt_poison * 30))
                state["floating_texts"].append(
                    FloatingText(e.x, e.y - 20, text, (120, 220, 120), duration=40)
                )
            if e.hp <= 0:
                e.alive = False
                continue
        reached = e.update(gs, state["placed_runes"])
        if not reached:
            state["tavern_hp"] = max(0, state["tavern_hp"] - 10)
            sound.play("tavern_hit", pygame.time.get_ticks())   # враг дошёл до таверны
            state["tavern_flash"] = 1.0                          # вспышка экрана
            state["wave_tavern_damage"] += 10
            state["enemies"].remove(e)


    for (gx, gy), data in list(state["placed_runes"].items()):
        if data["type"] == "tower":
            lvl = data.get("level", 1)
            rune_type = data["rune"]
            if rune_type == "Альгиз":
                continue
            stats = state["rune_stats"][rune_type][lvl]
            dmg = stats.get("damage", 0)
            rng = stats.get("range", 0)
            attack_speed = stats.get("attack_speed", 0)
            color = RUNE_COLORS[rune_type]
            source_type = "rune"
            source_key = rune_type

            aura_bonus = get_aura_bonus((gx, gy), state["placed_runes"])
            attack_speed = attack_speed * (1 + aura_bonus)


        elif data["type"] == "recipe_tower":
            recipe = state["recipe_stats"][data["recipe"]]   # ← берём из копии
            dmg = recipe["damage"]
            rng = recipe["range"]
            attack_speed = recipe["attack_speed"]
            color = recipe["color"]
            source_type = "recipe"
            source_key = data["recipe"]

            # --- АУРА ФИМБУЛВИНТЕРА ---
            if recipe.get("effect") == "aura_slow":
                cx_aura = FIELD_X + gx * CELL + CELL // 2
                cy_aura = FIELD_Y + gy * CELL + CELL // 2
                apply_aura_slow(cx_aura, cy_aura, rng * CELL,
                                recipe.get("aura_slow_factor", 0.7),
                                state["enemies"])

            # --- ОГНЕННАЯ АУРА (Огненный щит) ---
            if recipe.get("effect") == "aura_damage":
                cx_aura = FIELD_X + gx * CELL + CELL // 2
                cy_aura = FIELD_Y + gy * CELL + CELL // 2
                apply_aura_damage(cx_aura, cy_aura, rng * CELL, dmg,
                                  state["enemies"], aura_damage_callback,
                                  source_key, gs)
                # Башня не стреляет — пропускаем остаток цикла
                continue


        else:
            continue

        # Проклятие провидца снижает скорость атаки башни рядом с ним.
        tower_cx = FIELD_X + gx * CELL + CELL // 2
        tower_cy = FIELD_Y + gy * CELL + CELL // 2
        if any(
            e.alive and "hex" in getattr(e, "abilities", set())
            and math.hypot(e.x - tower_cx, e.y - tower_cy) <= 2 * CELL
            for e in state["enemies"]
        ):
            attack_speed *= min(
                e.hex_attack_factor for e in state["enemies"]
                if e.alive and "hex" in getattr(e, "abilities", set())
                and math.hypot(e.x - tower_cx, e.y - tower_cy) <= 2 * CELL
            )

        # --- Защита: башни без стрельбы ---
        if attack_speed <= 0:
            continue

        cd_max = int(60 / attack_speed)
        cd = state["tower_cooldowns"].get((gx, gy), 0)
        if cd > 0:
            state["tower_cooldowns"][(gx, gy)] = cd - gs
            continue

        cx = tower_cx
        cy = tower_cy
        target = pick_target(cx, cy, rng * CELL, state["enemies"],
                             data.get("target_mode", "Авто"))

        if target:
            # --- Мьёльнир: мгновенная молния ---
            if source_type == "recipe" and RECIPES[source_key].get("effect") == "chain_lightning":
                stats_r = state["recipe_stats"][source_key]
                fire_chain_lightning(
                    cx, cy, target, dmg, source_key,
                    state["enemies"], damage_callback,
                    state["lightning_effects"],
                    falloff=stats_r.get("chain_falloff", [1.0, 0.6, 0.3]),
                    chain_range_px=stats_r.get("chain_range", 1.5) * CELL,
                )
                sound.play("shot", pygame.time.get_ticks())
                state["tower_cooldowns"][(gx, gy)] = cd_max
                continue

            # --- Обычный снаряд ---
            new_proj = Projectile(cx, cy, target, color, dmg, source_type, source_key)
            if source_type == "rune":
                if source_key == "Иса":
                    new_proj.slow_factor = stats.get("slow_factor", 1.0)
                    new_proj.slow_duration = 120
                elif source_key == "Эйваз":
                    new_proj.poison_dps = stats.get("poison_dps", 0)
                    new_proj.poison_duration = 300
            sound.play("shot", pygame.time.get_ticks())
            state["projectiles"].append(new_proj)
            state["tower_cooldowns"][(gx, gy)] = cd_max

    for p in state["projectiles"][:]:
        alive = p.update(gs, state["enemies"], damage_callback, splash_callback,
                         lightning_list=state["lightning_effects"])
        if not alive:
            state["projectiles"].remove(p)

    for ft in state["floating_texts"][:]:
        ft.update(gs)
        if not ft.alive:
            state["floating_texts"].remove(ft)

    for le in state["lightning_effects"][:]:
        le["timer"] -= 1
        if le["timer"] <= 0:
            state["lightning_effects"].remove(le)

    if state["wave_message_timer"] > 0:
        state["wave_message_timer"] -= 1
    if state["error_message_timer"] > 0:
        state["error_message_timer"] -= 1
        state["tavern_flash"] = max(0.0, state.get("tavern_flash", 0.0) - 0.05)


    if state["tavern_hp"] <= 0:
        meta.reward_after_run(state, save_data, won=False)
        state["game_mode"] = MODE_LOSE
        sound.play("lose", pygame.time.get_ticks())

    if state["wave_in_progress"] and state["enemies_to_spawn"] == 0 and not state["enemies"]:
        state["wave_in_progress"] = False
        if state["wave_number"] >= MAX_WAVES:
            meta.reward_after_run(state, save_data, won=True)
            state["game_mode"] = MODE_WIN
            sound.play("win", pygame.time.get_ticks())
        elif not state["wave_rewarded"]:
            state["wave_rewarded"] = True
            sound.play("coin", pygame.time.get_ticks())   # «дзынь» за зачищенную волну
                        # --- Итог волны в лог ---
            breached = state["wave_tavern_damage"] // 10
            killed = state["wave_total"] - breached
            entry = f"Волна {state['wave_number']}: убито {killed}/{state['wave_total']}"
            if breached:
                entry += f", урон по таверне {state['wave_tavern_damage']}"
            state["wave_log"].append(entry)
            state["wave_log"] = state["wave_log"][-4:]
            if state["tavern_regen"] > 0:
                state["tavern_hp"] = min(state["max_tavern_hp"],
                                         state["tavern_hp"] + state["tavern_regen"])
            from game.meta import get_extra_runes, get_rune_luck
            extra = get_extra_runes(save_data)
            luck = get_rune_luck(save_data)
            state["hand_runes"] = generate_hand(state["wave_number"], extra, luck)
            print("[Рука]", [(r["type"], r["level"]) for r in state["hand_runes"]])
            state["selected_rune_index"] = -1
            state["walls_placed"] = 0
            state["tower_placed"] = False
            show_cards()

# ============================================================
#  ПОМОЩНИКИ UX
# ============================================================
def build_next_wave_text():
    """Состав следующей волны: «драугр ×8, волк ×4» или «БОСС: …»."""
    next_num = state["wave_number"] + 1
    if next_num > MAX_WAVES or next_num not in WAVES:
        return ""
    parts = []
    boss = None
    for etype, cnt in WAVES[next_num].items():
        if etype in ("hel", "dragon", "jotun"):
            boss = etype
        else:
            info = ENEMY_TYPES.get(etype, {})
            parts.append(f"{info.get('name', etype)} ×{cnt}")
    if boss:
        parts.append(f"БОСС: {ENEMY_TYPES.get(boss, {}).get('name', boss)}")
    return ", ".join(parts)


def _hand_slot_rects():
    """Прямоугольники слотов руки (совпадают с отрисовкой в ui.draw_hand)."""
    return [pygame.Rect(HAND_X + 45 - 33, HAND_Y + 50 + i * 105 - 7, 66, 92)
            for i in range(len(state["hand_runes"]))]


def any_hover_interactive():
    """True — курсор над интерактивным элементом (для руки)."""
    mxh, myh = pygame.mouse.get_pos()
    mode = state["game_mode"]
    checks = []
    if mode in (MODE_PLAYING, MODE_RECIPES):
        checks.append([b["rect"] for b in ui.get_hud_buttons()])
        checks.append(_hand_slot_rects())
        if FIELD_X <= mxh < FIELD_X + FIELD_W and FIELD_Y <= myh < FIELD_Y + FIELD_H:
            gxh = (mxh - FIELD_X) // CELL
            gyh = (myh - FIELD_Y) // CELL
            if (gxh, gyh) in state["placed_runes"]:
                return True
    if state.get("info_panel_open"):
        checks.append([b["rect"] for b in ui.get_info_buttons()])
        icell = state.get("info_cell")
        if icell and get_available_recipes(icell, state["placed_runes"]):
            checks.append(ui.get_info_recipe_rects(1))

    if state.get("choice_panel_open"):
        checks.append(ui.get_recipe_choice_rects(len(state["choice_panel_recipes"])))
    if mode == MODE_PAUSE:
        checks.append([b["rect"] for b in ui.get_menu_buttons()])
    if mode in (MODE_WIN, MODE_LOSE):
        checks.append([b["rect"] for b in ui.get_end_buttons()])
    return ui.any_hover(mxh, myh, checks)

# ============================================================
#  ОТРИСОВКА ПОЛЯ
# ============================================================
def draw_field():
    """Рисует ТОЛЬКО поле."""
    # Фон поля + сетка + сияние
    ui.draw_field_background(screen)
    ui.draw_checkpoints(screen)

    tx = FIELD_X + TAVERN_X * CELL
    ty = FIELD_Y + TAVERN_Y * CELL

    tavern_spr = get_sprite("tavern.png", (CELL, CELL))
    if tavern_spr:
        screen.blit(tavern_spr,
                    tavern_spr.get_rect(center=(tx + CELL // 2, ty + CELL // 2)))
    else:
        import math as _m
        # --- старая отрисовка (фолбэк) ---
        pygame.draw.rect(screen, (100, 50, 15), (tx + 2, ty + 20, CELL - 4, CELL - 22))
        roof_points = [
            (tx + CELL // 2, ty + 3),
            (tx + 2, ty + 20),
            (tx + CELL - 2, ty + 20),
        ]
        pygame.draw.polygon(screen, (140, 60, 20), roof_points)
        pygame.draw.polygon(screen, (80, 30, 10), roof_points, 2)
        door_w = CELL // 5
        door_h = CELL // 3
        pygame.draw.rect(screen, (60, 30, 10),
                         (tx + CELL // 2 - door_w // 2, ty + CELL - door_h - 5, door_w, door_h))
        win_size = CELL // 6
        pygame.draw.rect(screen, (255, 220, 150), (tx + 8, ty + 28, win_size, win_size))
        chimney_x = tx + CELL - 15
        chimney_y = ty + 8
        pygame.draw.rect(screen, (80, 40, 15), (chimney_x, chimney_y, 6, 10))
        t_smoke = pygame.time.get_ticks() / 300.0
        for k in range(3):
            smoke_y = chimney_y - 5 - k * 6 - int(3 * _m.sin(t_smoke + k))
            pygame.draw.circle(screen, (120, 120, 130),
                               (chimney_x + 3, smoke_y), 3 + k)
        for side in (-1, 1):
            fx = tx + CELL // 2 + side * (door_w // 2 + 5)
            fy = ty + CELL - door_h - 3
            t_flame = pygame.time.get_ticks() / 100.0 + side
            flame_size = 3 + int(1 * _m.sin(t_flame))
            pygame.draw.circle(screen, (255, 200, 80), (fx, fy), flame_size)
            pygame.draw.circle(screen, (255, 140, 40), (fx, fy), flame_size - 1)


    # HP таверны сверху
    hp_ratio = state["tavern_hp"] / state["max_tavern_hp"]
    hp_color = (200, 255, 200) if hp_ratio > 0.5 else \
               (255, 230, 100) if hp_ratio > 0.25 else (255, 100, 100)
    hp_surf = get_font(14, bold=True).render(
        str(state["tavern_hp"]), True, hp_color)
    screen.blit(hp_surf, hp_surf.get_rect(center=(tx + CELL // 2, ty - 8)))


    # Спавн
    sx = FIELD_X + SPAWN_X * CELL + CELL // 2
    sy = FIELD_Y + SPAWN_Y * CELL + CELL // 2
    pygame.draw.circle(screen, COLOR_SPAWN, (sx, sy), CELL // 5)

    highlight_set = set()
    for rkey in RECIPES:
        if can_build_recipe(rkey, state["placed_runes"]):
            highlight_set.update(get_all_recipe_cells(rkey, state["placed_runes"]))


    selected_cell = state.get("choice_panel_selected")
    info_cell = state.get("info_cell") if state.get("info_panel_open") else None
    pulse = int(3 + 3 * math.sin(pygame.time.get_ticks() / 200))
    font_lvl = get_font(16, bold=True)

    for (gx, gy), data in state["placed_runes"].items():
        cx = FIELD_X + gx * CELL + CELL // 2
        cy = FIELD_Y + gy * CELL + CELL // 2
        radius = CELL // 2 - 4

        if (gx, gy) in highlight_set:
            if (gx, gy) == selected_cell:
                pygame.draw.circle(screen, (255, 255, 100), (cx, cy), radius + 6 + pulse, 3)
                pygame.draw.circle(screen, (255, 255, 255), (cx, cy), radius + 4, 3)
            else:
                pygame.draw.circle(screen, COLOR_HIGHLIGHT, (cx, cy), radius + 4)
                pygame.draw.circle(screen, (255, 255, 200), (cx, cy), radius + 4, 2)

        if (gx, gy) == info_cell:
            pygame.draw.circle(screen, (255, 255, 255), (cx, cy), radius + 5, 3)

        if data["type"] == "tower":
            color = RUNE_COLORS[data["rune"]]
            lvl = data.get("level", 1)
            spr = get_tower_sprite(data["rune"], (CELL - 8, CELL - 8), lvl)
            if spr:
                screen.blit(spr, spr.get_rect(center=(cx, cy)))
            else:
                pygame.draw.circle(screen, color, (cx, cy), radius)
                pygame.draw.circle(screen, (255, 255, 255), (cx, cy), radius, 2)

            lvl_s = font_lvl.render(str(lvl), True, (255, 255, 255))
            badge_center = (cx + radius - 8, cy + radius - 8)
            pygame.draw.circle(screen, (28, 24, 34), badge_center, 10)
            screen.blit(lvl_s, lvl_s.get_rect(center=badge_center))

            if state["info_panel_open"] and state["info_cell"] == (gx, gy):
                stats = state["rune_stats"][data["rune"]][lvl]
                rng = stats["range"]
                range_px = int(rng * CELL)
                pygame.draw.circle(screen, (*color, 150), (cx, cy), range_px, 2)

        elif data["type"] == "recipe_tower":
            recipe = RECIPES[data["recipe"]]
            color = recipe["color"]
            spr = get_tower_sprite(data["recipe"], (CELL - 8, CELL - 8))
            if spr:
                screen.blit(spr, spr.get_rect(center=(cx, cy)))
            pygame.draw.circle(screen, color, (cx, cy), radius + 2, 2)

            # --- АУРА ФИМБУЛВИНТЕРА (постоянный круг) ---
            if recipe.get("effect") == "aura_slow":
                rng = recipe["range"]
                range_px = int(rng * CELL)
                # Полупрозрачный голубой круг — аура
                s = pygame.Surface((range_px * 2, range_px * 2), pygame.SRCALPHA)
                pygame.draw.circle(s, (120, 200, 255, 25), (range_px, range_px), range_px)
                pygame.draw.circle(s, (120, 200, 255, 80), (range_px, range_px), range_px, 2)
                screen.blit(s, (cx - range_px, cy - range_px))

                
                      
            # --- ОГНЕННАЯ АУРА (Огненный щит) ---
            if recipe.get("effect") == "aura_damage":
                rng = recipe["range"]
                range_px = int(rng * CELL)
                # Пульсирующий оранжевый круг
                pulse = int(30 + 15 * math.sin(pygame.time.get_ticks() / 200))
                s = pygame.Surface((range_px * 2, range_px * 2), pygame.SRCALPHA)
                pygame.draw.circle(s, (255, 140, 60, pulse), (range_px, range_px), range_px)
                pygame.draw.circle(s, (255, 200, 100, 120), (range_px, range_px), range_px, 2)
                screen.blit(s, (cx - range_px, cy - range_px))

            if state["info_panel_open"] and state["info_cell"] == (gx, gy):
                rng = recipe["range"]
                range_px = int(rng * CELL)
                pygame.draw.circle(screen, (*color, 150), (cx, cy), range_px, 2)

        else:
            wall_spr = get_sprite("wall.png", (CELL, CELL))
            if wall_spr:
                screen.blit(wall_spr, wall_spr.get_rect(center=(cx, cy)))
            else:
                pygame.draw.circle(screen, COLOR_WALL, (cx, cy), radius)
                pygame.draw.circle(screen, COLOR_WALL_BORDER, (cx, cy), radius, 2)


    # --- Превью радиуса из DEBUG ---
    if state.get("debug_open") and state.get("debug_selected") is not None:
        mx, my = pygame.mouse.get_pos()
        if FIELD_Y <= my < FIELD_Y + FIELD_H and FIELD_X <= mx < FIELD_X + FIELD_W:

            gx = (mx - FIELD_X) // CELL
            gy = (my - FIELD_Y) // CELL
            cx = FIELD_X + gx * CELL + CELL // 2
            cy = FIELD_Y + gy * CELL + CELL // 2

            sel = state["debug_selected"]
            if sel["kind"] == "rune":
                stats = state["rune_stats"][sel["rune"]][sel["level"]]
                rng = stats.get("range", 0)
                color = RUNE_COLORS[sel["rune"]]
            else:
                recipe = RECIPES[sel["rkey"]]
                rng = recipe["range"]
                color = recipe["color"]

            range_px = int(rng * CELL)
            temp = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
            pygame.draw.circle(temp, (*color, 150), (cx, cy), range_px, 2)
            screen.blit(temp, (0, 0))

    # --- Превью радиуса из руки ---
    if (state["selected_rune_index"] >= 0
        and state["selected_rune_index"] < len(state["hand_runes"])
        and not state["wave_in_progress"]
        and not state["choice_panel_open"]
        and not state["info_panel_open"]):
        mx, my = pygame.mouse.get_pos()
        if FIELD_Y <= my < FIELD_Y + FIELD_H and FIELD_X <= mx < FIELD_X + FIELD_W:

            gx = (mx - FIELD_X) // CELL
            gy = (my - FIELD_Y) // CELL
            rune = state["hand_runes"][state["selected_rune_index"]]
            lvl = rune["level"]
            stats = state["rune_stats"][rune["type"]][lvl]
            rng = stats["range"]
            range_px = int(rng * CELL)
            cx = FIELD_X + gx * CELL + CELL // 2
            cy = FIELD_Y + gy * CELL + CELL // 2
            color = RUNE_COLORS[rune["type"]]
            temp = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
            pygame.draw.circle(temp, (*color, 150), (cx, cy), range_px, 2)
            screen.blit(temp, (0, 0))

    # Снег поверх поля
    #ui.draw_snow(screen)

    # Враги (спрайт вместо кружка, с фолбэком)
    for e in state["enemies"]:
        try:
            etype = ""
            for attr in ("enemy_type", "etype", "type", "kind", "name"):
                v = getattr(e, attr, None)
                if isinstance(v, str) and v:
                    etype = v
                    break
            if not etype:
                for v in vars(e).values():
                    if isinstance(v, str) and v:
                        etype = v
                        break

            ex, ey = int(e.x), int(e.y)
            visual_size = max(48, min(82, int(getattr(e, "radius", 14) * 3.5)))
            animation = getattr(e, "animation_state", "idle")
            animation_frame = getattr(e, "animation_frame", 0)
            spr = get_enemy_sprite(
                etype, (visual_size, visual_size), animation, animation_frame
            )
            draw_y = ey
            if animation == "death":
                draw_y += int((18 - getattr(e, "death_timer", 0)) * 1.5)
                spr = spr.copy() if spr else None
                if spr:
                    spr.set_alpha(max(40, int(255 * e.death_timer / 18)))
            pygame.draw.ellipse(screen, (24, 25, 34),
                                (ex - visual_size // 3, draw_y + visual_size // 3,
                                 visual_size * 2 // 3, max(4, visual_size // 8)))
            if spr:
                screen.blit(spr, spr.get_rect(center=(ex, draw_y)))
            else:
                # Заглушка для врагов без спрайта (draugr, troll, dragon)
                r = CELL // 2 - 6
                pygame.draw.circle(screen, (170, 90, 110), (ex, ey), r)
                pygame.draw.circle(screen, (230, 170, 190), (ex, ey), r, 2)

            if getattr(e, "hit_flash_timer", 0) > 0:
                flash = pygame.Surface((visual_size, visual_size), pygame.SRCALPHA)
                pygame.draw.circle(flash, (255, 255, 255, 105),
                                   (visual_size // 2, visual_size // 2),
                                   max(8, visual_size // 3))
                screen.blit(flash, (ex - visual_size // 2, ey - visual_size // 2))

            # Полоска HP — общая для спрайтов и заглушки
            max_hp = getattr(e, "max_hp", None) or 1
            hp = max(0, getattr(e, "hp", 0))
            bar_w = max(32, visual_size - 4)
            bx = int(e.x) - bar_w // 2
            by = int(e.y) - visual_size // 2 - 8
            pygame.draw.rect(screen, (60, 60, 60), (bx, by, bar_w, 5))
            pygame.draw.rect(screen, (200, 60, 60),
                             (bx, by, int(bar_w * hp / max_hp), 5))

            # Лёд: голубая подсветка при замедлении
            slow_t = getattr(e, "slow_timer", 0)
            slow_d = getattr(e, "slow_duration", 0)
            if (isinstance(slow_t, (int, float)) and slow_t > 0) or \
               (isinstance(slow_d, (int, float)) and slow_d > 0):
                s = pygame.Surface((visual_size, visual_size), pygame.SRCALPHA)
                pygame.draw.circle(s, (120, 180, 255, 110),
                                   (visual_size // 2, visual_size // 2), visual_size // 2 - 2)
                screen.blit(s, (ex - visual_size // 2, ey - visual_size // 2))
            # Яд: зелёная подсветка при отравлении
            poi = getattr(e, "poison_timer", 0)
            if isinstance(poi, (int, float)) and poi > 0:
                s = pygame.Surface((visual_size, visual_size), pygame.SRCALPHA)
                pygame.draw.circle(s, (120, 220, 120, 110),
                                   (visual_size // 2, visual_size // 2), visual_size // 2 - 2)
                screen.blit(s, (ex - visual_size // 2, ey - visual_size // 2))
            if getattr(e, "mark_timer", 0) > 0:
                pygame.draw.circle(screen, (255, 190, 80),
                                   (ex, ey - visual_size // 2 + 2), 4)
            if "hex" in getattr(e, "abilities", set()):
                pygame.draw.circle(screen, (180, 90, 255),
                                   (ex, ey + visual_size // 2 - 2), 4)
            if getattr(e, "enraged", False):
                pygame.draw.circle(screen, (255, 90, 60),
                                   (ex, ey - visual_size // 2 + 2), 4)
        except Exception:
            if not getattr(e, "_draw_err_shown", False):
                import traceback
                traceback.print_exc()
                e._draw_err_shown = True
            try:
                pygame.draw.circle(screen, (255, 80, 80), (int(e.x), int(e.y)), 8)
            except Exception:
                pass

    # Снаряды
    for p in state["projectiles"]:
        p.draw(screen, pygame.draw.circle)


    # Молнии (цепная молния)
    for le in state["lightning_effects"]:
        pts = le.get("points") or le.get("segments") or []
        color = le.get("color", (255, 230, 120))

        if len(pts) >= 2:
            points = [(int(x), int(y)) for x, y in pts]
            pygame.draw.lines(screen, (80, 66, 120), False, points, 7)
            pygame.draw.lines(screen, color, False,
                              points, 3)

    # Всплывающие цифры урона
    for ft in state["floating_texts"]:
        ft.draw(screen)



    # Взрывы
    for s in state["splash_effects"][:]:
        alpha = int(180 * (s["timer"] / 12))
        radius = int(s["radius"] * (1 - s["timer"] / 24))
        if radius < 1:
            radius = 1
        surface = pygame.Surface((radius * 2, radius * 2), pygame.SRCALPHA)
        pygame.draw.circle(surface, (*s["color"], alpha), (radius, radius), radius)
        screen.blit(surface, (s["x"] - radius, s["y"] - radius))
        s["timer"] -= 1
        if s["timer"] <= 0:
            state["splash_effects"].remove(s)


# ============================================================
#  ДЕЛЬТА-ВРЕМЯ: логика синхронизируется с реальным временем.
#  Если кадр дольше 1/60 сек (просадка FPS), враги проходят
#  пропорционально больше пути — движение остаётся плавным.
# ============================================================
_last_frame_time = pygame.time.get_ticks()

def get_delta_frames():
    """Сколько «кадров 60 fps» реально прошло с прошлого кадра."""
    global _last_frame_time
    now = pygame.time.get_ticks()
    delta = (now - _last_frame_time) / (1000.0 / 60.0)
    _last_frame_time = now
    return max(0.25, min(3.0, delta))   # защита от микроскачков и пауз


# ============================================================
#  ГЛАВНЫЙ ЦИКЛ
# ============================================================
running = True
while running:
    clock.tick_busy_loop(60)   # точнее обычного tick — меньше дрожания
    delta_frames = get_delta_frames()

    for event in pygame.event.get():
        # Координаты мыши из окна -> в координаты игры (клики и движение)
        if event.type in (pygame.MOUSEBUTTONDOWN, pygame.MOUSEBUTTONUP, pygame.MOUSEMOTION):
            event.pos = window_to_logical(event.pos)

        if event.type == pygame.QUIT:
            running = False
        elif event.type == pygame.KEYDOWN:
            handle_keydown(event)
        elif event.type == pygame.MOUSEBUTTONDOWN:
            if event.button == 1:
                # Любой левый клик — короткий тик (анти-спам сам отсечёт частые)
                sound.play("click", pygame.time.get_ticks())
            result = handle_click(event)
            if result == "quit":
                running = False
        elif event.type == pygame.MOUSEMOTION:
            # Тянем ползунок громкости — громкость меняется на лету
            if state.get("volume_drag"):
                for slider in ui.get_settings_sliders():
                    if slider["action"] == state["volume_drag"]:
                        set_volume_from_mouse(slider, event.pos[0])
        elif event.type == pygame.MOUSEBUTTONUP:
            # Отпустили ползунок — запомнили громкость в save.json
            if event.button == 1 and state.get("volume_drag"):
                state["volume_drag"] = None
                save.save_game(save_data)        
        elif event.type == pygame.MOUSEWHEEL:
            if state["debug_open"]:
                mx, my = pygame.mouse.get_pos()
                if pygame.Rect(DEBUG_X, DEBUG_Y, DEBUG_W, DEBUG_H).collidepoint((mx, my)):
                    state["debug_scroll"] -= event.y * 30
                    if state["debug_scroll"] < 0:
                        state["debug_scroll"] = 0
            elif (state["game_mode"] == MODE_SETTINGS
                  and state.get("resolution_open")):
                # Прокрутка выпадающего списка разрешений
                max_scroll = max(0, len(RESOLUTIONS) - ui.DROPDOWN_VISIBLE)
                state["resolution_scroll"] = max(
                    0,
                    min(state.get("resolution_scroll", 0) - event.y, max_scroll),
                )
    # Музыка меню: играет вне боя (подготовка, лавка, настройки, пауза),
    # в бою — замолкает, чтобы не мешать
    sound.update_music(state["game_mode"] in (MODE_PREPARE, MODE_SHOP, MODE_SETTINGS, MODE_PAUSE))

    if state["game_mode"] in (MODE_PLAYING, MODE_RECIPES):
        update_logic(delta_frames * state["game_speed"])

    screen.fill(COLOR_BG)
    draw_field()

    # --- Тултип и превью радиуса при наведении на башню ---

    if (state["game_mode"] in (MODE_PLAYING, MODE_RECIPES)
            and not state["choice_panel_open"]
            and state["selected_rune_index"] < 0):
        mxh, myh = pygame.mouse.get_pos()
        if FIELD_X <= mxh < FIELD_X + FIELD_W and FIELD_Y <= myh < FIELD_Y + FIELD_H:
            gxh = (mxh - FIELD_X) // CELL
            gyh = (myh - FIELD_Y) // CELL
            hdata = state["placed_runes"].get((gxh, gyh))
            if hdata:
                ui.draw_range_preview(screen, (gxh, gyh), hdata, state["rune_stats"])
                ui.draw_tower_tooltip(screen, hdata, state["rune_stats"], mxh, myh)


    if state["debug_open"]:
        hovered, items = ui.draw_debug_panel(
            screen, state["debug_scroll"], state["debug_selected"]
        )
        state["debug_hovered"] = hovered
        state["debug_items"] = items

    if state["info_panel_open"]:
        available = get_available_recipes(state["info_cell"], state["placed_runes"])

        ui.draw_info_panel(
            screen, state["placed_runes"], state["info_cell"], state["rune_stats"],
            available_recipes=available, rune_summary="",
            aura_bonus=get_aura_bonus(state["info_cell"], state["placed_runes"]),
            recipe_stats=state["recipe_stats"],
        )

    if state["choice_panel_open"]:
        state["hovered_choice"] = ui.draw_tower_choice_panel(
            screen, state["choice_panel_recipes"], state["choice_panel_rune_summary"],
        )
    else:
        placed_tower_count = sum(
            1 for placed in state["placed_runes"].values()
            if placed.get("type") in ("tower", "recipe_tower")
        )
        ui.draw_hand(
            screen, state["hand_runes"], state["selected_rune_index"],
            state["walls_placed"], state["max_walls"],
            state["tower_placed"], state["wave_in_progress"],
            state["wave_number"], placed_tower_count,
        )
    if state["game_mode"] in (MODE_PLAYING, MODE_RECIPES) and not state["wave_in_progress"]:
        ui.draw_next_wave_banner(screen, build_next_wave_text())

    ui.draw_stats_panel(
        screen, state["damage_stats"],
        state["recipe_damage_stats"], state["total_damage"],
    )


    hud_state = {
        "wave_number": state["wave_number"],
        "max_waves": MAX_WAVES,
        "game_speed": state["game_speed"],
        "can_start": can_start_wave(
            state["tower_placed"], state["wave_in_progress"],
            state["enemies_to_spawn"], state["enemies"],
            state["wave_number"], MAX_WAVES
        ),
    }
    state["hovered_hud_button"] = ui.draw_hud_top(screen, hud_state)

    ui.draw_messages(
        screen, state["wave_message"], state["wave_message_timer"],
        state["error_message"], state["error_message_timer"],
    )

    mode = state["game_mode"]

    if mode == MODE_PREPARE:
        state["hovered_prepare"] = ui.draw_prepare_screen(screen, save_data["silver"])
        ui.set_hand_cursor(state["hovered_prepare"] >= 0)
        end_frame()
        continue

    if mode == MODE_SHOP:
        state["hovered_shop"] = ui.draw_shop_screen(
            screen, save_data, state["shop_upgrades"], save.get_upgrade_price
        )
        ui.set_hand_cursor(state["hovered_shop"] >= 0)
        end_frame()
        continue

    if mode == MODE_SETTINGS:
        fs = save_data["settings"]["fullscreen"]
        state["hovered_settings"] = ui.draw_settings_screen(
            screen, fs, sound.music_volume, sound.sfx_volume,
            dropdown_open=state.get("resolution_open", False),
            res_labels=get_resolution_labels(),
            dropdown_scroll=state.get("resolution_scroll", 0),
            res_idx=save_data["settings"].get("resolution", 1),
            resolution_name=RESOLUTIONS[save_data["settings"].get("resolution", 1)][0],
        )
        ui.set_hand_cursor(state["hovered_settings"] >= 0)
        end_frame()
        continue

    if mode == MODE_CARD_SELECT:
        state["hovered_card"] = ui.draw_cards(screen, state["active_cards"])
    elif mode == MODE_PAUSE:
        state["hovered_menu_button"] = ui.draw_pause_menu(screen)
    elif mode == MODE_RECIPES:
        ui.draw_recipes_overlay(
            screen, state["hand_runes"], state["placed_runes"], get_recipe_cells,
        )
    elif mode == MODE_WIN:
        state["hovered_end_button"] = ui.draw_end_screen(
            screen, True, state["wave_number"], MAX_WAVES,
            state["tavern_hp"], state["max_tavern_hp"],
            state["damage_stats"], state["recipe_damage_stats"], state["total_damage"],
        )
    elif mode == MODE_LOSE:
        state["hovered_end_button"] = ui.draw_end_screen(
            screen, False, state["wave_number"], MAX_WAVES,
            state["tavern_hp"], state["max_tavern_hp"],
            state["damage_stats"], state["recipe_damage_stats"], state["total_damage"],
        )
    ui.set_hand_cursor(any_hover_interactive())
    end_frame()

pygame.quit()
