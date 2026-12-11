# ============================================================
#  INPUT_ROUTER.PY — маршрутизация клавиатуры и мыши по экранам
#  Расположение: game/core/input_router.py
# ============================================================

import pygame
from game.core.config import (
    CELL, FIELD_W, FIELD_H, FIELD_X, FIELD_Y,
    HAND_W, STATS_X, STATS_Y, STATS_W, STATS_H,
    DEBUG_X, DEBUG_Y, DEBUG_W, DEBUG_H,
    TAVERN_X, TAVERN_Y, SPAWN_X, SPAWN_Y,
    CHECKPOINTS,
    MODE_PLAYING, MODE_CARD_SELECT,
    MODE_PAUSE, MODE_WIN, MODE_LOSE,
    MODE_RECIPES, MODE_PREPARE, MODE_SHOP, MODE_BESTIARY, MODE_SETTINGS, MODE_LOBBY, MODE_ACHIEVEMENTS,
)
from game.progression.unlocks import (
    buy_monster_unlock, evaluate_achievements, get_unlocked_runes_set, get_unlocked_recipes_set,
)

from game.core.game_rules import (
    MAX_WAVES, SPEED_LEVELS, STARTING_TOWERS_LIMIT,
    TARGET_MODES, DIFFICULTY_MODES,
)
from game.core.combat_helpers import get_available_recipes
from game.towers.runes import (
    get_recipe_cells, get_merge_cells, reroll_hand_rune, can_merge_from_hand,
)
from game.waves.wave_manager import (
    is_path_valid, can_start_wave, create_recipe_tower, merge_rune_towers,
)
from game.progression.cards_logic import show_cards, pick_card
from game.progression.pantheon import PATRON_GODS
from game.progression import save, meta
from ui import ui, menu_screens
from ui.damage_panel import handle_damage_panel_click, PANEL_RECT


def set_volume_from_mouse(slider, mouse_x, sound, save_data):
    rect = slider["rect"]
    value = max(0.0, min(1.0, (mouse_x - rect.x) / max(1, rect.w)))
    if slider["action"] == "music":
        sound.set_music_volume(value)
        save_data["settings"]["music_volume"] = round(value, 2)
    else:
        sound.set_sfx_volume(value)
        save_data["settings"]["sfx_volume"] = round(value, 2)


