# ============================================================
#  MAIN.PY — точка входа игры Ale & Runes
#  Чистый контроллер: окно, ввод, игровой цикл и координация модулей
# ============================================================

import pygame
import ctypes
import math

from game.core.config import (
    WIDTH, HEIGHT, CELL,
    FIELD_W, FIELD_H, FIELD_X, FIELD_Y,
    DEBUG_X, DEBUG_Y, DEBUG_W, DEBUG_H,
    MODE_PLAYING, MODE_CARD_SELECT,
    MODE_PAUSE, MODE_WIN, MODE_LOSE,
    MODE_RECIPES, MODE_PREPARE, MODE_SHOP, MODE_BESTIARY, MODE_SETTINGS, MODE_LOBBY, MODE_ACHIEVEMENTS,
    COLOR_BG, get_font, ENEMY_TYPES,
)
from game.progression.unlocks import (
    evaluate_achievements, get_unlocked_runes_set, get_unlocked_recipes_set, is_monster_unlocked,
)

from game.core.network import NetworkManager
from game.core.net_sync import (
    build_coop_snapshot, apply_coop_snapshot, process_client_command,
    build_versus_snapshot, apply_versus_snapshot, process_versus_client_command,
    get_versus_wave_budget,
)
from game.core.game_rules import (
    MAX_WAVES, SPAWN_INTERVAL, WAVE_SPAWN_INTERVALS,
    TAVERN_DAMAGE_PER_ENEMY, RESOLUTIONS, DIFFICULTY_MODES,
)
from game.core.state import GameState
from game.core.input_router import handle_keydown, handle_click, set_volume_from_mouse
from game.core.combat_helpers import (
    damage_callback, splash_callback, aura_damage_callback,
    get_available_recipes, pick_target, get_aura_bonus, process_weather_tick,
    get_effective_tower_stats,
)
from game.core.damage_stats import get_aggregated_stats

from game.towers.towers_setup import RUNE_STATS, RECIPES, RUNE_COLORS, RUNE_COMBAT_PROPS
from game.towers.runes import generate_hand, get_recipe_cells, get_merge_cells
from game.towers.projectiles import Projectile
from game.towers.tower_effects import process_aura_tick

from game.enemies.enemy import Enemy
from game.enemies.enemy_abilities import get_tower_debuff_factor
from game.waves.waves_setup import BOSS_TYPES
from game.waves.wave_manager import build_wave_queue, can_start_wave
from game.progression.cards_logic import show_cards, should_show_cards
from game.progression.pantheon import PATRON_GODS, WEATHER_EVENTS, apply_patron_to_state, roll_wave_weather
from game.progression import save, meta

from game.media.sound import SoundManager
from game.media.discord_rpc import DiscordRPC

from ui import ui, menu_screens
from ui.field_renderer import draw_field
from ui.boss_fx import draw_boss_bars
from ui.tavern_menu import MenuTransition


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


menu_transition = MenuTransition()


def end_frame():
    if real_screen is None or logical_surface is None:
        return
    menu_transition.draw(logical_surface, pygame.time.get_ticks())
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
net = NetworkManager()

_orig_sound_play = sound.play
def _net_sound_play(name, now_ms):
    _orig_sound_play(name, now_ms)
    if state.mp_enabled and state.mp_role == "host" and name != "click":
        state.net_sound_events.append(name)
sound.play = _net_sound_play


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
    net.close()
    state = make_initial_state()
    state.difficulty = prev_diff
    state.patron_god = prev_god
    state.game_mode = MODE_PREPARE

