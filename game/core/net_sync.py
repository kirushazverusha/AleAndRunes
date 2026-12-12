# ============================================================
#  NET_SYNC.PY — упаковка снимков состояния и обработка команд коопа
#  Расположение: game/core/net_sync.py
# ============================================================

import pygame
from game.core.config import MODE_WIN, MODE_LOSE
from game.core.damage_stats import get_aggregated_stats
from game.core.config import CHECKPOINTS, TAVERN_X, TAVERN_Y, SPAWN_X, SPAWN_Y, ENEMY_TYPES
from game.core.game_rules import STARTING_TOWERS_LIMIT, TARGET_MODES
from game.towers.towers_setup import RECIPES
from game.towers.runes import (
    get_recipe_cells, get_merge_cells, reroll_hand_rune,
)
from game.waves.wave_manager import is_path_valid, create_recipe_tower, merge_rune_towers
from game.waves.waves_setup import BOSS_TYPES
from game.progression.cards_logic import pick_card
from ui.tower_fx import start_tower_effect, sync_tower_effects


class RemoteEnemy:
    """Лёгкий объект врага для отрисовки на стороне Клиента через draw_field."""

    def __init__(self, d):
        self.type_key = d["t"]
        self.name = ENEMY_TYPES.get(self.type_key, {}).get("name", self.type_key)
        self.x = d["x"]
        self.y = d["y"]
        self.hp = d["hp"]
        self.max_hp = d["mhp"]
        self.color = tuple(ENEMY_TYPES.get(self.type_key, {}).get("color", (200, 60, 60)))
        self.radius = ENEMY_TYPES.get(self.type_key, {}).get("radius", 14)
        self.alive = d.get("al", True)
        self.animation_state = d.get("st", "walk")
        self.animation_frame = d.get("fr", 0)
        self.facing = d.get("fc", -1)
        self.hit_flash_timer = 0
        self.slow_timer = d.get("sl", 0)
        self.aura_slow_timer = 0
        self.projectile_slow_timer = 0
        self.poison_timer = d.get("ps", 0)
        self.stun_timer = d.get("sn", 0)
        self.burning_timer = d.get("br", 0)
        self.mark_timer = d.get("mk", 0)
        self.shield_active_timer = d.get("sh", 0)
        self.nix_invulnerable = d.get("nx", False)
        self.abilities = set(ENEMY_TYPES.get(self.type_key, {}).get("abilities", []))
        self.path = []


class RemoteProjectile:
    """Лёгкий снаряд для отрисовки на стороне Клиента."""

    def __init__(self, d):
        self.x = d["x"]
        self.y = d["y"]
        self.color = tuple(d["c"])
        self.source_type = d["st"]
        self.source_key = d["sk"]
        self.visual_level = d.get("lv", 1)
        self.target = type("T", (), {"x": d["tx"], "y": d["ty"]})()

    def draw(self, surface, draw_circle_func):
        from game.towers.projectiles import Projectile
        Projectile.draw(self, surface, draw_circle_func)


def _patron_view(state):
    """Не передаём историю частиц, только текущую фазу видимых эффектов."""
    if state.patron_god == "none":
        return {}
    events = []
    for event in reversed(state.lightning_effects):
        if event.get("kind") == "patron_impact":
            events.append([round(event["timer"], 2), round(event.get("x", 0)),
                           round(event.get("y", 0)), event.get("amount", 0)])
            if len(events) == 16:
                break
    return {"patron_view": [state.patron_god, events]}


def _read_patron_view(snapshot):
    key, events = snapshot.get("patron_view", ["none", []])
    if key not in ("odin", "thor", "freya", "loki"):
        return "none", []
    return key, [
        {"kind": "patron_impact", "patron": key, "timer": timer,
         "max_timer": 78 if key == "freya" else 18, "x": x, "y": y, "amount": amount}
        for timer, x, y, amount in reversed(events)
    ]


