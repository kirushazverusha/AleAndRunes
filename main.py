# ============================================================
#  MAIN.PY — точка входа игры Ale & Runes
#  Чистый контроллер: окно, ввод, игровой цикл и координация модулей
# ============================================================

import pygame
import ctypes
import math
import random

from game.core.config import (
    WIDTH, HEIGHT, CELL,
    FIELD_W, FIELD_H, FIELD_X, FIELD_Y,
    HUD_TOP, HAND_W,
    UI_Y, STATS_X, STATS_Y, STATS_W, STATS_H,
    DEBUG_X, DEBUG_Y, DEBUG_W, DEBUG_H,
    TAVERN_X, TAVERN_Y, SPAWN_X, SPAWN_Y,
    ENEMY_TYPES, CHECKPOINTS,
    MODE_PLAYING, MODE_CARD_SELECT,
    MODE_PAUSE, MODE_WIN, MODE_LOSE,
    MODE_RECIPES, MODE_PREPARE, MODE_SHOP, MODE_BESTIARY, MODE_SETTINGS,
    COLOR_BG,
)
from game.core.game_rules import (
    MAX_WAVES, SPAWN_INTERVAL, WAVE_SPAWN_INTERVALS,
    SPEED_LEVELS, TAVERN_DAMAGE_PER_ENEMY,
    STARTING_TOWERS_LIMIT, TARGET_MODES, RESOLUTIONS,
    DIFFICULTY_MODES,
)
from game.core.state import GameState
from game.towers.towers_setup import RUNE_STATS, RECIPES, RUNE_COLORS, RUNE_COMBAT_PROPS
from game.towers.runes import (
    generate_hand, get_recipe_cells, find_available_recipe, get_merge_cells, reroll_hand_rune,
)
from game.towers.projectiles import Projectile
from game.towers.tower_effects import process_aura_tick
from game.core.pantheon import PATRON_GODS, WEATHER_EVENTS, apply_patron_to_state, roll_wave_weather
from game.core.combat_helpers import (
    damage_callback, splash_callback, aura_damage_callback,
    get_available_recipes, pick_target, get_aura_bonus, process_weather_tick,
)

from game.enemies.enemy import Enemy
from game.enemies.enemy_abilities import get_tower_debuff_factor

from game.waves.waves_setup import BOSS_TYPES, WAVE_CONFIG
from game.waves.wave_manager import (
    is_path_valid, build_wave_queue, can_start_wave, create_recipe_tower, merge_rune_towers,
)

from game.progression.cards_logic import show_cards, pick_card, should_show_cards
from game.progression import save, meta

from game.media.sound import SoundManager
from game.media.floating_text import FloatingText
from game.media.discord_rpc import DiscordRPC

from ui import ui, menu_screens
from ui.field_renderer import draw_field

from game.core.damage_stats import record_damage, get_aggregated_stats
from ui.damage_panel import draw_damage_panel, handle_damage_panel_click, PANEL_RECT


# ============================================================
#  ИНИЦИАЛИЗАЦИЯ ОКНА И PYGAME
# ============================================================
pygame.init()


def _enable_dpi_awareness():
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(2)
    except Exception:
        try:
            ctypes.windll.user32.SetProcessDPIAware()
        except Exception:
            pass


_enable_dpi_awareness()
save_data = save.load_save()

_desktop_info = pygame.display.Info()
DESKTOP_SIZE = (_desktop_info.current_w, _desktop_info.current_h)


def get_resolution_labels():
    return [
        f"{label}  (рекомендуется)" if (w, h) == DESKTOP_SIZE else label
        for label, w, h in RESOLUTIONS
    ]


real_screen = None
logical_surface = None
is_fullscreen = False
resolution_index = 1


def init_display(fullscreen, res_idx):
    global logical_surface
    logical_surface = pygame.Surface((WIDTH, HEIGHT))
    apply_display_mode(fullscreen, res_idx)
    return logical_surface


def apply_display_mode(fullscreen, res_idx):
    global real_screen, is_fullscreen, resolution_index
    resolution_index = max(0, min(res_idx, len(RESOLUTIONS) - 1))
    is_fullscreen = fullscreen
    _, w, h = RESOLUTIONS[resolution_index]
    if fullscreen:
        try:
            real_screen = pygame.display.set_mode((w, h), pygame.FULLSCREEN)
            if tuple(real_screen.get_size()) != (w, h):
                real_screen = pygame.display.set_mode(DESKTOP_SIZE, pygame.FULLSCREEN)
        except Exception:
            real_screen = pygame.display.set_mode(DESKTOP_SIZE, pygame.FULLSCREEN)
    else:
        dw, dh = DESKTOP_SIZE
        w, h = min(w, dw), min(h, dh)
        real_screen = pygame.display.set_mode((w, h))