def handle_keydown(event, state, app):
    key = event.key
    if state.game_mode == MODE_LOBBY:
        if key == pygame.K_ESCAPE:
            app["net"].close()
            state.mp_enabled = False
            state.mp_role = None
            state.mp_peer_connected = False
            state.game_mode = MODE_PREPARE
        elif getattr(state, "mp_lobby_tab", "create") == "direct":
            if key == pygame.K_BACKSPACE:
                state.mp_ip_input = state.mp_ip_input[:-1]
            elif event.unicode and event.unicode in "0123456789.:" and len(state.mp_ip_input) < 21:
                state.mp_ip_input += event.unicode
        return

    if key == pygame.K_ESCAPE:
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
        if state.game_mode == MODE_CARD_SELECT:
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
        elif state.game_mode in (MODE_SHOP, MODE_ACHIEVEMENTS):
            state.game_mode = MODE_PREPARE
        elif state.game_mode == MODE_BESTIARY:
            if state.bestiary_wave_builder:
                state.bestiary_wave_builder = False
                state.game_mode = MODE_PLAYING
            elif state.bestiary_selected is not None:
                state.bestiary_selected = None
            else:
                state.game_mode = MODE_PREPARE

    elif key == pygame.K_v:
        if state.mp_enabled and state.mp_mode == "versus" and state.game_mode == MODE_PLAYING and not state.wave_in_progress:
            state.versus_builder_open = not state.versus_builder_open
    elif key == pygame.K_TAB:
        if state.mp_enabled and state.mp_mode == "versus" and state.wave_in_progress:
            state.mp_view_enemy_field = not state.mp_view_enemy_field
        else:
            state.mp_view_enemy_field = False
    elif key == pygame.K_f:
        state.speed_level_index = (state.speed_level_index + 1) % len(SPEED_LEVELS)
        state.game_speed = SPEED_LEVELS[state.speed_level_index]
    elif key == pygame.K_d:
        state.debug_open = not state.debug_open
        if not state.debug_open:
            state.debug_selected = None
    elif key == pygame.K_c:
        if state.game_mode == MODE_CARD_SELECT:
            state.game_mode = MODE_PLAYING
        elif state.game_mode in (MODE_PLAYING, MODE_RECIPES):
            show_cards(state)
    elif key == pygame.K_q:
        state.dmg_panel_open = not state.dmg_panel_open
        state.dmg_panel_scroll = 0
    elif key == pygame.K_r:
        if state.game_mode == MODE_PLAYING:
            state.recipe_book_scroll = 0
            state.game_mode = MODE_RECIPES
        elif state.game_mode == MODE_RECIPES:
            state.game_mode = MODE_PLAYING
    elif key == pygame.K_m:
        app["sound"].toggle()
    elif key == pygame.K_SPACE:
        if state.game_mode in (MODE_PLAYING, MODE_RECIPES):
            if state.mp_enabled and state.mp_mode in ("coop", "versus"):
                if state.mp_role == "client":
                    app["net"].send({"type": "cmd", "action": "toggle_ready"})
                else:
                    state.mp_local_ready = not state.mp_local_ready
                    if state.mp_local_ready and state.mp_peer_ready:
                        state.mp_local_ready = False
                        state.mp_peer_ready = False
                        if state.mp_mode == "versus":
                            app["start_versus_wave"]()
                        else:
                            app["start_wave"]()
                return
            if can_start_wave(state.tower_placed, state.wave_in_progress,
                              state.enemies_to_spawn, state.enemies,
                              state.wave_number, MAX_WAVES, endless=app["is_endless_mode"]()):
                app["start_wave"]()
    elif key in (pygame.K_1, pygame.K_2, pygame.K_3, pygame.K_4, pygame.K_5):
        if state.game_mode == MODE_PLAYING:
            idx = key - pygame.K_1
            if 0 <= idx < len(state.hand_runes):
                state.selected_rune_index = -1 if state.selected_rune_index == idx else idx
# ============================================================
#  ОБРАБОТЧИКИ КЛИКОВ ПО ЭКРАНАМ
# ============================================================
def _handle_debug_overlays(event, mx, my, state):
    mode = state.game_mode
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
                    return True

            debug_btn = next((b for b in ui.get_hud_buttons() if b["action"] == "debug_menu"), None)
            if debug_btn and debug_btn["rect"].collidepoint(mx, my):
                state.debug_menu_open = False
                return True

            state.debug_menu_open = False

    if state.debug_open:
        if pygame.Rect(DEBUG_X, DEBUG_Y, DEBUG_W, DEBUG_H).collidepoint((mx, my)):
            if event.button == 1 and 0 <= state.debug_hovered < len(state.debug_items):
                state.debug_selected = state.debug_items[state.debug_hovered]
            return True

        if event.button == 1 and state.debug_selected is not None:
            if FIELD_Y <= my < FIELD_Y + FIELD_H and FIELD_X <= mx < FIELD_X + FIELD_W:
                gx, gy = (mx - FIELD_X) // CELL, (my - FIELD_Y) // CELL
                if (gx, gy) in CHECKPOINTS:
                    return True
                cell_data = state.placed_runes.get((gx, gy))
                if cell_data is None:
                    state.error_message = "Сначала поставь стену!"
                    state.error_message_timer = 90
                    return True
                if cell_data["type"] != "wall":
                    state.error_message = "Можно только на стену!"
                    state.error_message_timer = 90
                    return True

                sel = state.debug_selected
                if sel["kind"] == "rune":
                    state.placed_runes[(gx, gy)] = {"type": "tower", "rune": sel["rune"], "level": sel["level"]}
                else:
                    state.placed_runes[(gx, gy)] = {"type": "recipe_tower", "recipe": sel["rkey"], "rune": None, "level": 0}
                state.tower_cooldowns[(gx, gy)] = 0
                state.tower_placed = True
                state.debug_selected = None
                return True
    return False