def start_new_run():
    global state
    prev_diff = getattr(state, "difficulty", "normal")
    prev_god = getattr(state, "patron_god", "none")
    prev_mp_enabled = getattr(state, "mp_enabled", False)
    prev_mp_role = getattr(state, "mp_role", None)
    prev_mp_mode = getattr(state, "mp_mode", "coop")
    prev_mp_conn = getattr(state, "mp_peer_connected", False)
    prev_p2_runes = set(getattr(state, "p2_unlocked_runes", set()))
    prev_p2_recipes = set(getattr(state, "p2_unlocked_recipes", set()))

    evaluate_achievements(save_data)
    state = make_initial_state()
    state.difficulty = prev_diff
    state.patron_god = prev_god
    state.mp_enabled = prev_mp_enabled
    state.mp_role = prev_mp_role
    state.mp_mode = prev_mp_mode
    state.mp_peer_connected = prev_mp_conn

    state.unlocked_runes = get_unlocked_runes_set(save_data)
    state.unlocked_recipes = get_unlocked_recipes_set(save_data)
    state.unlocked_monsters = {m for m in ENEMY_TYPES if is_monster_unlocked(save_data, m)}
    state.p2_unlocked_runes = prev_p2_runes or set(state.unlocked_runes)
    state.p2_unlocked_recipes = prev_p2_recipes or set(state.unlocked_recipes)

    meta.apply_bonuses_to_state(state, save_data)
    apply_patron_to_state(state)
    extra = meta.get_extra_runes(save_data)
    luck = meta.get_rune_luck(save_data) + state.bonus_rune_luck
    state.hand_runes = generate_hand(1, extra, luck, allowed_runes=state.unlocked_runes)

    if state.mp_enabled and state.mp_mode == "coop":
        state.p2_hand_runes = generate_hand(1, extra, luck, allowed_runes=state.p2_unlocked_runes)
        if state.mp_role == "host":
            state.max_walls = max(1, state.max_walls // 2)
    elif state.mp_enabled and state.mp_mode == "versus" and state.mp_role == "host":
        p2 = make_initial_state()
        p2.difficulty = prev_diff
        p2.patron_god = prev_god
        p2.unlocked_runes = set(state.p2_unlocked_runes)
        p2.unlocked_recipes = set(state.p2_unlocked_recipes)
        p2.unlocked_monsters = set(state.unlocked_monsters)
        meta.apply_bonuses_to_state(p2, save_data)
        apply_patron_to_state(p2)
        p2.hand_runes = generate_hand(1, extra, luck, allowed_runes=p2.unlocked_runes)
        p2.versus_budget = get_versus_wave_budget(1)
        p2.game_mode = MODE_PLAYING
        state.p2_state = p2
        state.versus_budget = get_versus_wave_budget(1)
    state.game_mode = MODE_PLAYING

def start_versus_wave():
    """Запускает волну в режиме Двух таверн: каждый игрок получает монстров, купленных соперником."""
    p2 = state.p2_state
    if p2 is None:
        return
    state.versus_builder_open = False
    p2.versus_builder_open = False

    # Волна Игрока 1 = то, что набрал Игрок 2 (или базовая, если очередь пуста)
    state.debug_override_wave = list(p2.versus_send_queue) if p2.versus_send_queue else None
    p2.debug_override_wave = list(state.versus_send_queue) if state.versus_send_queue else None
    state.versus_send_queue.clear()
    p2.versus_send_queue.clear()

    start_wave()

    # Запускаем волну на поле Игрока 2
    p2.wave_number += 1
    p2.spawn_queue = build_wave_queue(
        p2.wave_number,
        override_wave=p2.debug_override_wave,
        allowed_monsters=p2.unlocked_monsters or None,
    )
    p2.debug_override_wave = None
    p2.enemies_to_spawn = len(p2.spawn_queue)
    p2.wave_total = len(p2.spawn_queue)
    p2.wave_tavern_damage = 0
    p2.spawn_timer = 0
    p2.spawn_interval = WAVE_SPAWN_INTERVALS.get(p2.wave_number, SPAWN_INTERVAL)
    p2.wave_rewarded = False
    p2.wave_in_progress = True
    p2.selected_rune_index = -1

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

    state.spawn_queue = build_wave_queue(
        state.wave_number,
        override_wave=state.debug_override_wave,
        allowed_monsters=state.unlocked_monsters or None,
    )
    state.debug_override_wave = None
    sound.boss_wave = any(key in BOSS_TYPES for key in state.spawn_queue)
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
    sound.play("wave_start", pygame.time.get_ticks())

APP_CONTEXT = {
    "save_data": save_data,
    "sound": sound,
    "net": net,
    "start_new_run": start_new_run,
    "restart_game": restart_game,
    "start_wave": start_wave,
    "start_versus_wave": start_versus_wave,
    "is_endless_mode": is_endless_mode,
    "apply_display_mode": apply_display_mode,
    "get_resolution_labels": get_resolution_labels,
}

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
            if etype in BOSS_TYPES:
                state.boss_intro = (etype, pygame.time.get_ticks())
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
            weather = WEATHER_EVENTS.get(state.active_weather, {})
            dealt_poison = e.take_damage(
                poison_tick * weather.get("dot_aura_mult", 1.0), "poison", delivery="poison")
            damage_callback(
                state,
                dealt_poison,
                e.poison_source_type or "rune",
                e.poison_source_key or "Эйваз",
                e if int(e.poison_timer) % 30 == 0 else None,
                getattr(e, "poison_source_cell", None),
                shown_damage=max(1, round(dealt_poison * 30)),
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
        combat_stats = get_effective_tower_stats(state, data)

        if attack_mode == "aura":
            process_aura_tick(
                tower_cx, tower_cy, source_type, source_key, (gx, gy),
                combat_stats, state.enemies,
                lambda d, st, sk, tgt=None, sc=None: aura_damage_callback(state, d, st, sk, tgt, sc),
                gs
            )
            continue

        dmg = combat_stats.get("damage", 0)
        rng = combat_stats.get("range", 0)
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
            new_proj.patron_god = state.patron_god
            new_proj.extra_crit_chance = (
                god_cfg.get("global_crit_bonus", 0.0) + w_cfg.get("global_crit_bonus", 0.0)
            )
            sound.play_attack(source_type, source_key, pygame.time.get_ticks())
            state.projectiles.append(new_proj)
            state.tower_cooldowns[(gx, gy)] = cd_max

    # Снаряды, текст и молнии
    for p in state.projectiles[:]:
        if not p.update(
            gs, state.enemies,
            lambda d, st, sk, tgt=None, sc=None: damage_callback(
                state, d, st, sk, tgt, sc, hit_callback=sound.play_enemy_hit),
            lambda x, y, r, d, rk, ex, ds="physical", sc=None: splash_callback(
                state, x, y, r, d, rk, ex, ds, sc, hit_callback=sound.play_enemy_hit),
            state.lightning_effects, hit_callback=sound.play_impact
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
        state.run_silver = meta.reward_after_run(state, save_data, won=False)
        evaluate_achievements(save_data, state)
        state.game_mode = MODE_LOSE
        sound.play("lose", pygame.time.get_ticks())

    elif state.wave_in_progress and state.enemies_to_spawn == 0 and not state.enemies:
        state.wave_in_progress = False
        evaluate_achievements(save_data, state)
        state.unlocked_runes = get_unlocked_runes_set(save_data)
        state.unlocked_recipes = get_unlocked_recipes_set(save_data)

        if not is_endless_mode() and state.wave_number >= MAX_WAVES:
            state.run_silver = meta.reward_after_run(state, save_data, won=True)
            evaluate_achievements(save_data, state)
            state.game_mode = MODE_WIN
            sound.play("win", pygame.time.get_ticks())
        elif not state.wave_rewarded:
            state.wave_rewarded = True
            if is_endless_mode():
                save.update_endless_record(save_data, state.wave_number)
            sound.play("coin", pygame.time.get_ticks())

            w_cfg = WEATHER_EVENTS.get(state.active_weather, {})
            if state.tavern_regen > 0 and not w_cfg.get("disable_regen", False):
                before_heal = state.tavern_hp
                state.tavern_hp = min(state.max_tavern_hp, state.tavern_hp + state.tavern_regen)
                if state.patron_god == "freya" and state.tavern_hp > before_heal:
                    state.lightning_effects.append({
                        "kind": "patron_impact", "patron": "freya",
                        "amount": state.tavern_hp - before_heal, "timer": 78, "max_timer": 78,
                    })

            state.active_weather = None
            state.reroll_used = False
            state.p2_reroll_used = False

            state.hand_runes = generate_hand(
                state.wave_number,
                meta.get_extra_runes(save_data),
                meta.get_rune_luck(save_data) + state.bonus_rune_luck,
                placed_runes=state.placed_runes,
                allowed_runes=state.unlocked_runes,
            )
            if state.mp_enabled and state.mp_mode == "coop":
                state.p2_hand_runes = generate_hand(
                    state.wave_number,
                    meta.get_extra_runes(save_data),
                    meta.get_rune_luck(save_data) + state.bonus_rune_luck,
                    placed_runes=state.placed_runes,
                    allowed_runes=state.p2_unlocked_runes,
                )
            state.selected_rune_index = -1
            state.walls_placed = 0
            state.tower_placed = False
            state.p2_walls_placed = 0
            state.p2_tower_placed = False
            state.mp_view_enemy_field = False
            if state.mp_enabled and state.mp_mode == "versus":
                state.versus_budget += get_versus_wave_budget(state.wave_number + 1)

            if should_show_cards(state.wave_number):
                show_cards(state)


# ============================================================
#  ПОМОЩНИКИ ИНТЕРФЕЙСА
# ============================================================
def any_hover_interactive():
    mxh, myh = pygame.mouse.get_pos()
    mode = state.game_mode
    checks = []
    if mode == MODE_CARD_SELECT:
        return (any(ui.get_card_rect(i).collidepoint(mxh, myh) for i in range(len(state.active_cards)))
                or any(b["rect"].collidepoint(mxh, myh) for b in ui.get_hud_buttons()))
    if mode in (MODE_PLAYING, MODE_RECIPES):
        checks.append([b["rect"] for b in ui.get_hud_buttons()])
        total_hand = len(state.hand_runes)
        if not state.reroll_used and 0 <= state.selected_rune_index < total_hand:
            checks.append([ui.get_reroll_button_rect()])
        checks.append([ui.get_hand_rect(i, total_hand) for i in range(total_hand)])
        if FIELD_X <= mxh < FIELD_X + FIELD_W and FIELD_Y <= myh < FIELD_Y + FIELD_H:
            if ((mxh - FIELD_X) // CELL, (myh - FIELD_Y) // CELL) in state.placed_runes:
                return True
    if state.info_panel_open:
        checks.append([b["rect"] for b in ui.get_info_buttons()])
        if state.info_cell:
            avail_rec = get_available_recipes(
                state.info_cell, state.placed_runes, allowed_recipes=state.unlocked_recipes
            )
            if avail_rec:
                checks.append(ui.get_info_recipe_rects(len(avail_rec)))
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
            handle_keydown(event, state, APP_CONTEXT)
        elif event.type == pygame.MOUSEBUTTONDOWN:
            if event.button == 1:
                sound.play("click", pygame.time.get_ticks())
            if handle_click(event, state, APP_CONTEXT) == "quit":
                running = False
        elif event.type == pygame.MOUSEMOTION and state.volume_drag and state.game_mode == MODE_SETTINGS:
            for slider in menu_screens.get_settings_sliders():
                if slider["action"] == state.volume_drag:
                    set_volume_from_mouse(slider, event.pos[0], sound, save_data)
        elif event.type == pygame.MOUSEBUTTONUP and event.button == 1 and state.volume_drag:
            state.volume_drag = None
            save.save_game(save_data)
        elif event.type == pygame.MOUSEWHEEL:
            # Панель урона (Q): если открыта и курсор над ней — крутим её список
            if (state.game_mode == MODE_RECIPES
                    and ui.RECIPE_BOOK_LIST_RECT.collidepoint(pygame.mouse.get_pos())):
                state.recipe_book_scroll = max(
                    0, min(state.recipe_book_scroll - event.y,
                           ui.get_recipe_book_scroll_max())
                )
            elif state.debug_open:
                mx, my = pygame.mouse.get_pos()
                if pygame.Rect(DEBUG_X, DEBUG_Y, DEBUG_W, DEBUG_H).collidepoint((mx, my)):
                    state.debug_scroll = max(0, state.debug_scroll - event.y * 30)
            elif state.game_mode == MODE_BESTIARY:
                max_scroll = menu_screens.get_bestiary_max_scroll(state.bestiary_tab)
                state.bestiary_scroll = max(0, min(state.bestiary_scroll - event.y * 45, max_scroll))
            elif state.game_mode == MODE_ACHIEVEMENTS:
                state.achievements_scroll = max(0, min(state.achievements_scroll - event.y * 45, 220))
            elif state.game_mode == MODE_SETTINGS and state.resolution_open:
                max_scroll = max(0, len(RESOLUTIONS) - menu_screens.DROPDOWN_VISIBLE)
                state.resolution_scroll = max(0, min(state.resolution_scroll - event.y, max_scroll))

    for msg in net.poll_messages():
        mtype = msg.get("type")
        if mtype == "system":
            ev = msg.get("event")
            if ev == "peer_connected":
                state.mp_peer_connected = True
                state.mp_disconnected_pause = False
                state.mp_status = f"Игрок 2 подключился ({msg.get('addr', '')})! Можно начинать."
            elif ev == "peer_disconnected":
                state.mp_peer_connected = False
                state.mp_status = "Соединение с напарником разорвано."
                if state.game_mode not in (MODE_PREPARE, MODE_LOBBY, MODE_WIN, MODE_LOSE):
                    state.mp_disconnected_pause = True
            elif ev == "peer_reconnecting":
                state.mp_reconnect_attempt = msg.get("attempt", 1)
                state.mp_disconnected_pause = True
            elif ev == "peer_reconnected":
                state.mp_peer_connected = True
                state.mp_disconnected_pause = False
                state.mp_reconnect_attempt = 0
                net.send({
                    "type": "hello",
                    "name": "Игрок 2",
                    "unlocked_runes": list(get_unlocked_runes_set(save_data)),
                    "unlocked_recipes": list(get_unlocked_recipes_set(save_data)),
                })
        elif mtype == "hello" and state.mp_role == "host":
            state.p2_unlocked_runes = set(msg.get("unlocked_runes", []))
            state.p2_unlocked_recipes = set(msg.get("unlocked_recipes", []))
        elif mtype == "start_match" and state.mp_role == "client":
            state.mp_mode = msg.get("mp_mode", "coop")
            state.difficulty = msg.get("difficulty", "normal")
            start_new_run()
        elif mtype == "cmd" and state.mp_role == "host":
            if state.mp_mode == "coop":
                process_client_command(state, msg, APP_CONTEXT)
            elif state.mp_mode == "versus":
                process_versus_client_command(state, msg, APP_CONTEXT)
        elif mtype == "snapshot" and state.mp_role == "client":
            if state.mp_mode == "coop":
                apply_coop_snapshot(state, msg, sound=sound)
        elif mtype == "versus_snapshot" and state.mp_role == "client":
            if state.mp_mode == "versus":
                apply_versus_snapshot(state, msg, sound=sound)

    sound.update_music(state.game_mode in (MODE_PREPARE, MODE_LOBBY, MODE_SHOP, MODE_BESTIARY, MODE_SETTINGS, MODE_PAUSE))
    discord_rpc.update(state)
    if state.game_mode in (MODE_PLAYING, MODE_RECIPES) and not state.mp_disconnected_pause:
        if not state.mp_enabled or state.mp_role == "host":
            update_logic(delta_frames * state.game_speed)
            if state.mp_enabled and state.mp_mode == "versus" and state.p2_state is not None:
                p1_ref = state
                state = state.p2_state
                update_logic(delta_frames * p1_ref.game_speed)
                state = p1_ref
                if state.game_mode == MODE_LOSE:
                    state.p2_state.game_mode = MODE_WIN
                elif state.p2_state.game_mode == MODE_LOSE:
                    state.game_mode = MODE_WIN

    if state.mp_enabled and state.mp_role == "host" and state.mp_peer_connected:
        state.net_sync_timer = (state.net_sync_timer + 1) % 3
        if state.net_sync_timer == 0:
            if state.mp_mode == "coop":
                net.send(build_coop_snapshot(state))
                state.net_sound_events.clear()
            elif state.mp_mode == "versus" and state.p2_state is not None:
                net.send(build_versus_snapshot(state, state.p2_state))

    # --- Отрисовка кадра ---
    menu_transition.begin(screen, state.game_mode == MODE_PREPARE, pygame.time.get_ticks())
    if state.game_mode in (MODE_WIN, MODE_LOSE):
        client = state.mp_enabled and state.mp_role == "client"
        sources = state.remote_top_sources if client else get_aggregated_stats(state)[0]
        state.hovered_end_button = ui.draw_end_screen(
            screen, state.game_mode == MODE_WIN, state.wave_number, MAX_WAVES,
            state.tavern_hp, state.max_tavern_hp, sources, state.total_damage,
            reward=state.run_silver, wave_in_progress=state.wave_in_progress,
            endless=is_endless_mode(), client=client)
        ui.set_hand_cursor(state.hovered_end_button >= 0)
        end_frame()
        continue
    if state.game_mode == MODE_PREPARE:
        best_endless = save_data.get("stats", {}).get("best_endless_wave", 0)
        state.hovered_prepare = menu_screens.draw_prepare_screen(
            screen, save_data["silver"], state.difficulty, best_endless, state.patron_god
        )
        ui.set_hand_cursor(state.hovered_prepare >= 0)
        end_frame()
        continue
    screen.fill(COLOR_BG)
    viewed_state = state
    if (state.mp_enabled and state.mp_mode == "versus"
            and state.wave_in_progress and state.mp_view_enemy_field):
        if state.mp_role == "host" and state.p2_state is not None:
            viewed_state = state.p2_state
        elif state.mp_role == "client" and state.enemy_field_view is not None:
            enemy_proxy = make_initial_state()
            enemy_proxy.placed_runes = state.enemy_field_view["placed_runes"]
            enemy_proxy.enemies = state.enemy_field_view["enemies"]
            enemy_proxy.projectiles = state.enemy_field_view["projectiles"]
            enemy_proxy.tavern_hp = state.enemy_field_view["tavern_hp"]
            enemy_proxy.max_tavern_hp = state.enemy_field_view["max_tavern_hp"]
            enemy_proxy.boss_intro = state.enemy_field_view.get("boss_intro")
            enemy_proxy.remote_patron = state.enemy_field_view["patron"]
            enemy_proxy.lightning_effects = state.enemy_field_view["patron_effects"]
            viewed_state = enemy_proxy
        draw_field(screen, viewed_state)
        banner = get_font(22, bold=True).render("ПОЛЕ СОПЕРНИКА (TAB — вернуться к своему)", True, (255, 190, 100))
        screen.blit(banner, banner.get_rect(center=(WIDTH // 2, 74)))
    else:
        draw_field(screen, state)


    if (state.game_mode in (MODE_PLAYING, MODE_RECIPES)
            and not state.choice_panel_open and state.selected_rune_index < 0):
        mxh, myh = pygame.mouse.get_pos()
        if FIELD_X <= mxh < FIELD_X + FIELD_W and FIELD_Y <= myh < FIELD_Y + FIELD_H:
            gxh, gyh = (mxh - FIELD_X) // CELL, (myh - FIELD_Y) // CELL
            hdata = state.placed_runes.get((gxh, gyh))
            if hdata:
                effective = get_effective_tower_stats(state, hdata) if hdata["type"] != "wall" else None
                ui.draw_range_preview(screen, (gxh, gyh), hdata, state.rune_stats, effective,
                                      state.remote_patron or state.patron_god)
                ui.draw_tower_tooltip(screen, hdata, state.rune_stats, mxh, myh, effective)

    if state.debug_open:
        state.debug_hovered, state.debug_items = ui.draw_debug_panel(
            screen, state.debug_scroll, state.debug_selected
        )
    if state.info_panel_open:
        ui.draw_info_panel(
            screen, state.placed_runes, state.info_cell, state.rune_stats,
            available_recipes=get_available_recipes(
                state.info_cell, state.placed_runes, allowed_recipes=state.unlocked_recipes
            ),
            aura_bonus=get_aura_bonus(state, state.info_cell, state.placed_runes),
            recipe_stats=state.recipe_stats,
            can_merge=bool(get_merge_cells(state.placed_runes, state.info_cell)),
        )
    else:
        ui.draw_build_help(screen, viewed_state.tavern_hp, viewed_state.max_tavern_hp)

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
            max_towers=state.max_towers,
        )

    agg_sources, agg_total = get_aggregated_stats(state)
    ui.draw_stats_panel(screen, agg_sources, agg_total)
    is_mp_ready_phase = (state.mp_enabled and state.mp_mode in ("coop", "versus") and not state.wave_in_progress)
    hud_state = {
        "wave_number": state.wave_number,
        "max_waves": MAX_WAVES,
        "endless": is_endless_mode(),
        "game_speed": state.game_speed,
        "can_start": True if is_mp_ready_phase else can_start_wave(
            state.tower_placed, state.wave_in_progress,
            state.enemies_to_spawn, state.enemies,
            state.wave_number, MAX_WAVES, endless=is_endless_mode()
        ),
    }
    state.hovered_hud_button = ui.draw_hud_top(screen, hud_state)
    draw_boss_bars(screen, viewed_state.enemies)
    if state.active_weather:
        ui.draw_weather_banner(screen, WEATHER_EVENTS.get(state.active_weather))
    ui.draw_messages(screen, state.wave_message, state.wave_message_timer,
                     state.error_message, state.error_message_timer)

    mode = state.game_mode
    if mode == MODE_LOBBY:
        state.hovered_lobby = menu_screens.draw_lobby_screen(
            screen,
            state,
            net.get_local_ip(),
            discovered=net.discovered_lobbies,
            saved_servers=save_data.get("saved_servers", []),
            upnp_status=net.upnp_status,
        )
        ui.set_hand_cursor(state.hovered_lobby >= 0)
        end_frame()
        continue

    if mode == MODE_ACHIEVEMENTS:
        state.hovered_achievements = menu_screens.draw_achievements_screen(
            screen, save_data, state.achievements_scroll
        )
        ui.set_hand_cursor(state.hovered_achievements >= 0)
        end_frame()
        continue

    if mode == MODE_SHOP:
        state.hovered_shop = menu_screens.draw_shop_screen(
            screen, save_data, state.shop_upgrades, save.get_upgrade_price, state.shop_purchase
        )
        ui.set_hand_cursor(state.hovered_shop >= 0)
        end_frame()
        continue

    if mode == MODE_BESTIARY:
        hovered_bestiary, _ = menu_screens.draw_bestiary_screen(
            screen, state.bestiary_tab, state.bestiary_selected, state.bestiary_scroll,
            wave_builder=state.bestiary_wave_builder,
            custom_wave=state.debug_custom_wave,
            save_data=save_data,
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
            from_pause=state.settings_from == "pause",
        )
        ui.set_hand_cursor(state.hovered_settings >= 0)
        end_frame()
        continue

    if state.versus_builder_open and mode == MODE_PLAYING and not state.wave_in_progress:
        menu_screens.draw_versus_builder_overlay(screen, state)

    if mode == MODE_CARD_SELECT:
        state.hovered_card = ui.draw_cards(screen, state.active_cards)


    if state.debug_menu_open and mode in (MODE_PLAYING, MODE_RECIPES, MODE_CARD_SELECT):
        ui.draw_debug_dropdown(screen, state)
    elif mode == MODE_PAUSE:
        state.hovered_menu_button = ui.draw_pause_menu(screen)
    elif mode == MODE_RECIPES:
        ui.draw_recipes_overlay(
            screen, state.hand_runes, state.placed_runes, get_recipe_cells,
            state.recipe_book_selected, state.recipe_book_scroll
        )
    if state.mp_enabled and state.mp_disconnected_pause:
        ov = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        ov.fill((8, 12, 20, 205))
        screen.blit(ov, (0, 0))
        if state.mp_role == "host":
            msg1 = "СВЯЗЬ С ИГРОКОМ 2 ПОТЕРЯНА"
            msg2 = "Матч на паузе. Ожидание переподключения... (ESC — меню паузы)"
        else:
            msg1 = "СВЯЗЬ С ХОСТОМ ПОТЕРЯНА"
            msg2 = f"Авто-переподключение... Попытка {state.mp_reconnect_attempt}/30 (ESC — меню паузы)"
        s1 = get_font(30, bold=True).render(msg1, True, (255, 130, 120))
        s2 = get_font(19).render(msg2, True, (220, 225, 235))
        screen.blit(s1, s1.get_rect(center=(WIDTH // 2, HEIGHT // 2 - 24)))
        screen.blit(s2, s2.get_rect(center=(WIDTH // 2, HEIGHT // 2 + 22)))

    ui.set_hand_cursor(any_hover_interactive())
    end_frame()

net.close()
discord_rpc.close()
pygame.quit()