def get_frame_rect():
    w, h = real_screen.get_size()
    scale = min(w / WIDTH, h / HEIGHT)
    tw, th = int(WIDTH * scale), int(HEIGHT * scale)
    return ((w - tw) // 2, (h - th) // 2, tw, th)


def end_frame():
    if real_screen is None or logical_surface is None:
        return
    ox, oy, tw, th = get_frame_rect()
    frame = (logical_surface if (tw, th) == (WIDTH, HEIGHT)
             else pygame.transform.smoothscale(logical_surface, (tw, th)))
    real_screen.fill((0, 0, 0))
    real_screen.blit(frame, (ox, oy))
    pygame.display.flip()


def window_to_logical(pos):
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
screen = init_display(_fullscreen, _resolution_idx)

_orig_mouse_pos = pygame.mouse.get_pos
pygame.mouse.get_pos = lambda: window_to_logical(_orig_mouse_pos())

pygame.display.set_caption("Ale & Runes")
clock = pygame.time.Clock()
ui.init_ui()

sound = SoundManager()
sound.set_music_volume(save_data.get("settings", {}).get("music_volume", 0.5))
sound.set_sfx_volume(save_data.get("settings", {}).get("sfx_volume", 0.8))

discord_rpc = DiscordRPC("1580316781854331043")  # <-- вставь сюда Application ID из Discord Developer Portal

# ============================================================
#  СОЗДАНИЕ И СБРОС СОСТОЯНИЯ ИГРЫ
# ============================================================
def make_initial_state():
    st = GameState()
    st.rune_stats = {t: {l: dict(v) for l, v in levels.items()}
                     for t, levels in RUNE_STATS.items()}
    st.recipe_stats = {k: dict(v) for k, v in RECIPES.items()}
    return st


state = make_initial_state()
def restart_game():
    global state
    prev_diff = getattr(state, "difficulty", "normal")
    prev_god = getattr(state, "patron_god", "none")
    state = make_initial_state()
    state.difficulty = prev_diff
    state.patron_god = prev_god
    state.game_mode = MODE_PREPARE

def start_new_run():
    global state
    prev_diff = getattr(state, "difficulty", "normal")
    prev_god = getattr(state, "patron_god", "none")
    state = make_initial_state()
    state.difficulty = prev_diff
    state.patron_god = prev_god
    meta.apply_bonuses_to_state(state, save_data)
    apply_patron_to_state(state)
    extra = meta.get_extra_runes(save_data)
    luck = meta.get_rune_luck(save_data) + state.bonus_rune_luck
    state.hand_runes = generate_hand(1, extra, luck)
    state.game_mode = MODE_PLAYING

# ============================================================
#  КОЛБЭКИ УРОНА И СТАРТ ВОЛНЫ
# ============================================================
def is_endless_mode():
    return DIFFICULTY_MODES.get(state.difficulty, {}).get("endless", False)

def start_wave():
    if not is_endless_mode() and state.wave_number >= MAX_WAVES:
        return
    state.wave_number += 1
    state.active_weather = roll_wave_weather()
    if state.active_weather:
        w_cfg = WEATHER_EVENTS.get(state.active_weather, {})
        state.weather_effect_timer = w_cfg.get("lightning_interval", 0.0)
    else:
        state.weather_effect_timer = 0.0

    state.spawn_queue = build_wave_queue(state.wave_number, override_wave=state.debug_override_wave)
    state.debug_override_wave = None
    state.enemies_to_spawn = len(state.spawn_queue)
    state.wave_total = len(state.spawn_queue)
    state.wave_tavern_damage = 0
    state.spawn_timer = 0
    state.spawn_interval = WAVE_SPAWN_INTERVALS.get(state.wave_number, SPAWN_INTERVAL)
    max_w_label = "∞" if is_endless_mode() else str(MAX_WAVES)
    state.wave_message = f"Волна {state.wave_number} / {max_w_label}"
    if state.active_weather:
        state.wave_message += f"  [{WEATHER_EVENTS[state.active_weather]['name']}]"
    state.wave_message_timer = 120
    state.wave_rewarded = False
    state.wave_in_progress = True
    state.selected_rune_index = -1

def open_choice_panel(cells, selected_cell=None):
    rune_types = [
        state.placed_runes[c]["rune"] for c in cells
        if c in state.placed_runes and state.placed_runes[c]["type"] == "tower"
    ]
    available = []
    for rkey, recipe in RECIPES.items():
        needed = list(recipe["rune_types"])
        for rt in rune_types:
            if rt in needed:
                needed.remove(rt)
        if not needed:
            available.append(rkey)

    counts = {}
    for rt in rune_types:
        counts[rt] = counts.get(rt, 0) + 1

    state.choice_panel_open = True
    state.choice_panel_cells = cells
    state.choice_panel_selected = selected_cell
    state.choice_panel_recipes = available
    state.choice_panel_rune_summary = "  ".join(f"{rt} ×{c}" for rt, c in counts.items())
    state.selected_rune_index = -1


def close_choice_panel():
    state.choice_panel_open = False
    state.choice_panel_cells = []
    state.choice_panel_selected = None
    state.choice_panel_recipes = []
    state.choice_panel_rune_summary = ""
    state.hovered_choice = -1
    state.selected_rune_index = -1
# ============================================================
#  ОБРАБОТКА ВВОДА (КЛАВИШИ И МЫШЬ)
# ============================================================
def handle_keydown(event):
    if event.key == pygame.K_ESCAPE:
        if state.debug_menu_open:
            state.debug_menu_open = False
            return
        if state.debug_open:
            state.debug_open = False
            state.debug_selected = None
            return
        if state.info_panel_open:
            state.info_panel_open = False
            state.info_cell = None
        if state.choice_panel_open:
            close_choice_panel()
        elif state.game_mode == MODE_CARD_SELECT:
            state.game_mode = MODE_PLAYING
        elif state.game_mode == MODE_SETTINGS:
            if state.resolution_open:
                state.resolution_open = False
            elif state.settings_from == "pause":
                state.game_mode = MODE_PAUSE
            else:
                state.game_mode = MODE_PREPARE
        elif state.game_mode in (MODE_RECIPES, MODE_PAUSE):
            state.game_mode = MODE_PLAYING
        elif state.game_mode == MODE_PLAYING:
            if state.selected_rune_index >= 0:
                state.selected_rune_index = -1
            else:
                state.game_mode = MODE_PAUSE
        elif state.game_mode == MODE_SHOP:
            state.game_mode = MODE_PREPARE
        elif state.game_mode == MODE_BESTIARY:
            if state.bestiary_wave_builder:
                state.bestiary_wave_builder = False
                state.game_mode = MODE_PLAYING
            elif state.bestiary_selected is not None:
                state.bestiary_selected = None
            else:
                state.game_mode = MODE_PREPARE

    elif event.key == pygame.K_f:
        state.speed_level_index = (state.speed_level_index + 1) % len(SPEED_LEVELS)
        state.game_speed = SPEED_LEVELS[state.speed_level_index]
    elif event.key == pygame.K_d:
        state.debug_open = not state.debug_open
        if not state.debug_open:
            state.debug_selected = None
    elif event.key == pygame.K_c:
        if state.game_mode == MODE_CARD_SELECT:
            state.game_mode = MODE_PLAYING
        elif state.game_mode in (MODE_PLAYING, MODE_RECIPES):
            show_cards(state)
    elif event.key == pygame.K_q:
        state.dmg_panel_open = not state.dmg_panel_open   # тоггл: Q — открыть/закрыть
        state.dmg_panel_scroll = 0                        # при каждом открытии скролл в начало
    elif event.key == pygame.K_r:
        if state.game_mode == MODE_PLAYING:
            state.recipes_scroll = 0
            state.game_mode = MODE_RECIPES
        elif state.game_mode == MODE_RECIPES:
            state.game_mode = MODE_PLAYING
    elif event.key == pygame.K_m:
        sound.toggle()
    elif event.key == pygame.K_SPACE:
        if state.game_mode in (MODE_PLAYING, MODE_RECIPES):
            if can_start_wave(state.tower_placed, state.wave_in_progress,
                              state.enemies_to_spawn, state.enemies,
                              state.wave_number, MAX_WAVES, endless=is_endless_mode()):
                start_wave()

    elif event.key in (pygame.K_1, pygame.K_2, pygame.K_3, pygame.K_4, pygame.K_5):
        if state.game_mode == MODE_PLAYING:
            idx = event.key - pygame.K_1
            if 0 <= idx < len(state.hand_runes):
                state.selected_rune_index = -1 if state.selected_rune_index == idx else idx


def set_volume_from_mouse(slider, mouse_x):
    rect = slider["rect"]
    value = max(0.0, min(1.0, (mouse_x - rect.x) / max(1, rect.w)))
    if slider["action"] == "music":
        sound.set_music_volume(value)
        save_data["settings"]["music_volume"] = round(value, 2)
    else:
        sound.set_sfx_volume(value)
        save_data["settings"]["sfx_volume"] = round(value, 2)
def handle_click(event):
    mx, my = event.pos
    mode = state.game_mode
    # --- Панель статистики урона (Q): клики по кнопкам фильтра не должны «проваливаться» на поле ---
    if state.dmg_panel_open and mode in (MODE_PLAYING, MODE_RECIPES):
        if PANEL_RECT.collidepoint((mx, my)):       # клик внутрь панели
            handle_damage_panel_click(state, mx, my)  # листаем фильтр волн (если попал по ◀ ▶)
            return None                              # клик поглощён — дальше не обрабатываем

    # --- Выпадающее меню кнопки 'Дебаг' (проверяем ПЕРЕД debug_open, так как они перекрываются) ---
    if state.debug_menu_open and mode in (MODE_PLAYING, MODE_RECIPES, MODE_CARD_SELECT):
        if event.button == 1:
            for item in ui.get_debug_dropdown_items():
                if item["rect"].collidepoint(mx, my):
                    act = item["action"]
                    if act == "toggle_towers":
                        state.debug_open = not state.debug_open
                        if not state.debug_open:
                            state.debug_selected = None
                    elif act == "toggle_cards":
                        if state.game_mode == MODE_CARD_SELECT:
                            state.game_mode = MODE_PLAYING
                        else:
                            show_cards(state)
                    elif act == "build_wave":
                        state.debug_menu_open = False
                        if state.bestiary_wave_builder:
                            state.bestiary_wave_builder = False
                            state.game_mode = MODE_PLAYING
                        else:
                            state.bestiary_tab = "monsters"
                            state.bestiary_selected = None
                            state.bestiary_scroll = 0
                            state.bestiary_wave_builder = True
                            state.debug_custom_wave = list(state.debug_override_wave) if state.debug_override_wave else []
                            state.game_mode = MODE_BESTIARY
                    return None

            debug_btn = next((b for b in ui.get_hud_buttons() if b["action"] == "debug_menu"), None)
            if debug_btn and debug_btn["rect"].collidepoint(mx, my):
                state.debug_menu_open = False
                return None

            state.debug_menu_open = False

    # --- DEBUG-панель ---
    if state.debug_open:
        if pygame.Rect(DEBUG_X, DEBUG_Y, DEBUG_W, DEBUG_H).collidepoint((mx, my)):
            if event.button == 1 and 0 <= state.debug_hovered < len(state.debug_items):
                state.debug_selected = state.debug_items[state.debug_hovered]
            return None

        if event.button == 1 and state.debug_selected is not None:
            if FIELD_Y <= my < FIELD_Y + FIELD_H and FIELD_X <= mx < FIELD_X + FIELD_W:
                gx, gy = (mx - FIELD_X) // CELL, (my - FIELD_Y) // CELL
                if (gx, gy) in CHECKPOINTS:
                    return None
                cell_data = state.placed_runes.get((gx, gy))
                if cell_data is None:
                    state.error_message = "Сначала поставь стену!"
                    state.error_message_timer = 90
                    return None
                if cell_data["type"] != "wall":
                    state.error_message = "Можно только на стену!"
                    state.error_message_timer = 90
                    return None

                sel = state.debug_selected
                if sel["kind"] == "rune":
                    state.placed_runes[(gx, gy)] = {"type": "tower", "rune": sel["rune"], "level": sel["level"]}
                else:
                    state.placed_runes[(gx, gy)] = {"type": "recipe_tower", "recipe": sel["rkey"], "rune": None, "level": 0}
                state.tower_cooldowns[(gx, gy)] = 0
                state.tower_placed = True
                state.debug_selected = None
                return None

    # --- Меню подготовки ---
    if mode == MODE_PREPARE:
        button = next((b for b in menu_screens.get_prepare_buttons() if b["rect"].collidepoint(mx, my)), None)
        if event.button == 1 and button:
            action = button["action"]
            if action == "start_run":
                start_new_run()
            elif action == "difficulty":
                keys = list(DIFFICULTY_MODES.keys())
                cur_idx = keys.index(state.difficulty) if state.difficulty in keys else 0
                state.difficulty = keys[(cur_idx + 1) % len(keys)]
            elif action == "patron":
                keys = list(PATRON_GODS.keys())
                cur_idx = keys.index(state.patron_god) if state.patron_god in keys else 0
                state.patron_god = keys[(cur_idx + 1) % len(keys)]
            elif action == "shop":

                state.game_mode = MODE_SHOP
            elif action == "bestiary":
                state.bestiary_selected = None
                state.bestiary_scroll = 0
                state.game_mode = MODE_BESTIARY
            elif action == "settings":
                state.settings_from = "menu"
                state.game_mode = MODE_SETTINGS
            elif action == "quit":
                return "quit"
        return None

    # --- Лавка ---
    if mode == MODE_SHOP:
        if event.button == 1:
            if menu_screens.get_shop_back_button()["rect"].collidepoint(mx, my):
                state.game_mode = MODE_PREPARE
                return None
            for i, rect in enumerate(menu_screens.get_shop_upgrade_rects(len(state.shop_upgrades))):
                if rect.collidepoint(mx, my):
                    save.buy_upgrade(save_data, state.shop_upgrades[i])
                    break
        return None

    # --- Бестиарий и Конструктор волны ---
    if mode == MODE_BESTIARY:
        if state.bestiary_wave_builder:
            if event.button == 1:
                for btn in menu_screens.get_wave_builder_buttons():
                    if btn["rect"].collidepoint(mx, my):
                        act = btn["action"]
                        if act == "apply":
                            state.debug_override_wave = list(state.debug_custom_wave) if state.debug_custom_wave else None
                            state.bestiary_wave_builder = False
                            state.game_mode = MODE_PLAYING
                            if state.debug_override_wave:
                                state.wave_message = f"Кастомная волна готова ({len(state.debug_override_wave)} вр.)"
                                state.wave_message_timer = 120
                        elif act == "clear":
                            state.debug_custom_wave = []
                            state.debug_override_wave = None
                        elif act == "cancel":
                            state.bestiary_wave_builder = False
                            state.game_mode = MODE_PLAYING
                        return None

                visible_items, _ = menu_screens.get_bestiary_grid_items("monsters", state.bestiary_scroll)
                for item in visible_items:
                    if item["rect"].collidepoint(mx, my):
                        state.debug_custom_wave.append(item["key"])
                        return None

            elif event.button == 3:
                visible_items, _ = menu_screens.get_bestiary_grid_items("monsters", state.bestiary_scroll)
                for item in visible_items:
                    if item["rect"].collidepoint(mx, my) and item["key"] in state.debug_custom_wave:
                        idx = len(state.debug_custom_wave) - 1 - state.debug_custom_wave[::-1].index(item["key"])
                        state.debug_custom_wave.pop(idx)
                        return None
            return None

        if event.button == 1:
            if menu_screens.get_bestiary_back_button()["rect"].collidepoint(mx, my):
                state.bestiary_selected = None
                state.game_mode = MODE_PREPARE
                return None

            for btn in menu_screens.get_bestiary_tab_buttons():
                if btn["rect"].collidepoint(mx, my):
                    state.bestiary_tab = btn["tab"]
                    state.bestiary_selected = None
                    state.bestiary_scroll = 0
                    return None

            clicked_card = False
            visible_items, _ = menu_screens.get_bestiary_grid_items(state.bestiary_tab, state.bestiary_scroll)
            for item in visible_items:
                if item["rect"].collidepoint(mx, my):
                    state.bestiary_selected = None if state.bestiary_selected == item["key"] else item["key"]
                    clicked_card = True
                    break

            if not clicked_card:
                state.bestiary_selected = None
        return None

    # --- Настройки ---
    if mode == MODE_SETTINGS:
        if event.button == 1:
            res_labels = get_resolution_labels()
            if state.resolution_open:
                for item in menu_screens.get_resolution_items(res_labels, scroll=state.resolution_scroll):
                    if item["rect"].collidepoint((mx, my)):
                        idx = item["idx"]
                        save_data["settings"]["resolution"] = idx
                        save.save_game(save_data)
                        apply_display_mode(save_data["settings"].get("fullscreen", False), idx)
                        state.resolution_open = False
                        return None
                state.resolution_open = False

            for slider in menu_screens.get_settings_sliders():
                if slider["rect"].inflate(20, 40).collidepoint((mx, my)):
                    state.volume_drag = slider["action"]
                    set_volume_from_mouse(slider, mx)
                    return None

            button = next((b for b in menu_screens.get_settings_buttons() if b["rect"].collidepoint(mx, my)), None)
            if button:
                action = button["action"]
                if action == "resolution":
                    state.resolution_open = not state.resolution_open
                elif action == "fullscreen":
                    fs = not save_data["settings"]["fullscreen"]
                    save_data["settings"]["fullscreen"] = fs
                    save.save_game(save_data)
                    apply_display_mode(fs, save_data["settings"].get("resolution", 1))
                elif action == "back":
                    state.game_mode = MODE_PAUSE if state.settings_from == "pause" else MODE_PREPARE
        return None

    # --- Панель выбора башни из рецепта ---
    if state.choice_panel_open and event.button == 1:
        if my > UI_Y:
            for i, rect in enumerate(ui.get_recipe_choice_rects(len(state.choice_panel_recipes))):
                if rect.collidepoint(mx, my):
                    create_recipe_tower(
                        state.choice_panel_recipes[i], state.choice_panel_cells,
                        state.placed_runes, state.tower_cooldowns,
                        selected_cell=state.choice_panel_selected
                    )
                    close_choice_panel()
                    return None
            return None

        if FIELD_Y <= my < UI_Y and mx < FIELD_X + FIELD_W:
            gx, gy = (mx - FIELD_X) // CELL, (my - FIELD_Y) // CELL
            rkey, cells = find_available_recipe(state.placed_runes, selected_cell=(gx, gy))
            if rkey and (gx, gy) in cells:
                open_choice_panel(cells, selected_cell=(gx, gy))
                return None
            if (gx, gy) in state.placed_runes:
                close_choice_panel()
                state.info_panel_open = True
                state.info_cell = (gx, gy)
                return None
            close_choice_panel()
        return None

    # --- Пауза / Конец игры / Карточки ---
    if mode == MODE_PAUSE:
        button = next((b for b in ui.get_menu_buttons() if b["rect"].collidepoint(mx, my)), None)
        if event.button == 1 and button:
            action = button["action"]
            if action == "resume":
                state.game_mode = MODE_PLAYING
            elif action == "restart":
                start_new_run()
            elif action == "settings":
                state.settings_from = "pause"
                state.game_mode = MODE_SETTINGS
            elif action == "main_menu":
                meta.reward_after_run(state, save_data, won=False)
                restart_game()
            elif action == "quit":
                return "quit"
        return None

    if mode in (MODE_WIN, MODE_LOSE):
        button = next((b for b in ui.get_end_buttons() if b["rect"].collidepoint(mx, my)), None)
        if event.button == 1 and button:
            action = button["action"]
            if action == "restart":
                restart_game()
            elif action == "quit":
                return "quit"
        return None

    if mode == MODE_CARD_SELECT:
        if event.button == 1:
            for i in range(len(state.active_cards)):
                if ui.get_card_rect(i).collidepoint(mx, my):
                    pick_card(state, i)
                    break
        return None

    # --- Верхний HUD (общий для боя, книги рецептов и экрана карт) ---
    if mode in (MODE_PLAYING, MODE_RECIPES, MODE_CARD_SELECT) and event.button == 1:
        if mode == MODE_RECIPES and ui.get_recipes_back_button()["rect"].collidepoint(mx, my):
            state.game_mode = MODE_PLAYING
            return None
        button = next((b for b in ui.get_hud_buttons() if b["rect"].collidepoint(mx, my)), None)
        if button:
            action = button["action"]
            if action == "start":
                if can_start_wave(state.tower_placed, state.wave_in_progress,
                                  state.enemies_to_spawn, state.enemies,
                                  state.wave_number, MAX_WAVES, endless=is_endless_mode()):
                    start_wave()
            elif action == "menu":
                state.game_mode = MODE_PAUSE
            elif action == "recipes":
                if mode == MODE_RECIPES:
                    state.game_mode = MODE_PLAYING
                else:
                    state.recipes_scroll = 0
                    state.game_mode = MODE_RECIPES
            elif action == "debug_menu":
                state.debug_menu_open = not state.debug_menu_open
            elif action == "speed":
                state.speed_level_index = (state.speed_level_index + 1) % len(SPEED_LEVELS)
                state.game_speed = SPEED_LEVELS[state.speed_level_index]
            return None

    # --- Основной геймплей ---
    if mode == MODE_PLAYING:
        if event.button == 1:
            # Инфо-панель справа
            if state.info_panel_open and STATS_X <= mx < STATS_X + STATS_W and my > STATS_Y + STATS_H:
                for btn in ui.get_info_buttons():
                    if btn["rect"].collidepoint((mx, my)):
                        cell = state.info_cell
                        data = state.placed_runes.get(cell)
                        if btn["action"] == "delete" and data:
                            if data["type"] == "wall":
                                state.walls_placed = max(0, state.walls_placed - 1)
                            else:
                                state.tower_placed = False
                            del state.placed_runes[cell]
                            state.info_panel_open = False
                            state.info_cell = None
                            return None
                        if btn["action"] == "target" and data and data["type"] in ("tower", "recipe_tower"):
                            cur = data.get("target_mode", TARGET_MODES[0])
                            data["target_mode"] = TARGET_MODES[(TARGET_MODES.index(cur) + 1) % len(TARGET_MODES)]
                            return None

                merge_cells = get_merge_cells(state.placed_runes, state.info_cell)
                if merge_cells and ui.get_info_merge_rect().collidepoint(mx, my):
                    if merge_rune_towers(merge_cells, state.placed_runes, state.tower_cooldowns):
                        sound.play("coin", pygame.time.get_ticks())
                    return None

                available = get_available_recipes(state.info_cell, state.placed_runes)
                if available:
                    for i, rect in enumerate(ui.get_info_recipe_rects(len(available))):
                        if rect.collidepoint(mx, my):
                            cells = get_recipe_cells(available[i], state.placed_runes, selected_cell=state.info_cell)
                            if cells:
                                create_recipe_tower(available[i], cells, state.placed_runes,
                                                    state.tower_cooldowns, selected_cell=state.info_cell)
                                state.info_panel_open = False
                                state.info_cell = None
                            return None
                return None

            # Выбор руны в руке и кнопка перековки
            if mx < HAND_W:
                if (not state.reroll_used
                        and 0 <= state.selected_rune_index < len(state.hand_runes)
                        and ui.get_reroll_button_rect().collidepoint(mx, my)):
                    if reroll_hand_rune(state.hand_runes, state.selected_rune_index):
                        state.reroll_used = True
                        sound.play("coin", pygame.time.get_ticks())
                    return None

                for i in range(len(state.hand_runes)):
                    if ui.get_hand_rect(i).collidepoint(mx, my):
                        state.selected_rune_index = -1 if state.selected_rune_index == i else i
                        break
                return None

            # Клик по игровому полю
            if FIELD_Y <= my < FIELD_Y + FIELD_H and mx < FIELD_X + FIELD_W:
                gx, gy = (mx - FIELD_X) // CELL, (my - FIELD_Y) // CELL
                if (gx, gy) in CHECKPOINTS:
                    return None

                cell_data = state.placed_runes.get((gx, gy))
                placed_towers = sum(
                    1 for p in state.placed_runes.values()
                    if p.get("type") in ("tower", "recipe_tower")
                )
                can_place_starting = (state.wave_number == 0 and placed_towers < STARTING_TOWERS_LIMIT)

                if (0 <= state.selected_rune_index < len(state.hand_runes)
                        and (not state.tower_placed or can_place_starting)):
                    if cell_data is not None and cell_data["type"] == "wall":
                        rune = state.hand_runes.pop(state.selected_rune_index)
                        state.placed_runes[(gx, gy)] = {"type": "tower", "rune": rune["type"], "level": rune["level"]}
                        state.tower_cooldowns[(gx, gy)] = 0
                        state.tower_placed = True
                        state.selected_rune_index = -1
                        return None
                    elif cell_data is not None:
                        state.info_panel_open = True
                        state.info_cell = (gx, gy)
                        state.selected_rune_index = -1
                        return None
                    else:
                        state.error_message = "Сначала поставь стену!"
                        state.error_message_timer = 90
                        return None

                if cell_data is not None:
                    state.info_panel_open = True
                    state.info_cell = (gx, gy)
                    state.selected_rune_index = -1
                else:
                    state.info_panel_open = False
                    state.info_cell = None
                return None

        # ПКМ — установка стены
        if event.button == 3:
            if FIELD_Y <= my < FIELD_Y + FIELD_H and FIELD_X <= mx < FIELD_X + FIELD_W:
                if state.walls_placed < state.max_walls:
                    gx, gy = (mx - FIELD_X) // CELL, (my - FIELD_Y) // CELL
                    if (gx, gy) in CHECKPOINTS:
                        state.error_message = "Нельзя на контрольную точку!"
                        state.error_message_timer = 90
                        return None
                    if (gx, gy) not in state.placed_runes and (gx, gy) not in ((TAVERN_X, TAVERN_Y), (SPAWN_X, SPAWN_Y)):
                        if is_path_valid(state.placed_runes, extra_block=(gx, gy)):
                            state.placed_runes[(gx, gy)] = {"type": "wall", "rune": "стена", "level": 0}
                            state.walls_placed += 1
                        else:
                            state.error_message = "Путь заблокирован!"
                            state.error_message_timer = 90
            return None

    return None

# ============================================================
#  ОБНОВЛЕНИЕ ИГРОВОЙ ЛОГИКИ
# ============================================================
def update_logic(gs=None):
    if gs is None:
        gs = state.game_speed
    # Спавн врагов из очереди
    if state.spawn_queue and state.enemies_to_spawn > 0:
        state.spawn_timer -= gs
        if state.spawn_timer <= 0:
            etype = state.spawn_queue.pop(0)
            enemy = Enemy(etype, state.placed_runes, state.wave_number)
            diff_cfg = DIFFICULTY_MODES.get(state.difficulty, {})
            god_cfg = PATRON_GODS.get(state.patron_god, {})
            w_cfg = WEATHER_EVENTS.get(state.active_weather, {})

            enemy.base_speed *= (
                diff_cfg.get("enemy_speed_mult", 1.0)
                * god_cfg.get("enemy_speed_mult", 1.0)
                * w_cfg.get("enemy_speed_mult", 1.0)
            )
            enemy.speed = enemy.base_speed

            base_resist = diff_cfg.get("slow_resist", 0.0)
            slow_eff = god_cfg.get("slow_effectiveness", 1.0)
            enemy.slow_resist = min(0.95, 1.0 - (1.0 - base_resist) * slow_eff)

            if state.spawn_mark_duration > 0:
                enemy.apply_mark(state.spawn_mark_duration, state.spawn_mark_factor)
            state.enemies.append(enemy)
            state.enemies_to_spawn -= 1
            state.spawn_timer = state.spawn_interval

    if state.wave_in_progress:
        process_weather_tick(state, gs)

    # Обновление врагов
    for e in state.enemies[:]:
        if not e.alive or e.hp <= 0:
            if e.hp <= 0 and e.death_timer <= 0 and e.animation_state != "death":
                e.start_death()
            if e.death_timer > 0:
                if not getattr(e, "death_sound_played", False):
                    sound.play("death", pygame.time.get_ticks())
                    e.death_sound_played = True
                e.update(gs, state.placed_runes, state.enemies)
                continue
            state.enemies.remove(e)
            continue

        poison_tick = e.get_poison_tick(gs)
        if poison_tick > 0:
            dealt_poison = e.take_damage(poison_tick, "poison")
            state.total_damage += dealt_poison
            record_damage(state, dealt_poison,
                          e.poison_source_type or "rune",
                          e.poison_source_key or "Эйваз",
                          getattr(e, "poison_source_cell", None),
                          e)
            if int(e.poison_timer) % 30 == 0:
                state.floating_texts.append(
                    FloatingText(e.x, e.y - 20, str(int(dealt_poison * 30)), (120, 220, 120), duration=40)
                )
            if e.hp <= 0:
                e.alive = False
                continue

        if not e.update(gs, state.placed_runes, state.enemies):
            state.tavern_hp = max(0, state.tavern_hp - TAVERN_DAMAGE_PER_ENEMY)
            sound.play("tavern_hit", pygame.time.get_ticks())
            state.tavern_flash = 1.0
            state.wave_tavern_damage += TAVERN_DAMAGE_PER_ENEMY
            state.enemies.remove(e)

    # Работа башен и аур
    for (gx, gy), data in list(state.placed_runes.items()):
        tower_cx = FIELD_X + gx * CELL + CELL // 2
        tower_cy = FIELD_Y + gy * CELL + CELL // 2

        if data["type"] == "tower":
            lvl = data.get("level", 1)
            rune_type = data["rune"]
            combat_stats = state.rune_stats[rune_type][lvl]
            props = RUNE_COMBAT_PROPS[rune_type]
            source_type, source_key = "rune", rune_type
            color = RUNE_COLORS[rune_type]
            attack_mode = props.get("attack_mode", "projectile")
            damage_school = props.get("damage_school", "physical")
        elif data["type"] == "recipe_tower":
            combat_stats = state.recipe_stats[data["recipe"]]
            source_type, source_key = "recipe", data["recipe"]
            color = combat_stats["color"]
            attack_mode = combat_stats.get("attack_mode", "projectile")
            damage_school = combat_stats.get("damage_school", "physical")
        else:
            continue
        w_cfg = WEATHER_EVENTS.get(state.active_weather, {})
        god_cfg = PATRON_GODS.get(state.patron_god, {})

        if attack_mode == "aura":
            process_aura_tick(
                tower_cx, tower_cy, source_type, source_key, (gx, gy),
                combat_stats, state.enemies,
                lambda d, st, sk, tgt=None, sc=None: aura_damage_callback(state, d, st, sk, tgt, sc),
                gs
            )
            continue

        dmg = combat_stats.get("damage", 0)
        dmg_mult = 1.0
        if state.desperation_damage_bonus > 0 and state.max_tavern_hp > 0:
            missing_ratio = max(0.0, 1.0 - state.tavern_hp / state.max_tavern_hp)
            dmg_mult += state.desperation_damage_bonus * missing_ratio
        if state.strongest_target_bonus > 0 and data.get("target_mode") == "Сильнейший":
            dmg_mult += state.strongest_target_bonus
        dmg = int(dmg * dmg_mult)

        rng = combat_stats.get("range", 0) * w_cfg.get("tower_range_mult", 1.0)
        attack_speed = combat_stats.get("attack_speed", 0) * (1 + get_aura_bonus(state, (gx, gy), state.placed_runes))
        attack_speed *= get_tower_debuff_factor(tower_cx, tower_cy, state.enemies)
        if attack_speed <= 0:
            continue

        cd_max = max(1.0, 60.0 / attack_speed)
        cd = state.tower_cooldowns.get((gx, gy), 0.0)
        if cd > 0:
            state.tower_cooldowns[(gx, gy)] = max(0.0, cd - gs)
            continue

        target = pick_target(tower_cx, tower_cy, rng * CELL, state.enemies, data.get("target_mode", "Авто"))
        if target:
            new_proj = Projectile(
                tower_cx, tower_cy, target, color, dmg,
                source_type, source_key, damage_school=damage_school,
                source_cell=(gx, gy), combat_stats=combat_stats,
            )
            new_proj.visual_level = data.get("level", 1)
            new_proj.extra_crit_chance = (
                god_cfg.get("global_crit_bonus", 0.0) + w_cfg.get("global_crit_bonus", 0.0)
            )
            sound.play("shot", pygame.time.get_ticks())
            state.projectiles.append(new_proj)
            state.tower_cooldowns[(gx, gy)] = cd_max

    # Снаряды, текст и молнии
    for p in state.projectiles[:]:
        if not p.update(
            gs, state.enemies,
            lambda d, st, sk, tgt=None, sc=None: damage_callback(state, d, st, sk, tgt, sc),
            lambda x, y, r, d, rk, ex, ds="physical", sc=None: splash_callback(state, x, y, r, d, rk, ex, ds, sc),
            state.lightning_effects
        ):
            state.projectiles.remove(p)

    for ft in state.floating_texts[:]:
        ft.update(gs)
        if not ft.alive:
            state.floating_texts.remove(ft)

    for le in state.lightning_effects[:]:
        le["timer"] -= gs
        if le["timer"] <= 0:
            state.lightning_effects.remove(le)

    for splash in state.splash_effects[:]:
        splash["timer"] -= gs
        if splash["timer"] <= 0:
            state.splash_effects.remove(splash)

    # Таймеры и проверка победы/поражения
    if state.wave_message_timer > 0:
        state.wave_message_timer -= 1
    if state.error_message_timer > 0:
        state.error_message_timer -= 1
    if state.tavern_flash > 0:
        state.tavern_flash = max(0.0, state.tavern_flash - 0.05)

    if state.tavern_hp <= 0:
        meta.reward_after_run(state, save_data, won=False)
        state.game_mode = MODE_LOSE
        sound.play("lose", pygame.time.get_ticks())

    elif state.wave_in_progress and state.enemies_to_spawn == 0 and not state.enemies:
        state.wave_in_progress = False
        if not is_endless_mode() and state.wave_number >= MAX_WAVES:
            meta.reward_after_run(state, save_data, won=True)

            state.game_mode = MODE_WIN
            sound.play("win", pygame.time.get_ticks())
        elif not state.wave_rewarded:
            state.wave_rewarded = True
            if is_endless_mode():
                save.update_endless_record(save_data, state.wave_number)
            sound.play("coin", pygame.time.get_ticks())
            breached = state.wave_tavern_damage // TAVERN_DAMAGE_PER_ENEMY
            killed = state.wave_total - breached
            entry = f"Волна {state.wave_number}: убито {killed}/{state.wave_total}"
            if breached:
                entry += f", урон по таверне {state.wave_tavern_damage}"
            state.wave_log = (state.wave_log + [entry])[-4:]

            w_cfg = WEATHER_EVENTS.get(state.active_weather, {})
            if state.tavern_regen > 0 and not w_cfg.get("disable_regen", False):
                state.tavern_hp = min(state.max_tavern_hp, state.tavern_hp + state.tavern_regen)

            state.active_weather = None
            state.reroll_used = False

            state.hand_runes = generate_hand(
                state.wave_number,
                meta.get_extra_runes(save_data),
                meta.get_rune_luck(save_data) + state.bonus_rune_luck,
            )
            state.selected_rune_index = -1
            state.walls_placed = 0
            state.tower_placed = False
            if should_show_cards(state.wave_number):
                show_cards(state)



# ============================================================
#  ПОМОЩНИКИ ИНТЕРФЕЙСА
# ============================================================
def any_hover_interactive():
    mxh, myh = pygame.mouse.get_pos()
    mode = state.game_mode
    checks = []
    if mode in (MODE_PLAYING, MODE_RECIPES):
        checks.append([b["rect"] for b in ui.get_hud_buttons()])
        checks.append([ui.get_hand_rect(i) for i in range(len(state.hand_runes))])
        if FIELD_X <= mxh < FIELD_X + FIELD_W and FIELD_Y <= myh < FIELD_Y + FIELD_H:
            if ((mxh - FIELD_X) // CELL, (myh - FIELD_Y) // CELL) in state.placed_runes:
                return True
    if state.info_panel_open:
        checks.append([b["rect"] for b in ui.get_info_buttons()])
        if state.info_cell and get_available_recipes(state.info_cell, state.placed_runes):
            checks.append(ui.get_info_recipe_rects(1))
    if state.choice_panel_open:
        checks.append(ui.get_recipe_choice_rects(len(state.choice_panel_recipes)))
    if mode == MODE_PAUSE:
        checks.append([b["rect"] for b in ui.get_menu_buttons()])
    if mode in (MODE_WIN, MODE_LOSE):
        checks.append([b["rect"] for b in ui.get_end_buttons()])
    return ui.any_hover(mxh, myh, checks)
# ============================================================
#  ГЛАВНЫЙ ЦИКЛ ИГРЫ
# ============================================================
_last_frame_time = pygame.time.get_ticks()


def get_delta_frames():
    global _last_frame_time
    now = pygame.time.get_ticks()
    delta = (now - _last_frame_time) / (1000.0 / 60.0)
    _last_frame_time = now
    return max(0.25, min(3.0, delta))


running = True
while running:
    clock.tick_busy_loop(60)
    delta_frames = get_delta_frames()

    for event in pygame.event.get():
        if event.type in (pygame.MOUSEBUTTONDOWN, pygame.MOUSEBUTTONUP, pygame.MOUSEMOTION):
            event.pos = window_to_logical(event.pos)

        if event.type == pygame.QUIT:
            running = False
        elif event.type == pygame.KEYDOWN:
            handle_keydown(event)
        elif event.type == pygame.MOUSEBUTTONDOWN:
            if event.button == 1:
                sound.play("click", pygame.time.get_ticks())
            if handle_click(event) == "quit":
                running = False
        elif event.type == pygame.MOUSEMOTION and state.volume_drag:
            for slider in menu_screens.get_settings_sliders():
                if slider["action"] == state.volume_drag:
                    set_volume_from_mouse(slider, event.pos[0])
        elif event.type == pygame.MOUSEBUTTONUP and event.button == 1 and state.volume_drag:
            state.volume_drag = None
            save.save_game(save_data)
        elif event.type == pygame.MOUSEWHEEL:
            if state.dmg_panel_open and PANEL_RECT.collidepoint(pygame.mouse.get_pos()):
                state.dmg_panel_scroll = max(0, state.dmg_panel_scroll - event.y * 30)
            elif state.debug_open:
                mx, my = pygame.mouse.get_pos()
                if pygame.Rect(DEBUG_X, DEBUG_Y, DEBUG_W, DEBUG_H).collidepoint((mx, my)):
                    state.debug_scroll = max(0, state.debug_scroll - event.y * 30)
            elif state.game_mode == MODE_RECIPES:
                max_scroll = ui.get_recipes_max_scroll()
                state.recipes_scroll = max(0, min(state.recipes_scroll - event.y * 45, max_scroll))
            elif state.game_mode == MODE_BESTIARY:
                max_scroll = menu_screens.get_bestiary_max_scroll(state.bestiary_tab)
                state.bestiary_scroll = max(0, min(state.bestiary_scroll - event.y * 45, max_scroll))
                state.bestiary_selected = None
            elif state.game_mode == MODE_SETTINGS and state.resolution_open:
                max_scroll = max(0, len(RESOLUTIONS) - menu_screens.DROPDOWN_VISIBLE)
                state.resolution_scroll = max(0, min(state.resolution_scroll - event.y, max_scroll))

    sound.update_music(state.game_mode in (MODE_PREPARE, MODE_SHOP, MODE_BESTIARY, MODE_SETTINGS, MODE_PAUSE))
    discord_rpc.update(state)
    if state.game_mode in (MODE_PLAYING, MODE_RECIPES):
        update_logic(delta_frames * state.game_speed)

    # --- Отрисовка кадра ---
    screen.fill(COLOR_BG)
    draw_field(screen, state)

    if (state.game_mode in (MODE_PLAYING, MODE_RECIPES)
            and not state.choice_panel_open and state.selected_rune_index < 0):
        mxh, myh = pygame.mouse.get_pos()
        if FIELD_X <= mxh < FIELD_X + FIELD_W and FIELD_Y <= myh < FIELD_Y + FIELD_H:
            gxh, gyh = (mxh - FIELD_X) // CELL, (myh - FIELD_Y) // CELL
            hdata = state.placed_runes.get((gxh, gyh))
            if hdata:
                ui.draw_range_preview(screen, (gxh, gyh), hdata, state.rune_stats)
                ui.draw_tower_tooltip(screen, hdata, state.rune_stats, mxh, myh)

    if state.debug_open:
        state.debug_hovered, state.debug_items = ui.draw_debug_panel(
            screen, state.debug_scroll, state.debug_selected
        )
    if state.info_panel_open:
        ui.draw_info_panel(
            screen, state.placed_runes, state.info_cell, state.rune_stats,
            available_recipes=get_available_recipes(state.info_cell, state.placed_runes),
            aura_bonus=get_aura_bonus(state, state.info_cell, state.placed_runes),
            recipe_stats=state.recipe_stats,
            can_merge=bool(get_merge_cells(state.placed_runes, state.info_cell)),
        )

    if state.choice_panel_open:
        state.hovered_choice = ui.draw_tower_choice_panel(
            screen, state.choice_panel_recipes, state.choice_panel_rune_summary
        )
    else:
        placed_tower_count = sum(
            1 for p in state.placed_runes.values() if p.get("type") in ("tower", "recipe_tower")
        )
        ui.draw_hand(
            screen, state.hand_runes, state.selected_rune_index,
            state.walls_placed, state.max_walls, state.tower_placed,
            state.wave_in_progress, state.wave_number, placed_tower_count,
            reroll_used=state.reroll_used,
        )


    agg_sources, agg_total = get_aggregated_stats(state)
    ui.draw_stats_panel(screen, agg_sources, agg_total)
        # НОВОЕ: панель урона рисуется ПОСЛЕ блока статистики — то есть поверх него
    if state.dmg_panel_open and state.game_mode in (MODE_PLAYING, MODE_RECIPES):
        draw_damage_panel(screen, state)
    hud_state = {
        "wave_number": state.wave_number,
        "max_waves": MAX_WAVES,
        "endless": is_endless_mode(),
        "game_speed": state.game_speed,
        "can_start": can_start_wave(
            state.tower_placed, state.wave_in_progress,
            state.enemies_to_spawn, state.enemies,
            state.wave_number, MAX_WAVES, endless=is_endless_mode()
        ),
    }
    state.hovered_hud_button = ui.draw_hud_top(screen, hud_state)
    if state.active_weather:
        ui.draw_weather_banner(screen, WEATHER_EVENTS.get(state.active_weather))
    ui.draw_messages(screen, state.wave_message, state.wave_message_timer,
                     state.error_message, state.error_message_timer)

    mode = state.game_mode
    if mode == MODE_PREPARE:
        best_endless = save_data.get("stats", {}).get("best_endless_wave", 0)
        state.hovered_prepare = menu_screens.draw_prepare_screen(
            screen, save_data["silver"], state.difficulty, best_endless, state.patron_god
        )


        ui.set_hand_cursor(state.hovered_prepare >= 0)
        end_frame()
        continue

    if mode == MODE_SHOP:
        state.hovered_shop = menu_screens.draw_shop_screen(
            screen, save_data, state.shop_upgrades, save.get_upgrade_price
        )
        ui.set_hand_cursor(state.hovered_shop >= 0)
        end_frame()
        continue

    if mode == MODE_BESTIARY:
        hovered_bestiary, _ = menu_screens.draw_bestiary_screen(
            screen, state.bestiary_tab, state.bestiary_selected, state.bestiary_scroll,
            wave_builder=state.bestiary_wave_builder,
            custom_wave=state.debug_custom_wave,
        )
        ui.set_hand_cursor(hovered_bestiary)
        end_frame()
        continue

    if mode == MODE_SETTINGS:
        fs = save_data["settings"]["fullscreen"]
        state.hovered_settings = menu_screens.draw_settings_screen(
            screen, fs, sound.music_volume, sound.sfx_volume,
            dropdown_open=state.resolution_open,
            res_labels=get_resolution_labels(),
            dropdown_scroll=state.resolution_scroll,
            res_idx=save_data["settings"].get("resolution", 1),
            resolution_name=RESOLUTIONS[save_data["settings"].get("resolution", 1)][0],
        )
        ui.set_hand_cursor(state.hovered_settings >= 0)
        end_frame()
        continue

    if mode == MODE_CARD_SELECT:
        state.hovered_card = ui.draw_cards(screen, state.active_cards)

    if state.debug_menu_open and mode in (MODE_PLAYING, MODE_RECIPES, MODE_CARD_SELECT):
        ui.draw_debug_dropdown(screen, state)
    elif mode == MODE_PAUSE:
        state.hovered_menu_button = ui.draw_pause_menu(screen)
    elif mode == MODE_RECIPES:
        ui.draw_recipes_overlay(screen, state.hand_runes, state.placed_runes, get_recipe_cells, state.recipes_scroll)
    elif mode == MODE_WIN:
        state.hovered_end_button = ui.draw_end_screen(
            screen, True, state.wave_number, MAX_WAVES,
            state.tavern_hp, state.max_tavern_hp,
            agg_sources, agg_total
        )
    elif mode == MODE_LOSE:
        state.hovered_end_button = ui.draw_end_screen(
            screen, False, state.wave_number, MAX_WAVES,
            state.tavern_hp, state.max_tavern_hp,
            agg_sources, agg_total
        )
    ui.set_hand_cursor(any_hover_interactive())
    end_frame()

discord_rpc.close()
pygame.quit()