def _click_prepare(event, mx, my, state, app):
    if event.button != 1:
        return None
    button = next((b for b in menu_screens.get_prepare_buttons() if b["rect"].collidepoint(mx, my)), None)
    if not button:
        return None
    action = button["action"]
    if action == "start_run":
        state.mp_enabled = False
        app["start_new_run"]()
    elif action == "multiplayer":
        state.mp_status = ""
        state.mp_lobby_tab = "create"
        app["net"].scan_lobbies()
        state.game_mode = MODE_LOBBY
    elif action == "achievements":
        evaluate_achievements(app["save_data"])
        state.achievements_scroll = 0
        state.game_mode = MODE_ACHIEVEMENTS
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


def _click_shop(event, mx, my, state, app):
    if event.button != 1:
        return None
    if menu_screens.get_shop_back_button()["rect"].collidepoint(mx, my):
        state.game_mode = MODE_PREPARE
        return None
    for i, rect in enumerate(menu_screens.get_shop_upgrade_rects(len(state.shop_upgrades))):
        if rect.collidepoint(mx, my):
            if save.buy_upgrade(app["save_data"], state.shop_upgrades[i]):
                evaluate_achievements(app["save_data"])
                app["sound"].play("coin", pygame.time.get_ticks())
            return None
    for mkey, rect in menu_screens.get_shop_monster_rects():
        if rect.collidepoint(mx, my):
            if buy_monster_unlock(app["save_data"], mkey):
                evaluate_achievements(app["save_data"])
                app["sound"].play("coin", pygame.time.get_ticks())
            return None
    return None

def _click_bestiary(event, mx, my, state, app):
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


def _click_settings(event, mx, my, state, app):
    if event.button != 1:
        return None
    save_data = app["save_data"]
    res_labels = app["get_resolution_labels"]()
    if state.resolution_open:
        for item in menu_screens.get_resolution_items(res_labels, scroll=state.resolution_scroll):
            if item["rect"].collidepoint((mx, my)):
                idx = item["idx"]
                save_data["settings"]["resolution"] = idx
                save.save_game(save_data)
                app["apply_display_mode"](save_data["settings"].get("fullscreen", False), idx)
                state.resolution_open = False
                return None
        state.resolution_open = False

    for slider in menu_screens.get_settings_sliders():
        if slider["rect"].inflate(20, 40).collidepoint((mx, my)):
            state.volume_drag = slider["action"]
            set_volume_from_mouse(slider, mx, app["sound"], save_data)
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
            app["apply_display_mode"](fs, save_data["settings"].get("resolution", 1))
        elif action == "back":
            state.game_mode = MODE_PAUSE if state.settings_from == "pause" else MODE_PREPARE
    return None


def _click_pause(event, mx, my, state, app):
    if event.button != 1:
        return None
    button = next((b for b in ui.get_menu_buttons() if b["rect"].collidepoint(mx, my)), None)
    if not button:
        return None
    action = button["action"]
    if action == "resume":
        state.game_mode = MODE_PLAYING
    elif action == "restart":
        app["start_new_run"]()
    elif action == "settings":
        state.settings_from = "pause"
        state.game_mode = MODE_SETTINGS
    elif action == "main_menu":
        meta.reward_after_run(state, app["save_data"], won=False)
        app["restart_game"]()
    elif action == "quit":
        return "quit"
    return None


def _click_end(event, mx, my, state, app):
    if event.button != 1:
        return None
    button = next((b for b in ui.get_end_buttons() if b["rect"].collidepoint(mx, my)), None)
    if button:
        if button["action"] == "restart":
            app["restart_game"]()
        elif button["action"] == "quit":
            return "quit"
    return None


