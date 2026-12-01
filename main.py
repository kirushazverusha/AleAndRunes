# ============================================================
#  MAIN.PY — точка входа игры Ale & Runes
#  Версия 0.19.0 — хоткеи (Space, 1-5), клип урона/HP, шрифты get_font
# ============================================================

import pygame
import math
import random
import config

from config import (
    WIDTH, HEIGHT,
    GRID_SIZE, CELL,
    FIELD_SIZE, FIELD_X, FIELD_Y,
    HUD_TOP,
    UI_X, UI_Y, UI_W, UI_HEIGHT,
    STATS_X, STATS_Y, STATS_W, STATS_H,
    MINIMAP_X, MINIMAP_Y, MINIMAP_W, MINIMAP_H, MINIMAP_SIZE, MINIMAP_CELL,
    DEBUG_X, DEBUG_Y, DEBUG_W, DEBUG_H,
    TAVERN_X, TAVERN_Y,
    SPAWN_X, SPAWN_Y,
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
    CHECKPOINTS,
    UPGRADES,
    get_font,
)

from runes import (
    generate_hand,
    random_level,
    get_recipe_cells,
    find_available_recipe,
)

from enemies import Enemy, set_pygame_draw_funcs
from towers import Projectile, find_target
from floating_text import FloatingText
from logic import (
    is_path_valid,
    build_wave_queue,
    can_start_wave,
    create_recipe_tower,
)

import ui
import save
import meta


set_pygame_draw_funcs(pygame.draw.circle, pygame.draw.rect)


# ============================================================
#  ИНИЦИАЛИЗАЦИЯ PYGAME
# ============================================================
pygame.init()

save_data = save.load_save()

_fullscreen = save_data.get("settings", {}).get("fullscreen", False)

if _fullscreen:
    screen = pygame.display.set_mode((WIDTH, HEIGHT), pygame.FULLSCREEN)
else:
    screen = pygame.display.set_mode((WIDTH, HEIGHT))

pygame.display.set_caption("Ale & Runes — 0.19.0")
clock = pygame.time.Clock()
ui.init_ui()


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
        "wave_message": "",
        "wave_message_timer": 0,
        "wave_rewarded": False,
        "wave_in_progress": False,
        "error_message": "",
        "error_message_timer": 0,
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
        "shop_upgrades": list(UPGRADES.keys()),
        "hovered_shop": -1,
        "hovered_prepare": -1,
        "info_panel_open": False,
        "info_cell": None,
        "hovered_settings": -1,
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
def apply_damage_boost(st, amount=5):
    # Усиливаем руны
    for rune_type in st["rune_stats"]:
        for lvl in st["rune_stats"][rune_type]:
            stats = st["rune_stats"][rune_type][lvl]
            if "damage" in stats:
                stats["damage"] += amount
    # Усиливаем рецепты (они в state["recipe_stats"])
    if "recipe_stats" in st:
        for rkey in st["recipe_stats"]:
            if "damage" in st["recipe_stats"][rkey]:
                st["recipe_stats"][rkey]["damage"] += amount

def apply_range_boost(st, amount=0.5):
    for rune_type in st["rune_stats"]:
        for lvl in st["rune_stats"][rune_type]:
            stats = st["rune_stats"][rune_type][lvl]
            if "range" in stats:
                stats["range"] += amount


def apply_speed_boost(st, amount=10):
    for rune_type in st["rune_stats"]:
        for lvl in st["rune_stats"][rune_type]:
            stats = st["rune_stats"][rune_type][lvl]
            if "attack_speed" in stats:
                stats["attack_speed"] *= (1 + amount / 100)


def apply_tavern_heal(st, amount=25):
    st["tavern_hp"] = min(st["max_tavern_hp"], st["tavern_hp"] + amount)


def apply_tavern_regen(st, amount=5):
    st["tavern_regen"] += amount