def build_coop_snapshot(state):
    """Формирует компактный снимок состояния игры на стороне Хоста для отправки Клиенту."""
    runes_serialized = {
        f"{gx},{gy}": data for (gx, gy), data in state.placed_runes.items()
    }
    enemies_serialized = [
        {
            "t": e.type_key,
            "x": round(e.x, 1),
            "y": round(e.y, 1),
            "hp": round(e.hp, 1),
            "mhp": e.max_hp,
            "al": e.alive,
            "st": e.animation_state,
            "fr": e.animation_frame,
            "fc": e.facing,
            "sl": 1 if e.slow_timer > 0 or e.aura_slow_timer > 0 else 0,
            "ps": 1 if e.poison_timer > 0 else 0,
            "sn": 1 if e.stun_timer > 0 else 0,
            "br": 1 if e.burning_timer > 0 else 0,
            "mk": 1 if e.mark_timer > 0 else 0,
            "sh": 1 if getattr(e, "shield_active_timer", 0) > 0 else 0,
            "nx": bool(getattr(e, "nix_invulnerable", False)),
        }
        for e in state.enemies
    ]
    projs_serialized = [
        {
            "x": round(p.x, 1),
            "y": round(p.y, 1),
            "tx": round(p.target.x, 1),
            "ty": round(p.target.y, 1),
            "c": list(p.color),
            "st": p.source_type,
            "sk": p.source_key,
            "lv": p.visual_level,
        }
        for p in state.projectiles
    ]
    return {
        "type": "snapshot",
        **({"top_sources": get_aggregated_stats(state)[0][:3]}
           if state.game_mode in (MODE_WIN, MODE_LOSE) else {}),
        **_patron_view(state),
        "game_mode": state.game_mode,
        "wave_number": state.wave_number,
        "wave_in_progress": state.wave_in_progress,
        "enemies_to_spawn": state.enemies_to_spawn,
        "tavern_hp": state.tavern_hp,
        "max_tavern_hp": state.max_tavern_hp,
        "tavern_regen": state.tavern_regen,
        "tavern_flash": state.tavern_flash,
        "total_damage": state.total_damage,
        "game_speed": state.game_speed,
        "active_weather": state.active_weather,
        "wave_message": state.wave_message,
        "wave_message_timer": state.wave_message_timer,
        "placed_runes": runes_serialized,
        "enemies": enemies_serialized,
        "projectiles": projs_serialized,
        "p2_hand": state.p2_hand_runes,
        "p2_walls": state.p2_walls_placed,
        "p2_max_walls": max(1, state.max_walls // 2),
        "p2_tower_placed": state.p2_tower_placed,
        "p2_reroll_used": state.p2_reroll_used,
        "p1_ready": state.mp_local_ready,
        "p2_ready": state.mp_peer_ready,
        "p2_unlocked_recipes": list(state.p2_unlocked_recipes),
        "sounds": list(dict.fromkeys(state.net_sound_events)),
        "active_cards": [
            [c[0], c[1], None, c[3], c[4], c[5] if len(c) > 5 else "common"]
            for c in state.active_cards
        ],
    }


def _sync_boss_intro(previous_enemies, enemies, intro):
    """Infer local boss introductions from live counts, without protocol fields.

    If several types appear together, the first type in the new snapshot wins.
    Equal counts cannot identify a replacement boss without network identities.
    """
    previous_counts = {}
    counts = {}
    for group, result in ((previous_enemies, previous_counts), (enemies, counts)):
        for enemy in group:
            if enemy.type_key in BOSS_TYPES and enemy.alive and enemy.hp > 0:
                result[enemy.type_key] = result.get(enemy.type_key, 0) + 1
    for type_key, count in counts.items():
        if count > previous_counts.get(type_key, 0):
            return (type_key, pygame.time.get_ticks())
    if intro is not None and intro[0] in counts:
        return intro
    return None


def apply_coop_snapshot(state, snap, sound=None):
    """Применяет снимок от Хоста к состоянию Клиента."""
    state.game_mode = snap["game_mode"]
    state.remote_patron, effects = _read_patron_view(snap)
    state.lightning_effects = [
        e for e in state.lightning_effects if e.get("kind") != "patron_impact"
    ] + effects
    state.wave_number = snap["wave_number"]
    state.wave_in_progress = snap["wave_in_progress"]
    state.enemies_to_spawn = snap["enemies_to_spawn"]
    state.tavern_hp = snap["tavern_hp"]
    state.max_tavern_hp = snap["max_tavern_hp"]
    state.tavern_regen = snap["tavern_regen"]
    state.tavern_flash = snap["tavern_flash"]
    state.total_damage = snap["total_damage"]
    state.remote_top_sources = snap.get("top_sources", [])
    state.game_speed = snap["game_speed"]
    state.active_weather = snap["active_weather"]
    state.wave_message = snap["wave_message"]
    state.wave_message_timer = snap["wave_message_timer"]

    new_runes = {}
    for k, v in snap["placed_runes"].items():
        gx_s, gy_s = k.split(",")
        new_runes[(int(gx_s), int(gy_s))] = v
    old_runes = state.placed_runes
    state.placed_runes = new_runes
    sync_tower_effects(state, old_runes)

    enemies = [RemoteEnemy(e) for e in snap["enemies"]]
    state.boss_intro = _sync_boss_intro(state.enemies, enemies, getattr(state, "boss_intro", None))
    state.enemies = enemies
    state.projectiles = [RemoteProjectile(p) for p in snap["projectiles"]]

    state.hand_runes = snap["p2_hand"]
    state.walls_placed = snap["p2_walls"]
    state.max_walls = snap["p2_max_walls"]
    state.tower_placed = snap["p2_tower_placed"]
    state.reroll_used = snap["p2_reroll_used"]
    state.mp_peer_ready = snap["p1_ready"]
    state.mp_local_ready = snap["p2_ready"]

    if snap["game_mode"] == "card" and snap["active_cards"]:
        state.active_cards = [tuple(c) for c in snap["active_cards"]]
    if "p2_unlocked_recipes" in snap:
        state.unlocked_recipes = set(snap["p2_unlocked_recipes"])
    if sound is not None:
        now_ms = pygame.time.get_ticks()
        for snd_name in snap.get("sounds", []):
            sound.play(snd_name, now_ms)

def process_client_command(state, cmd, app):
    """Обрабатывает команду Клиента на стороне Хоста с полной проверкой правил."""
    action = cmd.get("action")
    sound = app["sound"]

    if action == "place_wall":
        gx, gy = cmd["gx"], cmd["gy"]
        p2_max_w = max(1, state.max_walls // 2)
        if (state.p2_walls_placed < p2_max_w
                and (gx, gy) not in CHECKPOINTS
                and (gx, gy) not in state.placed_runes
                and (gx, gy) not in ((TAVERN_X, TAVERN_Y), (SPAWN_X, SPAWN_Y))
                and is_path_valid(state.placed_runes, extra_block=(gx, gy))):
            state.placed_runes[(gx, gy)] = {"type": "wall", "rune": "стена", "level": 0, "owner": 2}
            state.p2_walls_placed += 1

    elif action == "place_tower":
        gx, gy = cmd["gx"], cmd["gy"]
        idx = cmd["hand_idx"]
        cell_data = state.placed_runes.get((gx, gy))
        placed_towers = sum(1 for p in state.placed_runes.values() if p.get("type") in ("tower", "recipe_tower"))
        can_start = (state.wave_number == 0 and placed_towers < STARTING_TOWERS_LIMIT * 2)

        if 0 <= idx < len(state.p2_hand_runes) and cell_data is not None:
            if cell_data["type"] in ("tower", "recipe_tower"):
                return

            if (not state.p2_tower_placed or can_start) and cell_data["type"] == "wall" and placed_towers < state.max_towers:
                rune = state.p2_hand_runes.pop(idx)
                state.placed_runes[(gx, gy)] = {"type": "tower", "rune": rune["type"], "level": rune["level"], "owner": 2}
                state.tower_cooldowns[(gx, gy)] = 0
                start_tower_effect(state, (gx, gy))
                state.p2_tower_placed = True

    elif action == "reroll_hand":
        idx = cmd["hand_idx"]
        p2_allowed = state.p2_unlocked_runes or None
        if not state.p2_reroll_used and reroll_hand_rune(state.p2_hand_runes, idx, allowed_runes=p2_allowed):
            state.p2_reroll_used = True
            sound.play("coin", pygame.time.get_ticks())

    elif action == "merge_field":
        cell = tuple(cmd["cell"])
        merge_cells = get_merge_cells(state.placed_runes, cell)
        if merge_cells and merge_rune_towers(merge_cells, state.placed_runes, state.tower_cooldowns):
            start_tower_effect(state, cell, merge_cells)
            sound.play("coin", pygame.time.get_ticks())

    elif action == "craft_recipe":
        cell = tuple(cmd["cell"])
        rkey = cmd["rkey"]
        p2_recipes = state.p2_unlocked_recipes or set(RECIPES.keys())
        if rkey in RECIPES and rkey in p2_recipes:
            cells = get_recipe_cells(rkey, state.placed_runes, selected_cell=cell)
            if cells:
                create_recipe_tower(rkey, cells, state.placed_runes, state.tower_cooldowns, selected_cell=cell)
                start_tower_effect(state, cell, cells)

    elif action == "delete_obj":
        cell = tuple(cmd["cell"])
        data = state.placed_runes.get(cell)
        if data:
            if data["type"] == "wall":
                if data.get("owner") == 2:
                    state.p2_walls_placed = max(0, state.p2_walls_placed - 1)
                else:
                    state.walls_placed = max(0, state.walls_placed - 1)
            else:
                if data.get("owner") == 2:
                    state.p2_tower_placed = False
                else:
                    state.tower_placed = False
            del state.placed_runes[cell]

    elif action == "cycle_target":
        cell = tuple(cmd["cell"])
        data = state.placed_runes.get(cell)
        if data and data["type"] in ("tower", "recipe_tower"):
            cur = data.get("target_mode", TARGET_MODES[0])
            data["target_mode"] = TARGET_MODES[(TARGET_MODES.index(cur) + 1) % len(TARGET_MODES)]

    elif action == "toggle_ready":
        state.mp_peer_ready = not state.mp_peer_ready
        if state.mp_local_ready and state.mp_peer_ready:
            state.mp_local_ready = False
            state.mp_peer_ready = False
            app["start_wave"]()

    elif action == "pick_card":
        if state.game_mode == "card":
            pick_card(state, cmd["index"])
# ============================================================
#  РЕЖИМ 2: ДВЕ ТАВЕРНЫ (VERSUS / PVP)
# ============================================================
VERSUS_MONSTER_COSTS = {
    "small_rat": 8,
    "draugr":    12,
    "wolf":      14,
    "aptergang": 18,
    "fossegrim": 20,
    "warg":      24,
    "berserker": 28,
    "einherjar": 30,
    "seer":      32,
    "big_rat":   35,
    "haugbui":   38,
    "troll":     45,
    "nix":       50,
    "lindworm":  75,
    "jotun":     90,
}

def get_versus_wave_budget(wave_num):
    return 60 + max(1, wave_num) * 25

def _serialize_field_view(st):
    """Упаковывает поле, врагов и таверну конкретного игрока (для показа сопернику во время волны)."""
    return {
        **_patron_view(st),
        "tavern_hp": st.tavern_hp,
        "max_tavern_hp": st.max_tavern_hp,
        "placed_runes": {f"{gx},{gy}": data for (gx, gy), data in st.placed_runes.items()},
        "enemies": [
            {
                "t": e.type_key,
                "x": round(e.x, 1),
                "y": round(e.y, 1),
                "hp": round(e.hp, 1),
                "mhp": e.max_hp,
                "al": e.alive,
                "st": e.animation_state,
                "fr": e.animation_frame,
                "fc": e.facing,
            }
            for e in st.enemies
        ],
        "projectiles": [
            {
                "x": round(p.x, 1),
                "y": round(p.y, 1),
                "tx": round(p.target.x, 1),
                "ty": round(p.target.y, 1),
                "c": list(p.color),
                "st": p.source_type,
                "sk": p.source_key,
                "lv": p.visual_level,
            }
            for p in st.projectiles
        ],
    }

def build_versus_snapshot(p1_state, p2_state):
    """Формирует снимок для Игрока 2 (Клиента) в режиме Двух таверн."""
    snap = build_coop_snapshot(p2_state)
    p2_state.net_sound_events.clear()
    snap["host_sounds"] = list(dict.fromkeys(p1_state.net_sound_events))
    p1_state.net_sound_events.clear()
    snap["type"] = "versus_snapshot"
    snap["p2_hand"] = p2_state.hand_runes
    snap["p2_walls"] = p2_state.walls_placed
    snap["p2_max_walls"] = p2_state.max_walls
    snap["p2_tower_placed"] = p2_state.tower_placed
    snap["p2_reroll_used"] = p2_state.reroll_used
    snap["p1_ready"] = p1_state.mp_local_ready
    snap["p2_ready"] = p1_state.mp_peer_ready
    snap["versus_budget"] = p2_state.versus_budget
    snap["versus_send_queue"] = list(p2_state.versus_send_queue)
    snap["p2_unlocked_recipes"] = list(p2_state.unlocked_recipes)
    # Поле Хоста отправляем Клиенту ТОЛЬКО пока идёт волна (туман войны в фазе стройки!)
    snap["enemy_view"] = _serialize_field_view(p1_state) if p2_state.wave_in_progress else None
    return snap
def apply_versus_snapshot(state, snap, sound=None):
    """Применяет снимок режима Двух таверн на стороне Клиента."""
    play_snd = sound if not state.mp_view_enemy_field else None
    apply_coop_snapshot(state, snap, sound=play_snd)
    if sound is not None and state.mp_view_enemy_field:
        now_ms = pygame.time.get_ticks()
        for snd_name in snap.get("host_sounds", []):
            sound.play(snd_name, now_ms)
    state.versus_budget = snap.get("versus_budget", 0)
    state.versus_send_queue = list(snap.get("versus_send_queue", []))
    if "p2_unlocked_recipes" in snap:
        state.unlocked_recipes = set(snap["p2_unlocked_recipes"])
    if state.wave_in_progress and snap.get("enemy_view"):
        ev = snap["enemy_view"]
        previous_view = state.enemy_field_view or {}
        enemies = [RemoteEnemy(e) for e in ev["enemies"]]
        boss_intro = _sync_boss_intro(previous_view.get("enemies", ()), enemies,
                                      previous_view.get("boss_intro"))
        runes = {}
        for k, v in ev["placed_runes"].items():
            gx_s, gy_s = k.split(",")
            runes[(int(gx_s), int(gy_s))] = v
        patron, effects = _read_patron_view(ev)
        state.enemy_field_view = {
            "patron": patron, "patron_effects": effects,
            "tavern_hp": ev["tavern_hp"],
            "max_tavern_hp": ev["max_tavern_hp"],
            "placed_runes": runes,
            "enemies": enemies,
            "projectiles": [RemoteProjectile(p) for p in ev["projectiles"]],
            "boss_intro": boss_intro,
        }
    else:
        state.enemy_field_view = None
        state.mp_view_enemy_field = False

def buy_versus_monster(target_state, etype):
    """Покупает монстра в очередь отправки сопернику за бюджет волны."""
    cost = VERSUS_MONSTER_COSTS.get(etype)
    if cost is None or target_state.wave_in_progress:
        return False
    if target_state.versus_budget < cost:
        return False
    target_state.versus_budget -= cost
    target_state.versus_send_queue.append(etype)
    return True

def clear_versus_queue(target_state):
    """Очищает набранную волну и возвращает бюджет."""
    if target_state.wave_in_progress:
        return
    refund = sum(VERSUS_MONSTER_COSTS.get(et, 0) for et in target_state.versus_send_queue)
    target_state.versus_budget += refund
    target_state.versus_send_queue.clear()

def process_versus_client_command(p1_state, cmd, app):
    """Обрабатывает команды Клиента в режиме Двух таверн (на его собственном поле p2_state)."""
    p2_state = p1_state.p2_state
    if p2_state is None:
        return
    action = cmd.get("action")
    sound = app["sound"]

    if action == "place_wall":
        gx, gy = cmd["gx"], cmd["gy"]
        if (p2_state.walls_placed < p2_state.max_walls
                and (gx, gy) not in CHECKPOINTS
                and (gx, gy) not in p2_state.placed_runes
                and (gx, gy) not in ((TAVERN_X, TAVERN_Y), (SPAWN_X, SPAWN_Y))
                and is_path_valid(p2_state.placed_runes, extra_block=(gx, gy))):
            p2_state.placed_runes[(gx, gy)] = {"type": "wall", "rune": "стена", "level": 0}
            p2_state.walls_placed += 1

    elif action == "place_tower":
        gx, gy = cmd["gx"], cmd["gy"]
        idx = cmd["hand_idx"]
        cell_data = p2_state.placed_runes.get((gx, gy))
        placed_towers = sum(1 for p in p2_state.placed_runes.values() if p.get("type") in ("tower", "recipe_tower"))
        can_start = (p2_state.wave_number == 0 and placed_towers < STARTING_TOWERS_LIMIT)

        if 0 <= idx < len(p2_state.hand_runes) and cell_data is not None:
            if cell_data["type"] in ("tower", "recipe_tower"):
                return

            if (not p2_state.tower_placed or can_start) and cell_data["type"] == "wall" and placed_towers < p2_state.max_towers:
                rune = p2_state.hand_runes.pop(idx)
                p2_state.placed_runes[(gx, gy)] = {"type": "tower", "rune": rune["type"], "level": rune["level"]}
                p2_state.tower_cooldowns[(gx, gy)] = 0
                start_tower_effect(p2_state, (gx, gy))
                p2_state.tower_placed = True

    elif action == "reroll_hand":
        p2_allowed = p2_state.unlocked_runes or None
        if not p2_state.reroll_used and reroll_hand_rune(p2_state.hand_runes, cmd["hand_idx"], allowed_runes=p2_allowed):
            p2_state.reroll_used = True
            sound.play("coin", pygame.time.get_ticks())


    elif action == "merge_field":
        cell = tuple(cmd["cell"])
        merge_cells = get_merge_cells(p2_state.placed_runes, cell)
        if merge_cells and merge_rune_towers(merge_cells, p2_state.placed_runes, p2_state.tower_cooldowns):
            start_tower_effect(p2_state, cell, merge_cells)
            sound.play("coin", pygame.time.get_ticks())

    elif action == "craft_recipe":
        cell = tuple(cmd["cell"])
        rkey = cmd["rkey"]
        if rkey in RECIPES:
            cells = get_recipe_cells(rkey, p2_state.placed_runes, selected_cell=cell)
            if cells:
                create_recipe_tower(rkey, cells, p2_state.placed_runes, p2_state.tower_cooldowns, selected_cell=cell)
                start_tower_effect(p2_state, cell, cells)

    elif action == "delete_obj":
        cell = tuple(cmd["cell"])
        data = p2_state.placed_runes.get(cell)
        if data:
            if data["type"] == "wall":
                p2_state.walls_placed = max(0, p2_state.walls_placed - 1)
            else:
                p2_state.tower_placed = False
            del p2_state.placed_runes[cell]

    elif action == "cycle_target":
        cell = tuple(cmd["cell"])
        data = p2_state.placed_runes.get(cell)
        if data and data["type"] in ("tower", "recipe_tower"):
            cur = data.get("target_mode", TARGET_MODES[0])
            data["target_mode"] = TARGET_MODES[(TARGET_MODES.index(cur) + 1) % len(TARGET_MODES)]

    elif action == "buy_monster":
        if buy_versus_monster(p2_state, cmd["etype"]):
            sound.play("coin", pygame.time.get_ticks())

    elif action == "clear_queue":
        clear_versus_queue(p2_state)

    elif action == "toggle_ready":
        p1_state.mp_peer_ready = not p1_state.mp_peer_ready
        if p1_state.mp_local_ready and p1_state.mp_peer_ready:
            p1_state.mp_local_ready = False
            p1_state.mp_peer_ready = False
            app["start_versus_wave"]()

    elif action == "pick_card":
        if p2_state.game_mode == "card":
            pick_card(p2_state, cmd["index"])