def _click_top_hud(mx, my, state, app):
    mode = state.game_mode
    if mode == MODE_RECIPES and ui.get_recipes_back_button()["rect"].collidepoint(mx, my):
        state.game_mode = MODE_PLAYING
        return True
    button = next((b for b in ui.get_hud_buttons() if b["rect"].collidepoint(mx, my)), None)
    if not button:
        return False
    action = button["action"]
    if action == "start":
        if state.mp_enabled and state.mp_mode in ("coop", "versus"):
            if state.mp_role == "client":
                app["net"].send({"type": "cmd", "action": "toggle_ready"})
                return True
            else:
                state.mp_local_ready = not state.mp_local_ready
                if state.mp_local_ready and state.mp_peer_ready:
                    state.mp_local_ready = False
                    state.mp_peer_ready = False
                    if state.mp_mode == "versus":
                        app["start_versus_wave"]()
                    else:
                        app["start_wave"]()
                else:
                    state.wave_message = "Ожидание готовности Игрока 2..." if state.mp_local_ready else "Готовность снята"
                    state.wave_message_timer = 90
                return True

        if can_start_wave(state.tower_placed, state.wave_in_progress,
                          state.enemies_to_spawn, state.enemies,
                          state.wave_number, MAX_WAVES, endless=app["is_endless_mode"]()):
            app["start_wave"]()
    elif action == "menu":
        state.game_mode = MODE_PAUSE
    elif action == "recipes":
        if mode == MODE_RECIPES:
            state.game_mode = MODE_PLAYING
        else:
            state.recipe_book_scroll = 0
            state.game_mode = MODE_RECIPES
    elif action == "debug_menu":
        state.debug_menu_open = not state.debug_menu_open
    elif action == "speed":
        state.speed_level_index = (state.speed_level_index + 1) % len(SPEED_LEVELS)
        state.game_speed = SPEED_LEVELS[state.speed_level_index]
    return True


def _click_card_select(event, mx, my, state, app):
    if event.button == 1:
        if _click_top_hud(mx, my, state, app):
            return None
        for i in range(len(state.active_cards)):
            if ui.get_card_rect(i).collidepoint(mx, my):
                if state.mp_enabled and state.mp_role == "client":
                    app["net"].send({"type": "cmd", "action": "pick_card", "index": i})
                else:
                    pick_card(state, i)
                break
    return None