def apply_max_hp(st, amount=20):
    st["max_tavern_hp"] = min(999, st["max_tavern_hp"] + amount)
    st["tavern_hp"] += amount


CARDS_POOL = [
    ("Ярость Уруза",    "+5 урона всем башням",             apply_damage_boost,  "permanent", 5),
    ("Взор Хеймдалля",  "+0.5 к радиусу башен",             apply_range_boost,   "permanent", 0.5),
    ("Скорость Совело", "+10% к скорости атаки башен",      apply_speed_boost,   "permanent", 10),
    ("Милость Фрейи",   "+25 HP таверны",                   apply_tavern_heal,   "instant",   25),
    ("Стойкость Асов",  "+5 HP регена после каждой волны",  apply_tavern_regen,  "permanent", 5),
    ("Щит Валгаллы",    "+20 к макс. HP таверны",           apply_max_hp,        "permanent", 20),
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
            dealt = damage * 0.5
            e.hp = max(0, e.hp - dealt)
            state["total_damage"] += dealt
            state["recipe_damage_stats"][recipe_key] = (
                state["recipe_damage_stats"].get(recipe_key, 0) + dealt
            )
            if e.hp <= 0: e.alive = False


# ============================================================
#  СТАРТ ВОЛНЫ
# ============================================================
def start_wave():
    if state["wave_number"] >= MAX_WAVES: return
    state["wave_number"] += 1
    state["spawn_queue"] = build_wave_queue(state["wave_number"])
    state["enemies_to_spawn"] = len(state["spawn_queue"])
    state["spawn_timer"] = 0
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
    from meta import get_extra_runes, get_rune_luck
    extra = get_extra_runes(save_data)
    luck = get_rune_luck(save_data)
    state["hand_runes"] = generate_hand(1, extra, luck)
    state["game_mode"] = MODE_PLAYING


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
        elif state["choice_panel_open"]:
            close_choice_panel()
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
def handle_click(event):
    global screen
    mx, my = pygame.mouse.get_pos()
    mode = state["game_mode"]

    # --- DEBUG-панель ---
    if state["debug_open"]:
        if my < HUD_TOP:
            pass
        elif mx > DEBUG_X:
            hovered = state.get("debug_hovered", -1)
            items = state.get("debug_items", [])
            if event.button == 1 and 0 <= hovered < len(items):
                state["debug_selected"] = items[hovered]
            return None

        if event.button == 1 and state["debug_selected"] is not None:
            if FIELD_Y <= my < FIELD_Y + FIELD_SIZE and mx < FIELD_X + FIELD_SIZE:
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
        if event.button == 1 and state["hovered_settings"] >= 0:
            action = ui.get_settings_buttons()[state["hovered_settings"]]["action"]
            if action == "fullscreen":
                fs = not save_data["settings"]["fullscreen"]
                save_data["settings"]["fullscreen"] = fs
                save.save_game(save_data)
                if fs:
                    screen = pygame.display.set_mode((WIDTH, HEIGHT), pygame.FULLSCREEN)
                else:
                    screen = pygame.display.set_mode((WIDTH, HEIGHT))
            elif action == "back":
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

            if FIELD_Y <= my < panel_y and mx < FIELD_X + FIELD_SIZE:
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
            field_bottom = FIELD_Y + FIELD_SIZE

            if state["info_panel_open"]:
                if my > panel_y:
                    info_cell = state["info_cell"]
                    rkey, cells = find_available_recipe(
                        state["placed_runes"],
                        selected_cell=info_cell,
                    )
                    available = []
                    if rkey and info_cell in cells:
                        available = [rkey]
                    if available:
                        rects = ui.get_info_recipe_rects(len(available))
                        for i, rect in enumerate(rects):
                            if rect.collidepoint(mx, my):
                                create_recipe_tower(available[i], cells,
                                                    state["placed_runes"],
                                                    state["tower_cooldowns"],
                                                    selected_cell=info_cell)
                                state["info_panel_open"] = False
                                state["info_cell"] = None
                                return None
                else:
                    pass

            if my > panel_y:
                for i in range(len(state["hand_runes"])):
                    x = UI_X + 20 + i * 80
                    y = panel_y + 35
                    if x <= mx <= x + 60 and y <= my <= y + 60:
                        if state["selected_rune_index"] == i:
                            state["selected_rune_index"] = -1
                        else:
                            state["selected_rune_index"] = i
                        break
                return None

            if field_top <= my < field_bottom and mx < FIELD_X + FIELD_SIZE:
                gx = (mx - FIELD_X) // CELL
                gy = (my - FIELD_Y) // CELL

                if (gx, gy) in CHECKPOINTS:
                    return None

                cell_data = state["placed_runes"].get((gx, gy))

                # --- Если в руке выбрана руна — ставим её ТОЛЬКО на стену ---
                if 0 <= state["selected_rune_index"] < len(state["hand_runes"]) and not state["tower_placed"]:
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
                        state["hand_runes"] = []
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
            if FIELD_Y <= my < FIELD_Y + FIELD_SIZE and mx < FIELD_X + FIELD_SIZE:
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
def update_logic():
    gs = state["game_speed"]

    if state["spawn_queue"] and state["enemies_to_spawn"] > 0:
        state["spawn_timer"] -= gs
        if state["spawn_timer"] <= 0:
            etype = state["spawn_queue"].pop(0)
            state["enemies"].append(Enemy(etype, state["placed_runes"]))
            state["enemies_to_spawn"] -= 1
            state["spawn_timer"] = SPAWN_INTERVAL

    for e in state["enemies"][:]:
        if not e.alive or e.hp <= 0:
            e.alive = False
            state["enemies"].remove(e)
            continue
        poison_tick = e.get_poison_tick(gs)
        if poison_tick > 0:
            e.hp -= poison_tick
            state["total_damage"] += poison_tick
            # Начисляем в правильный счётчик — руна или рецепт
            if e.poison_source_type == "recipe" and e.poison_source_key:
                k = e.poison_source_key
                state["recipe_damage_stats"][k] = (
                    state["recipe_damage_stats"].get(k, 0) + poison_tick
                )
            else:
                state["damage_stats"]["Эйваз"] += poison_tick
            if int(e.poison_timer) % 30 == 0:
                text = str(int(poison_tick * 30))
                state["floating_texts"].append(
                    FloatingText(e.x, e.y - 20, text, (120, 220, 120), duration=40)
                )
            if e.hp <= 0:
                e.alive = False
                state["enemies"].remove(e)
                continue
        reached = e.update(gs, state["placed_runes"])
        if not reached:
            state["tavern_hp"] = max(0, state["tavern_hp"] - 10)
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

            aura_by_level = {}
            for (ogx, ogy), odata in state["placed_runes"].items():
                if odata["type"] == "tower" and odata["rune"] == "Альгиз":
                    olvl = odata.get("level", 1)
                    if olvl in aura_by_level:
                        continue
                    oaura = state["rune_stats"]["Альгиз"][olvl].get("aura_attack_speed", 0)
                    dist = ((gx - ogx) ** 2 + (gy - ogy) ** 2) ** 0.5
                    if dist <= rng:
                        aura_by_level[olvl] = oaura
            aura_bonus = sum(aura_by_level.values())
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
                radius_px = rng * CELL
                aura_factor = recipe.get("aura_slow_factor", 0.7)
                for e in state["enemies"]:
                    if not e.alive:
                        continue
                    d = math.hypot(e.x - cx_aura, e.y - cy_aura)
                    if d <= radius_px:
                        e.apply_aura_slow(aura_factor)

            # --- ОГНЕННАЯ АУРА (Огненный щит) ---
            if recipe.get("effect") == "aura_damage":
                cx_aura = FIELD_X + gx * CELL + CELL // 2
                cy_aura = FIELD_Y + gy * CELL + CELL // 2
                radius_px = rng * CELL
                dps = dmg                                  # ← теперь из dmg (с бонусами)
                tick = dps / 60 * gs
                for e in state["enemies"]:
                    if not e.alive:
                        continue
                    d = math.hypot(e.x - cx_aura, e.y - cy_aura)
                    if d <= radius_px:
                        e.hp -= tick
                        state["total_damage"] += tick
                        state["recipe_damage_stats"][source_key] = (
                            state["recipe_damage_stats"].get(source_key, 0) + tick
                        )
                        e.burning_timer = 3
                        if e.hp <= 0:
                            e.alive = False
                # Башня не стреляет — пропускаем остаток цикла
                continue

        else:
            continue

        # --- Защита: башни без стрельбы ---
        if attack_speed <= 0:
            continue

        cd_max = int(60 / attack_speed)
        cd = state["tower_cooldowns"].get((gx, gy), 0)
        if cd > 0:
            state["tower_cooldowns"][(gx, gy)] = cd - gs
            continue

        cx = FIELD_X + gx * CELL + CELL // 2
        cy = FIELD_Y + gy * CELL + CELL // 2
        target = find_target(cx, cy, rng * CELL, state["enemies"])

        if target:
            # --- Мьёльнир: мгновенная молния ---
            if source_type == "recipe" and RECIPES[source_key].get("effect") == "chain_lightning":
                recipe = RECIPES[source_key]
                chain_count = recipe.get("chain_count", 3)
                falloff = recipe.get("chain_falloff", [1.0, 0.6, 0.3])
                chain_range_px = recipe.get("chain_range", 1.5) * CELL

                points = [(cx, cy)]
                points.append((int(target.x), int(target.y)))

                target.hp -= dmg
                damage_callback(dmg, source_type, source_key, target)
                if target.hp <= 0:
                    target.alive = False

                used = [target]
                current = target

                for i in range(1, chain_count):
                    next_target = None
                    next_dist = chain_range_px
                    for e in state["enemies"]:
                        if not e.alive or e in used:
                            continue
                        d = math.hypot(e.x - current.x, e.y - current.y)
                        if d < next_dist:
                            next_target = e
                            next_dist = d

                    if next_target is None:
                        break

                    chain_dmg = dmg * falloff[i]
                    next_target.hp -= chain_dmg
                    damage_callback(chain_dmg, source_type, source_key, next_target)

                    if next_target.hp <= 0:
                        next_target.alive = False

                    points.append((int(next_target.x), int(next_target.y)))
                    used.append(next_target)
                    current = next_target

                state["lightning_effects"].append({
                    "points": points,
                    "timer": 12,
                })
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

    if state["tavern_hp"] <= 0:
        meta.reward_after_run(state, save_data, won=False)
        state["game_mode"] = MODE_LOSE

    if state["wave_in_progress"] and state["enemies_to_spawn"] == 0 and not state["enemies"]:
        state["wave_in_progress"] = False
        if state["wave_number"] >= MAX_WAVES:
            meta.reward_after_run(state, save_data, won=True)
            state["game_mode"] = MODE_WIN
        elif not state["wave_rewarded"]:
            state["wave_rewarded"] = True
            if state["tavern_regen"] > 0:
                state["tavern_hp"] = min(state["max_tavern_hp"],
                                         state["tavern_hp"] + state["tavern_regen"])
            from meta import get_extra_runes, get_rune_luck
            extra = get_extra_runes(save_data)
            luck = get_rune_luck(save_data)
            state["hand_runes"] = generate_hand(state["wave_number"], extra, luck)
            state["selected_rune_index"] = -1
            state["walls_placed"] = 0
            state["tower_placed"] = False
            show_cards()


# ============================================================
#  ОТРИСОВКА ПОЛЯ
# ============================================================
def draw_field():
    """Рисует ТОЛЬКО поле."""
    # Фон поля + сетка + сияние
    ui.draw_field_background(screen)
    ui.draw_checkpoints(screen)

    # --- Таверна (красивая) ---
    tx = FIELD_X + TAVERN_X * CELL
    ty = FIELD_Y + TAVERN_Y * CELL
    import math as _m

    # Основа (стена)
    pygame.draw.rect(screen, (100, 50, 15), (tx + 2, ty + 20, CELL - 4, CELL - 22))
    # Крыша (треугольник)
    roof_points = [
        (tx + CELL // 2, ty + 3),
        (tx + 2, ty + 20),
        (tx + CELL - 2, ty + 20),
    ]
    pygame.draw.polygon(screen, (140, 60, 20), roof_points)
    pygame.draw.polygon(screen, (80, 30, 10), roof_points, 2)

    # Дверь
    door_w = CELL // 5
    door_h = CELL // 3
    pygame.draw.rect(screen, (60, 30, 10),
                     (tx + CELL // 2 - door_w // 2, ty + CELL - door_h - 5, door_w, door_h))

    # Окно (светится)
    win_size = CELL // 6
    pygame.draw.rect(screen, (255, 220, 150),
                     (tx + 8, ty + 28, win_size, win_size))

    # Труба (дым)
    chimney_x = tx + CELL - 15
    chimney_y = ty + 8
    pygame.draw.rect(screen, (80, 40, 15), (chimney_x, chimney_y, 6, 10))
    t_smoke = pygame.time.get_ticks() / 300.0
    for k in range(3):
        smoke_y = chimney_y - 5 - k * 6 - int(3 * _m.sin(t_smoke + k))
        smoke_size = 3 + k
        pygame.draw.circle(screen, (120, 120, 130),
                           (chimney_x + 3, smoke_y), smoke_size)

    # Факелы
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

    from runes import get_all_recipe_cells
    rkey, cells_to_highlight = find_available_recipe(state["placed_runes"])
    if rkey:
        cells_to_highlight = get_all_recipe_cells(rkey, state["placed_runes"])
    highlight_set = set(cells_to_highlight) if rkey else set()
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
            pygame.draw.circle(screen, color, (cx, cy), radius)
            pygame.draw.circle(screen, (255, 255, 255), (cx, cy), radius, 2)
            lvl = data.get("level", 1)
            lvl_s = font_lvl.render(str(lvl), True, (255, 255, 255))
            screen.blit(lvl_s, lvl_s.get_rect(center=(cx, cy)))

            if state["info_panel_open"] and state["info_cell"] == (gx, gy):
                stats = state["rune_stats"][data["rune"]][lvl]
                rng = stats["range"]
                range_px = int(rng * CELL)
                pygame.draw.circle(screen, (*color, 150), (cx, cy), range_px, 2)

        elif data["type"] == "recipe_tower":
            recipe = RECIPES[data["recipe"]]
            color = recipe["color"]
            pygame.draw.circle(screen, color, (cx, cy), radius + 2)
            pygame.draw.circle(screen, (255, 255, 255), (cx, cy), radius + 2, 3)
            letter = recipe["name"][0].upper()
            ls = font_lvl.render(letter, True, (255, 255, 255))
            screen.blit(ls, ls.get_rect(center=(cx, cy)))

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
            pygame.draw.circle(screen, COLOR_WALL, (cx, cy), radius)
            pygame.draw.circle(screen, COLOR_WALL_BORDER, (cx, cy), radius, 2)

    # --- Превью радиуса из DEBUG ---
    if state.get("debug_open") and state.get("debug_selected") is not None:
        mx, my = pygame.mouse.get_pos()
        if FIELD_Y <= my < FIELD_Y + FIELD_SIZE and mx < FIELD_X + FIELD_SIZE:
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
        if FIELD_Y <= my < FIELD_Y + FIELD_SIZE and mx < FIELD_X + FIELD_SIZE:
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
    ui.draw_snow(screen)

    # Враги
    for e in state["enemies"]:
        e.draw(screen)
    for ft in state["floating_texts"]:
        ft.draw(screen)
    for p in state["projectiles"]:
        p.draw(screen, pygame.draw.circle)

    # Молнии
    for le in state["lightning_effects"]:
        points = le["points"]
        for i in range(len(points) - 1):
            x1, y1 = points[i]
            x2, y2 = points[i + 1]
            mid_x = (x1 + x2) // 2 + random.randint(-15, 15)
            mid_y = (y1 + y2) // 2 + random.randint(-15, 15)
            pygame.draw.line(screen, (255, 255, 100), (x1, y1), (mid_x, mid_y), 3)
            pygame.draw.line(screen, (255, 255, 100), (mid_x, mid_y), (x2, y2), 3)
            pygame.draw.line(screen, (255, 255, 255), (x1, y1), (mid_x, mid_y), 1)
            pygame.draw.line(screen, (255, 255, 255), (mid_x, mid_y), (x2, y2), 1)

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
#  ГЛАВНЫЙ ЦИКЛ
# ============================================================
running = True
while running:
    clock.tick(60)

    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False
        elif event.type == pygame.KEYDOWN:
            handle_keydown(event)
        elif event.type == pygame.MOUSEBUTTONDOWN:
            result = handle_click(event)
            if result == "quit":
                running = False
        elif event.type == pygame.MOUSEWHEEL:
            if state["debug_open"]:
                mx, my = pygame.mouse.get_pos()
                if mx > DEBUG_X:
                    state["debug_scroll"] -= event.y * 30
                    if state["debug_scroll"] < 0:
                        state["debug_scroll"] = 0

    if state["game_mode"] in (MODE_PLAYING, MODE_RECIPES):
        update_logic()

    screen.fill(COLOR_BG)
    draw_field()

    if state["debug_open"]:
        hovered, items = ui.draw_debug_panel(
            screen, state["debug_scroll"], state["debug_selected"]
        )
        state["debug_hovered"] = hovered
        state["debug_items"] = items

    if state["info_panel_open"]:
        info_cell = state["info_cell"]
        rkey, cells = find_available_recipe(
            state["placed_runes"],
            selected_cell=info_cell,
        )
        available = []
        if rkey and info_cell in cells:
            available = [rkey]
        ui.draw_info_panel(
            screen, state["placed_runes"], state["info_cell"], state["rune_stats"],
            available_recipes=available, rune_summary="",
        )
    elif state["choice_panel_open"]:
        state["hovered_choice"] = ui.draw_tower_choice_panel(
            screen, state["choice_panel_recipes"], state["choice_panel_rune_summary"],
        )
    else:
        ui.draw_hand(
            screen, state["hand_runes"], state["selected_rune_index"],
            state["walls_placed"], state["max_walls"],
            state["tower_placed"], state["wave_in_progress"],
        )

    ui.draw_stats_panel(
        screen, state["damage_stats"],
        state["recipe_damage_stats"], state["total_damage"],
    )

    if state["game_mode"] in (MODE_PLAYING, MODE_RECIPES):
        ui.draw_minimap(
            screen, state["placed_runes"], state["enemies"], CHECKPOINTS,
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
        pygame.display.flip()
        continue
    if mode == MODE_SHOP:
        state["hovered_shop"] = ui.draw_shop_screen(
            screen, save_data, state["shop_upgrades"], save.get_upgrade_price
        )
        pygame.display.flip()
        continue
    if mode == MODE_SETTINGS:
        fs = save_data["settings"]["fullscreen"]
        state["hovered_settings"] = ui.draw_settings_screen(screen, fs)
        pygame.display.flip()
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

    pygame.display.flip()

pygame.quit()