def _click_playing(event, mx, my, state, app):
    sound = app["sound"]
    is_client_net = (state.mp_enabled and state.mp_role == "client" and state.mp_mode in ("coop", "versus"))

    # Оверлей найма монстров сопернику (режим Две таверны)
    if state.versus_builder_open and event.button == 1:
        from game.core.net_sync import buy_versus_monster, clear_versus_queue
        panel, items, clear_btn, close_btn = menu_screens.get_versus_builder_rects()
        if close_btn.collidepoint((mx, my)) or not panel.collidepoint((mx, my)):
            state.versus_builder_open = False
            return None
        if clear_btn.collidepoint((mx, my)):
            if is_client_net:
                app["net"].send({"type": "cmd", "action": "clear_queue"})
            else:
                clear_versus_queue(state)
            return None
        for etype, rect in items:
            if rect.collidepoint((mx, my)):
                if is_client_net:
                    app["net"].send({"type": "cmd", "action": "buy_monster", "etype": etype})
                elif buy_versus_monster(state, etype):
                    sound.play("coin", pygame.time.get_ticks())
                return None
        return None

    # Во время просмотра поля соперника блокируем строительство
    if state.mp_view_enemy_field and state.wave_in_progress:
        if event.button == 1:
            _click_top_hud(mx, my, state, app)
        return None

    if event.button == 1:
        if _click_top_hud(mx, my, state, app):
            return None

        # Инфо-панель справа
        if state.info_panel_open and STATS_X <= mx < STATS_X + STATS_W and my > STATS_Y + STATS_H:
            for btn in ui.get_info_buttons():
                if btn["rect"].collidepoint((mx, my)):
                    cell = state.info_cell
                    data = state.placed_runes.get(cell)
                    if btn["action"] == "delete" and data:
                        if is_client_net:
                            app["net"].send({"type": "cmd", "action": "delete_obj", "cell": list(cell)})
                        else:
                            if data["type"] == "wall":
                                state.walls_placed = max(0, state.walls_placed - 1)
                            else:
                                state.tower_placed = False
                            del state.placed_runes[cell]
                        state.info_panel_open = False
                        state.info_cell = None
                        return None

                    if btn["action"] == "target" and data and data["type"] in ("tower", "recipe_tower"):
                        if is_client_net:
                            app["net"].send({"type": "cmd", "action": "cycle_target", "cell": list(cell)})
                        else:
                            cur = data.get("target_mode", TARGET_MODES[0])
                            data["target_mode"] = TARGET_MODES[(TARGET_MODES.index(cur) + 1) % len(TARGET_MODES)]
                        return None

            merge_cells = get_merge_cells(state.placed_runes, state.info_cell)
            if merge_cells and ui.get_info_merge_rect().collidepoint(mx, my):
                if is_client_net:
                    app["net"].send({"type": "cmd", "action": "merge_field", "cell": list(state.info_cell)})
                elif merge_rune_towers(merge_cells, state.placed_runes, state.tower_cooldowns):
                    sound.play("coin", pygame.time.get_ticks())
                return None

            available = get_available_recipes(
                state.info_cell, state.placed_runes, allowed_recipes=state.unlocked_recipes
            )
            if available:
                for i, rect in enumerate(ui.get_info_recipe_rects(len(available))):
                    if rect.collidepoint(mx, my):
                        if is_client_net:
                            app["net"].send({"type": "cmd", "action": "craft_recipe", "cell": list(state.info_cell), "rkey": available[i]})
                            state.info_panel_open = False
                            state.info_cell = None
                        else:
                            cells = get_recipe_cells(available[i], state.placed_runes, selected_cell=state.info_cell)
                            if cells:
                                create_recipe_tower(available[i], cells, state.placed_runes,
                                                    state.tower_cooldowns, selected_cell=state.info_cell)
                                state.info_panel_open = False
                                state.info_cell = None
                        return None
            return None

        # Панель руки слева
        if mx < HAND_W:
            if (not state.reroll_used
                    and 0 <= state.selected_rune_index < len(state.hand_runes)
                    and ui.get_reroll_button_rect().collidepoint(mx, my)):
                if is_client_net:
                    app["net"].send({"type": "cmd", "action": "reroll_hand", "hand_idx": state.selected_rune_index})
                elif reroll_hand_rune(state.hand_runes, state.selected_rune_index, allowed_runes=state.unlocked_runes):
                    state.reroll_used = True
                    sound.play("coin", pygame.time.get_ticks())
                return None

            total_hand = len(state.hand_runes)
            for i in range(total_hand):
                if ui.get_hand_rect(i, total_hand).collidepoint(mx, my):
                    state.selected_rune_index = -1 if state.selected_rune_index == i else i
                    break
            return None

        # Игровое поле (ЛКМ)
        if FIELD_Y <= my < FIELD_Y + FIELD_H and mx < FIELD_X + FIELD_W:
            gx, gy = (mx - FIELD_X) // CELL, (my - FIELD_Y) // CELL
            if (gx, gy) in CHECKPOINTS:
                return None

            cell_data = state.placed_runes.get((gx, gy))

            if is_client_net:
                if 0 <= state.selected_rune_index < len(state.hand_runes) and cell_data is not None:
                    app["net"].send({
                        "type": "cmd",
                        "action": "place_tower",
                        "gx": gx,
                        "gy": gy,
                        "hand_idx": state.selected_rune_index,
                    })
                    state.selected_rune_index = -1
                    return None
                if cell_data is not None:
                    state.info_panel_open = True
                    state.info_cell = (gx, gy)
                    state.selected_rune_index = -1
                else:
                    state.info_panel_open = False
                    state.info_cell = None
                return None

            if 0 <= state.selected_rune_index < len(state.hand_runes) and cell_data is not None:

                hand_rune = state.hand_runes[state.selected_rune_index]
                if can_merge_from_hand(state.placed_runes, (gx, gy), hand_rune):
                    state.hand_runes.pop(state.selected_rune_index)
                    cell_data["level"] = cell_data.get("level", 1) + 1
                    state.tower_cooldowns[(gx, gy)] = 0
                    state.selected_rune_index = -1
                    sound.play("coin", pygame.time.get_ticks())
                    return None

            placed_towers = sum(
                1 for p in state.placed_runes.values()
                if p.get("type") in ("tower", "recipe_tower")
            )
            can_place_starting = (state.wave_number == 0 and placed_towers < STARTING_TOWERS_LIMIT)

            if 0 <= state.selected_rune_index < len(state.hand_runes):
                if cell_data is not None and cell_data["type"] == "tower":
                    rune = state.hand_runes.pop(state.selected_rune_index)
                    state.placed_runes[(gx, gy)] = {"type": "tower", "rune": rune["type"], "level": rune["level"]}
                    state.tower_cooldowns[(gx, gy)] = 0
                    state.selected_rune_index = -1
                    sound.play("place", pygame.time.get_ticks())
                    return None

                if not state.tower_placed or can_place_starting:
                    if cell_data is not None and cell_data["type"] == "wall":
                        if placed_towers >= state.max_towers:
                            state.error_message = f"Лимит башен ({state.max_towers})! Замени или слей руны"
                            state.error_message_timer = 90
                            return None
                        rune = state.hand_runes.pop(state.selected_rune_index)
                        state.placed_runes[(gx, gy)] = {"type": "tower", "rune": rune["type"], "level": rune["level"]}
                        state.tower_cooldowns[(gx, gy)] = 0
                        state.tower_placed = True
                        state.selected_rune_index = -1
                        sound.play("place", pygame.time.get_ticks())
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

    # Игровое поле (ПКМ — установка стены)
    if event.button == 3:
        if FIELD_Y <= my < FIELD_Y + FIELD_H and FIELD_X <= mx < FIELD_X + FIELD_W:
            gx, gy = (mx - FIELD_X) // CELL, (my - FIELD_Y) // CELL
            if is_client_net:
                app["net"].send({"type": "cmd", "action": "place_wall", "gx": gx, "gy": gy})
                return None

            if state.walls_placed < state.max_walls:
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


def _click_recipes(event, mx, my, state, app):
    if event.button == 1:
        if _click_top_hud(mx, my, state, app):
            return None
        selected = ui.get_recipe_book_recipe_at((mx, my), state.recipe_book_scroll)
        if selected is not None:
            state.recipe_book_selected = selected
    return None


def _connect_to_addr(addr, state, app):
    net = app["net"]
    state.mp_ip_input = addr
    state.mp_status = f"Подключение к {addr}..."
    if net.connect_client(addr):
        state.mp_enabled = True
        state.mp_role = "client"
        state.mp_peer_connected = True
        state.mp_status = "Подключено к Хосту! Ожидание старта игры..."
        evaluate_achievements(app["save_data"])
        net.send({
            "type": "hello",
            "name": "Игрок 2",
            "unlocked_runes": list(get_unlocked_runes_set(app["save_data"])),
            "unlocked_recipes": list(get_unlocked_recipes_set(app["save_data"])),
        })
    else:
        state.mp_status = net.error


def _click_lobby(event, mx, my, state, app):
    if event.button != 1:
        return None
    net = app["net"]
    tab = getattr(state, "mp_lobby_tab", "create")

    # Клик по строке в списке лобби
    if tab == "list":
        all_lobbies = list(net.discovered_lobbies.values())
        for addr in app["save_data"].get("saved_servers", []):
            if not any(l["ip"] == addr for l in all_lobbies):
                all_lobbies.append({"name": addr, "mode": "coop", "ip": addr, "port": 25565})
        for lob, lrect in menu_screens.get_lobby_list_item_rects(all_lobbies):
            if lrect.collidepoint(mx, my):
                if state.mp_role == "host":
                    state.mp_status = "Вы уже создали это лобби! Для теста запустите второе окно игры."
                    return None
                target = lob["ip"] if ":" in lob["ip"] or lob.get("port", 25565) == 25565 else f"{lob['ip']}:{lob['port']}"
                _connect_to_addr(target, state, app)
                return None

    button = next((b for b in menu_screens.get_lobby_action_buttons(tab) if b["rect"].collidepoint(mx, my)), None)
    if not button:
        return None

    act = button["action"]
    if act == "tab_create":
        state.mp_lobby_tab = "create"
    elif act == "tab_list":
        state.mp_lobby_tab = "list"
        net.scan_lobbies()
    elif act == "tab_direct":
        state.mp_lobby_tab = "direct"
    elif act == "refresh_list":
        net.discovered_lobbies.clear()
        net.scan_lobbies()
        state.mp_status = "Поиск открытых лобби в сети..."
    elif act == "mode_coop":
        state.mp_mode = "coop"
        net.host_lobby_info["mode"] = "coop"
    elif act == "mode_versus":
        state.mp_mode = "versus"
        net.host_lobby_info["mode"] = "versus"
    elif act == "host":
        if net.start_host(mp_mode=state.mp_mode):
            state.mp_enabled = True
            state.mp_role = "host"
            state.mp_peer_connected = False
            state.mp_status = "Лобби открыто! Ожидание подключения второго игрока..."
        else:
            state.mp_status = net.error
    elif act == "join":
        _connect_to_addr(state.mp_ip_input, state, app)
    elif act == "save_ip":
        addr = state.mp_ip_input.strip()
        if addr:
            srv_list = app["save_data"].setdefault("saved_servers", [])
            if addr not in srv_list:
                srv_list.append(addr)
                save.save_game(app["save_data"])
            state.mp_status = f"Адрес {addr} добавлен в Список лобби!"
    elif act == "start_mp":
        if state.mp_role == "host" and state.mp_peer_connected:
            net.send({"type": "start_match", "mp_mode": state.mp_mode, "difficulty": state.difficulty})
            app["start_new_run"]()
    elif act == "back":
        net.close()
        state.mp_enabled = False
        state.mp_role = None
        state.mp_peer_connected = False
        state.game_mode = MODE_PREPARE
    return None

def _click_achievements(event, mx, my, state, app):
    if event.button != 1:
        return None
    back_btn, monster_rects = menu_screens.get_achievements_ui_rects()
    if back_btn.collidepoint((mx, my)):
        state.game_mode = MODE_PREPARE
        return None
    for mkey, rect in monster_rects:
        if rect.collidepoint((mx, my)):
            if buy_monster_unlock(app["save_data"], mkey):
                evaluate_achievements(app["save_data"])
                app["sound"].play("coin", pygame.time.get_ticks())
            break
    return None

CLICK_HANDLERS = {
    MODE_PREPARE:      _click_prepare,
    MODE_LOBBY:        _click_lobby,
    MODE_ACHIEVEMENTS: _click_achievements,
    MODE_SHOP:        _click_shop,
    MODE_BESTIARY:    _click_bestiary,
    MODE_SETTINGS:    _click_settings,
    MODE_PAUSE:       _click_pause,
    MODE_WIN:         _click_end,
    MODE_LOSE:        _click_end,
    MODE_CARD_SELECT: _click_card_select,
    MODE_PLAYING:     _click_playing,
    MODE_RECIPES:     _click_recipes,
}


def handle_click(event, state, app):
    mx, my = event.pos
    mode = state.game_mode

    if state.dmg_panel_open and mode in (MODE_PLAYING, MODE_RECIPES):
        if PANEL_RECT.collidepoint((mx, my)):
            handle_damage_panel_click(state, mx, my)
            return None

    if _handle_debug_overlays(event, mx, my, state):
        return None

    handler = CLICK_HANDLERS.get(mode)
    if handler is not None:
        return handler(event, mx, my, state, app)
    return None
