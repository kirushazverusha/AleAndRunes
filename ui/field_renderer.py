# ============================================================
#  FIELD_RENDERER.PY — отрисовка игрового поля, башен, врагов и эффектов
#  Расположение: ui/field_renderer.py
# ============================================================

import math
from collections import deque
from functools import lru_cache
import pygame

from game.core.config import (
    WIDTH, HEIGHT, CELL, GRID_COLS, GRID_ROWS,
    FIELD_W, FIELD_H, FIELD_X, FIELD_Y,
    TAVERN_X, TAVERN_Y, SPAWN_X, SPAWN_Y,
    CHECKPOINTS,
    COLOR_SPAWN, COLOR_WALL, COLOR_WALL_BORDER,
    COLOR_HIGHLIGHT,
    get_font,
)
from game.towers.towers_setup import RUNE_COLORS, RECIPES, RUNE_COMBAT_PROPS
from game.towers.runes import get_all_recipe_cells, get_recipe_cells, get_all_mergeable_cells
from game.media.sprites_loader import get_sprite, get_enemy_sprite, get_tower_sprite
from ui import ui
from game.core.combat_helpers import get_effective_tower_stats

def can_build_recipe(rkey, placed_runes):
    return bool(get_recipe_cells(rkey, placed_runes))

@lru_cache(maxsize=256)
def _hit_flash(sprite):
    return pygame.mask.from_surface(sprite).to_surface(
        setcolor=(255, 244, 220, 115), unsetcolor=(0, 0, 0, 0))


@lru_cache(maxsize=512)
def _status_outline(sprite, color):
    """Кэширует тонкий контур силуэта для статусного свечения."""
    surface = pygame.Surface(sprite.get_size(), pygame.SRCALPHA)
    points = pygame.mask.from_surface(sprite).outline()
    if len(points) > 2:
        pygame.draw.lines(surface, (*color, 85), True, points, 4)
        pygame.draw.lines(surface, (*color, 190), True, points, 1)
    return surface


@lru_cache(maxsize=256)
def _sprite_bounds(sprite):
    return sprite.get_bounding_rect()


@lru_cache(maxsize=32)
def _aura_circle_surface(radius_px, fill_rgba, border_rgba, border_width=2):
    """Кэшированный круг ауры башни."""
    surface = pygame.Surface((radius_px * 2, radius_px * 2), pygame.SRCALPHA)
    pygame.draw.circle(surface, fill_rgba, (radius_px, radius_px), radius_px)
    pygame.draw.circle(surface, border_rgba, (radius_px, radius_px), radius_px, border_width)
    return surface


@lru_cache(maxsize=16)
def _ground_shadow(width, height):
    """Кэшированная мягкая контактная тень под объектом."""
    surface = pygame.Surface((width, height), pygame.SRCALPHA)
    cx, cy = width // 2, height // 2
    pygame.draw.ellipse(surface, (6, 8, 14, 105), (0, height // 4, width, height * 3 // 4))
    pygame.draw.ellipse(surface, (6, 8, 14, 65),
                        (width // 8, height // 8, width * 3 // 4, height * 3 // 4))
    return surface


def _draw_landmark_glow(screen, center, color, radius, pulse):
    """Мягко выделяет вход и таверну поверх фоновой карты."""
    size = radius * 2 + 20
    glow = pygame.Surface((size, size), pygame.SRCALPHA)
    c = size // 2
    for step in range(5, 0, -1):
        ring_radius = int(radius * step / 5) + pulse
        alpha = 7 + (5 - step) * 5
        pygame.draw.circle(glow, (*color, alpha), (c, c), ring_radius)
    pygame.draw.circle(glow, (*color, 115), (c, c), max(4, radius // 4), 2)
    screen.blit(
        glow,
        (center[0] - c, center[1] - c),
        special_flags=pygame.BLEND_RGBA_ADD,
    )


def _draw_status_icons(screen, enemy, center_x, top_y):
    """Компактно показывает все активные состояния врага одним рядом."""
    statuses = []
    if (getattr(enemy, "shield_active_timer", 0) > 0
            or getattr(enemy, "nix_invulnerable", False)):
        statuses.append(("shield", (255, 220, 90)))
    if getattr(enemy, "stun_timer", 0) > 0:
        statuses.append(("stun", (255, 245, 180)))
    if (getattr(enemy, "slow_timer", 0) > 0
            or getattr(enemy, "projectile_slow_timer", 0) > 0
            or getattr(enemy, "aura_slow_timer", 0) > 0):
        statuses.append(("slow", (120, 200, 255)))
    if getattr(enemy, "poison_timer", 0) > 0:
        statuses.append(("poison", (120, 220, 120)))
    if getattr(enemy, "mark_timer", 0) > 0:
        statuses.append(("mark", (255, 190, 80)))
    if getattr(enemy, "burning_timer", 0) > 0:
        statuses.append(("burn", (255, 130, 60)))
    if getattr(enemy, "enraged", False):
        statuses.append(("enrage", (255, 90, 60)))

    if not statuses:
        return

    size = 16
    gap = 1
    row_width = len(statuses) * size + (len(statuses) - 1) * gap
    left = center_x - row_width // 2
    for index, (kind, color) in enumerate(statuses):
        x = left + index * (size + gap)
        rect = pygame.Rect(x, top_y, size, size)
        pygame.draw.rect(screen, (24, 25, 34), rect, border_radius=3)
        pygame.draw.rect(screen, (235, 230, 214), rect, 1, border_radius=3)
        pygame.draw.rect(screen, color, rect.inflate(-2, -2), 1, border_radius=2)
        cx, cy = rect.center
        if kind == "shield":
            shield = [(cx, cy - 5), (cx + 5, cy - 2), (cx + 3, cy + 3),
                      (cx, cy + 5), (cx - 3, cy + 3), (cx - 5, cy - 2)]
            pygame.draw.polygon(screen, color, shield)
            pygame.draw.line(screen, (255, 250, 210), (cx, cy - 3), (cx, cy + 3), 1)
            pygame.draw.line(screen, (255, 250, 210), (cx - 2, cy), (cx + 2, cy), 1)
        elif kind == "stun":
            bolt = [(cx - 1, cy - 6), (cx + 4, cy - 1), (cx + 1, cy - 1),
                    (cx + 2, cy + 6), (cx - 4, cy), (cx - 1, cy)]
            pygame.draw.polygon(screen, color, bolt)
            pygame.draw.line(screen, (255, 255, 235), (cx - 1, cy - 4), (cx + 2, cy - 1), 1)
        elif kind == "slow":
            pygame.draw.line(screen, color, (cx, cy - 6), (cx, cy + 6), 1)
            pygame.draw.line(screen, color, (cx - 5, cy - 3), (cx + 5, cy + 3), 1)
            pygame.draw.line(screen, color, (cx - 5, cy + 3), (cx + 5, cy - 3), 1)
            pygame.draw.polygon(screen, (220, 245, 255), [(cx, cy - 3), (cx + 3, cy),
                                                           (cx, cy + 3), (cx - 3, cy)])
        elif kind == "poison":
            drop = [(cx, cy - 6), (cx + 5, cy), (cx + 3, cy + 5),
                    (cx, cy + 6), (cx - 3, cy + 5), (cx - 5, cy)]
            pygame.draw.polygon(screen, color, drop)
            pygame.draw.circle(screen, (215, 255, 205), (cx - 2, cy - 1), 1)
        elif kind == "mark":
            pygame.draw.polygon(screen, color, [(cx, cy - 6), (cx + 5, cy),
                                                (cx, cy + 6), (cx - 5, cy)], 2)
            pygame.draw.line(screen, color, (cx - 3, cy), (cx + 3, cy), 1)
            pygame.draw.line(screen, color, (cx, cy - 3), (cx, cy + 3), 1)
        elif kind == "burn":
            pygame.draw.polygon(screen, color, [(cx, cy - 6), (cx + 5, cy + 4),
                                                (cx, cy + 2), (cx - 4, cy + 5)])
            pygame.draw.polygon(screen, (255, 225, 120), [(cx, cy - 1), (cx + 2, cy + 3),
                                                           (cx, cy + 2), (cx - 1, cy + 3)])
        else:
            pygame.draw.line(screen, color, (cx - 5, cy + 3), (cx, cy - 3), 2)
            pygame.draw.line(screen, color, (cx, cy - 3), (cx + 5, cy + 3), 2)
            pygame.draw.line(screen, (255, 175, 120), (cx - 3, cy + 3), (cx, cy), 1)


def _enemy_in_area_damage_range(enemy, state):
    """Проверяет, находится ли враг в радиусе ауры, которая наносит урон."""
    for (gx, gy), data in state.placed_runes.items():
        if data.get("type") == "tower":
            rune = data.get("rune")
            stats = get_effective_tower_stats(state, data)
            combat = RUNE_COMBAT_PROPS.get(rune, {})
            if combat.get("attack_mode") != "aura" or stats.get("damage", 0) <= 0:
                continue
            radius = stats.get("range", 0) * CELL
        elif data.get("type") == "recipe_tower":
            recipe = get_effective_tower_stats(state, data)
            if recipe.get("attack_mode") != "aura" or recipe.get("damage", 0) <= 0:
                continue
            radius = recipe.get("range", 0) * CELL
        else:
            continue

        tower_x = FIELD_X + gx * CELL + CELL // 2
        tower_y = FIELD_Y + gy * CELL + CELL // 2
        if math.hypot(enemy.x - tower_x, enemy.y - tower_y) <= radius:
            return True
    return False


def _draw_enemy_status_outline(screen, enemy, sprite, center_x, center_y, state):
    """Подсвечивает силуэт врага только внутри зоны аурного урона."""
    if sprite is None or not _enemy_in_area_damage_range(enemy, state):
        return
    if (getattr(enemy, "shield_active_timer", 0) > 0
            or getattr(enemy, "nix_invulnerable", False)):
        color = (255, 220, 90)
    elif getattr(enemy, "stun_timer", 0) > 0:
        color = (255, 245, 180)
    elif getattr(enemy, "burning_timer", 0) > 0:
        color = (255, 130, 60)
    elif getattr(enemy, "poison_timer", 0) > 0:
        color = (120, 220, 120)
    elif (getattr(enemy, "slow_timer", 0) > 0
          or getattr(enemy, "projectile_slow_timer", 0) > 0
          or getattr(enemy, "aura_slow_timer", 0) > 0):
        color = (120, 200, 255)
    elif getattr(enemy, "mark_timer", 0) > 0:
        color = (255, 190, 80)
    else:
        return
    screen.blit(_status_outline(sprite, color), sprite.get_rect(center=(center_x, center_y)))

def _compute_preview_path(placed_runes):
    """Строит полный маршрут врагов через все чекпоинты для подсказки игроку."""
    full_points = []
    waypoints = [(SPAWN_X, SPAWN_Y)] + list(CHECKPOINTS)
    for i in range(len(waypoints) - 1):
        start, goal = waypoints[i], waypoints[i + 1]
        if start == goal:
            continue
        queue = deque([start])
        visited = {start: None}
        while queue:
            cx, cy = queue.popleft()
            if (cx, cy) == goal:
                break
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (1, -1), (-1, 1), (-1, -1)):
                nx, ny = cx + dx, cy + dy
                if not (0 <= nx < GRID_COLS and 0 <= ny < GRID_ROWS) or (nx, ny) in visited:
                    continue
                occupied = (nx, ny) in placed_runes
                if occupied and (nx, ny) not in (start, goal) and (nx, ny) not in CHECKPOINTS:
                    continue
                if dx != 0 and dy != 0 and ((cx + dx, cy) in placed_runes) and ((cx, cy + dy) in placed_runes):
                    continue
                visited[(nx, ny)] = (cx, cy)
                queue.append((nx, ny))
        if goal not in visited:
            return []
        seg = []
        cur = goal
        while cur is not None:
            seg.append(cur)
            cur = visited[cur]
        seg.reverse()
        full_points.extend(seg if not full_points else seg[1:])
    return [
        (FIELD_X + gx * CELL + CELL // 2, FIELD_Y + gy * CELL + CELL // 2)
        for gx, gy in full_points
    ]


def _draw_path_preview(screen, placed_runes):
    """Рисует полупрозрачную нить маршрута врагов на поле."""
    pts = _compute_preview_path(placed_runes)
    if len(pts) >= 2:
        pygame.draw.lines(screen, (95, 195, 210, 95), False, pts, 2)

def draw_field(screen, state):
    """Рисует игровое поле, постройки, врагов, снаряды и эффекты."""
    ui.draw_field_background(screen)
    _draw_path_preview(screen, state.placed_runes)
    ui.draw_checkpoints(screen)


    tx = FIELD_X + TAVERN_X * CELL
    ty = FIELD_Y + TAVERN_Y * CELL
    landmarks_in_background = get_sprite("map-background.png") is not None

    # --- Таверна ---
    if not landmarks_in_background:
        tavern_spr = get_sprite("tavern-v2.png", (CELL, CELL))
        if tavern_spr is None:
            tavern_spr = get_sprite("tavern.png", (CELL, CELL))
        if tavern_spr:
            screen.blit(tavern_spr, tavern_spr.get_rect(center=(tx + CELL // 2, ty + CELL // 2)))
        else:
            pygame.draw.rect(screen, (100, 50, 15), (tx + 2, ty + 20, CELL - 4, CELL - 22))
            roof_points = [(tx + CELL // 2, ty + 3), (tx + 2, ty + 20), (tx + CELL - 2, ty + 20)]
            pygame.draw.polygon(screen, (140, 60, 20), roof_points)
            pygame.draw.polygon(screen, (80, 30, 10), roof_points, 2)

    # HP таверны сверху
    hp_ratio = state.tavern_hp / max(1, state.max_tavern_hp)
    hp_color = (200, 255, 200) if hp_ratio > 0.5 else \
               (255, 230, 100) if hp_ratio > 0.25 else (255, 100, 100)
    hp_surf = get_font(14, bold=True).render(str(state.tavern_hp), True, hp_color)
    screen.blit(hp_surf, hp_surf.get_rect(center=(tx + CELL // 2, ty - 8)))

    # --- Точка спавна ---
    sx = FIELD_X + SPAWN_X * CELL + CELL // 2
    sy = FIELD_Y + SPAWN_Y * CELL + CELL // 2
    if not landmarks_in_background:
        portal = get_sprite("spawn-portal.png", (CELL, CELL))
    else:
        portal = None
    if portal is not None:
        screen.blit(portal, portal.get_rect(center=(sx, sy)))
    elif not landmarks_in_background:
        pygame.draw.circle(screen, COLOR_SPAWN, (sx, sy), CELL // 5)

    pulse = int(2 * math.sin(pygame.time.get_ticks() / 260))
    _draw_landmark_glow(screen, (sx, sy), (46, 190, 255), CELL // 2, pulse)
    _draw_landmark_glow(
        screen,
        (tx + CELL // 2, ty + CELL // 2),
        (255, 164, 64),
        CELL // 2,
        -pulse,
    )
    # --- Подсветка доступных рецептов и слияния рун ---
    highlight_set = set()
    allowed_rec = getattr(state, "unlocked_recipes", None)
    for rkey in RECIPES:
        if allowed_rec is not None and len(allowed_rec) > 0 and rkey not in allowed_rec:
            continue
        if can_build_recipe(rkey, state.placed_runes):
            highlight_set.update(get_all_recipe_cells(rkey, state.placed_runes))
    merge_set = get_all_mergeable_cells(state.placed_runes)

    selected_cell = state.choice_panel_selected
    info_cell = state.info_cell if state.info_panel_open else None
    pulse = int(3 + 3 * math.sin(pygame.time.get_ticks() / 200))
    font_lvl = get_font(16, bold=True)

    # --- Стены и башни ---
    for (gx, gy), data in state.placed_runes.items():
        cx = FIELD_X + gx * CELL + CELL // 2
        cy = FIELD_Y + gy * CELL + CELL // 2
        radius = CELL // 2 - 4

        if (gx, gy) in merge_set:
            merge_r = radius + (8 if (gx, gy) in highlight_set else 5)
            pygame.draw.circle(screen, (110, 235, 145), (cx, cy), merge_r, 2)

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
            effective = get_effective_tower_stats(state, data)
            color = RUNE_COLORS[data["rune"]]
            lvl = data.get("level", 1)
            spr = get_tower_sprite(data["rune"], (CELL - 6, CELL + 18), lvl)
            shadow = _ground_shadow(64, 24)
            screen.blit(shadow, shadow.get_rect(center=(cx, cy + CELL // 2 - 1)))
            if spr:
                screen.blit(spr, spr.get_rect(midbottom=(cx, cy + CELL // 2 - 3)))
            else:
                pygame.draw.circle(screen, color, (cx, cy), radius)
                pygame.draw.circle(screen, (255, 255, 255), (cx, cy), radius, 2)

            lvl_s = font_lvl.render(str(lvl), True, (255, 255, 255))
            badge_center = (cx + radius - 8, cy + radius - 8)
            pygame.draw.circle(screen, (28, 24, 34), badge_center, 10)
            screen.blit(lvl_s, lvl_s.get_rect(center=badge_center))

            if data["rune"] == "Иса":
                range_px = int(effective["range"] * CELL)
                s = _aura_circle_surface(range_px, (120, 200, 255, 22), (120, 200, 255, 70), 1)
                screen.blit(s, (cx - range_px, cy - range_px))

            if state.info_panel_open and state.info_cell == (gx, gy):
                rng = effective["range"]
                pygame.draw.circle(screen, (*color, 150), (cx, cy), int(rng * CELL), 2)

        elif data["type"] == "recipe_tower":
            recipe = get_effective_tower_stats(state, data)
            color = recipe["color"]
            spr = get_tower_sprite(data["recipe"], (CELL - 6, CELL + 18))
            shadow = _ground_shadow(64, 24)
            screen.blit(shadow, shadow.get_rect(center=(cx, cy + CELL // 2 - 1)))
            if spr:
                screen.blit(spr, spr.get_rect(midbottom=(cx, cy + CELL // 2 - 3)))
            pygame.draw.circle(screen, color, (cx, cy), radius + 2, 2)

            if recipe.get("effect") == "aura_slow":
                range_px = int(recipe["range"] * CELL)
                s = _aura_circle_surface(range_px, (120, 200, 255, 25), (120, 200, 255, 80), 2)
                screen.blit(s, (cx - range_px, cy - range_px))

            if recipe.get("effect") == "aura_damage":
                range_px = int(recipe["range"] * CELL)
                aura_pulse = int(30 + 15 * math.sin(pygame.time.get_ticks() / 200))
                s = _aura_circle_surface(range_px, (255, 140, 60, aura_pulse), (255, 200, 100, 120), 2)
                screen.blit(s, (cx - range_px, cy - range_px))

            if recipe.get("effect") == "mark":
                range_px = int(recipe["range"] * CELL)
                s = _aura_circle_surface(range_px, (190, 110, 230, 24), (190, 110, 230, 80), 2)
                screen.blit(s, (cx - range_px, cy - range_px))

            if state.info_panel_open and state.info_cell == (gx, gy):
                pygame.draw.circle(screen, (*color, 150), (cx, cy), int(recipe["range"] * CELL), 2)

        else:
            shadow = _ground_shadow(58, 20)
            screen.blit(shadow, shadow.get_rect(center=(cx, cy + radius // 2 + 5)))
            wall_spr = get_sprite("wall-moss-v2.png", (CELL, CELL))
            if wall_spr is None:
                wall_spr = get_sprite("wall.png", (CELL, CELL))
            if wall_spr:
                screen.blit(wall_spr, wall_spr.get_rect(center=(cx, cy)))
            else:
                pygame.draw.circle(screen, COLOR_WALL, (cx, cy), radius)
                pygame.draw.circle(screen, COLOR_WALL_BORDER, (cx, cy), radius, 2)

    # --- Превью радиуса из DEBUG или из руки ---
    mx, my = pygame.mouse.get_pos()
    if FIELD_Y <= my < FIELD_Y + FIELD_H and FIELD_X <= mx < FIELD_X + FIELD_W:
        gx = (mx - FIELD_X) // CELL
        gy = (my - FIELD_Y) // CELL
        cx = FIELD_X + gx * CELL + CELL // 2
        cy = FIELD_Y + gy * CELL + CELL // 2

        if state.debug_open and state.debug_selected is not None:
            sel = state.debug_selected
            if sel["kind"] == "rune":
                rng = get_effective_tower_stats(state, {"type": "tower", "rune": sel["rune"], "level": sel["level"]})["range"]
                color = RUNE_COLORS[sel["rune"]]
            else:
                rng = get_effective_tower_stats(state, {"type": "recipe_tower", "recipe": sel["rkey"]})["range"]
                color = RECIPES[sel["rkey"]]["color"]
            temp = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
            pygame.draw.circle(temp, (*color, 150), (cx, cy), int(rng * CELL), 2)
            screen.blit(temp, (0, 0))

        elif (0 <= state.selected_rune_index < len(state.hand_runes)
              and not state.wave_in_progress
              and not state.choice_panel_open
              and not state.info_panel_open):
            rune = state.hand_runes[state.selected_rune_index]
            rng = get_effective_tower_stats(state, {"type": "tower", "rune": rune["type"], "level": rune["level"]})["range"]
            color = RUNE_COLORS[rune["type"]]
            temp = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
            pygame.draw.circle(temp, (*color, 150), (cx, cy), int(rng * CELL), 2)
            screen.blit(temp, (0, 0))

    # --- Враги ---
    # Рисуем отстающих первыми, чтобы лидер маршрута оставался сверху.
    enemies_for_draw = sorted(
        state.enemies,
        key=lambda enemy: (
            getattr(enemy, "checkpoint_index", 0),
            -len(getattr(enemy, "path", ())),
        ),
    )
    for e in enemies_for_draw:
        try:
            etype = getattr(e, "type_key", "") or getattr(e, "name", "")
            ex, ey = int(e.x), int(e.y)
            etype_key = str(etype).lower()
            is_boss_visual = getattr(e, "is_boss", False) or any(
                boss_name in etype_key
                for boss_name in ("hel", "хель", "dragon", "дракон", "jotun", "йотун")
            )
            size_factor = 5.8 if is_boss_visual else 7.0
            visual_size = max(90, min(180, int(getattr(e, "radius", 14) * size_factor)))
            animation = getattr(e, "animation_state", "idle")
            animation_frame = getattr(e, "animation_frame", 0)
            spr = get_enemy_sprite(
                etype, (visual_size, visual_size), animation, animation_frame,
                getattr(e, "facing", -1)
            )
            draw_y = ey
            if animation == "walk":
                draw_y -= round(2 * abs(math.sin(getattr(e, "walk_timer", 0) * math.pi / 16)))

            pygame.draw.ellipse(screen, (24, 25, 34),
                                (ex - visual_size // 3, ey + visual_size // 3,
                                 visual_size * 2 // 3, max(4, visual_size // 8)))
            if spr:
                screen.blit(spr, spr.get_rect(center=(ex, draw_y)))
            else:
                r = CELL // 2 - 6
                pygame.draw.circle(screen, getattr(e, "color", (170, 90, 110)), (ex, ey), r)
                pygame.draw.circle(screen, (230, 170, 190), (ex, ey), r, 2)

            _draw_enemy_status_outline(screen, e, spr, ex, draw_y, state)

            if getattr(e, "hit_flash_timer", 0) > 0:
                if spr:
                    flash = _hit_flash(spr)
                else:
                    flash = pygame.Surface((visual_size, visual_size), pygame.SRCALPHA)
                    pygame.draw.circle(flash, (255, 244, 220, 115),
                                       (visual_size // 2, visual_size // 2), CELL // 2 - 6)
                screen.blit(flash, (ex - visual_size // 2, draw_y - visual_size // 2))

            # Полоска HP и числовое значение над ней
            max_hp = getattr(e, "max_hp", 1) or 1
            hp = max(0, getattr(e, "hp", 0))
            bounds = _sprite_bounds(spr) if spr else pygame.Rect(
                visual_size // 2 - r, visual_size // 2 - r, r * 2, r * 2)
            bar_w = max(32, bounds.width)
            bx = ex - bar_w // 2
            by = ey - visual_size // 2 + bounds.top - 8
            pygame.draw.rect(screen, (60, 60, 60), (bx, by, bar_w, 5))
            pygame.draw.rect(screen, (200, 60, 60), (bx, by, int(bar_w * hp / max_hp), 5))

            hp_val = math.ceil(hp) if hp > 0 else 0
            hp_font = get_font(12, bold=True)
            hp_str = str(hp_val)
            hp_shadow = hp_font.render(hp_str, True, (15, 18, 24))
            hp_label = hp_font.render(hp_str, True, (240, 240, 230))
            hp_rect = hp_label.get_rect(midbottom=(ex, by - 2))
            screen.blit(hp_shadow, hp_rect.move(1, 1))
            screen.blit(hp_label, hp_rect)

            _draw_status_icons(screen, e, ex, hp_rect.top - 17)

            if "hex" in getattr(e, "abilities", set()):
                pygame.draw.circle(screen, (180, 90, 255), (ex, ey + visual_size // 2 - 2), 4)
            # Золотой щит неуязвимости Хёгбуя
            if getattr(e, "shield_active_timer", 0) > 0:
                pygame.draw.circle(screen, (255, 220, 90), (ex, ey), visual_size // 3, 2)
            # Голубая аура неуязвимости Никса (пока жив Фоссегрим)
            if getattr(e, "nix_invulnerable", False):
                pygame.draw.circle(screen, (90, 210, 255), (ex, ey), visual_size // 3, 2)
        except Exception:
            pygame.draw.circle(screen, (255, 80, 80), (int(e.x), int(e.y)), 8)

    # --- Снаряды, молнии, цифры урона и взрывы ---
    for p in state.projectiles:
        p.draw(screen, pygame.draw.circle)

    for le in state.lightning_effects:
        pts = le.get("points") or le.get("segments") or []
        if len(pts) >= 2:
            points = [(int(x), int(y)) for x, y in pts]
            pygame.draw.lines(screen, (80, 66, 120), False, points, 7)
            pygame.draw.lines(screen, le.get("color", (255, 230, 120)), False, points, 3)

    for ft in state.floating_texts:
        ft.draw(screen)

    for s in state.splash_effects[:]:
        alpha = int(180 * (s["timer"] / 12))
        radius = max(1, int(s["radius"] * (1 - s["timer"] / 24)))
        surface = pygame.Surface((radius * 2, radius * 2), pygame.SRCALPHA)
        pygame.draw.circle(surface, (*s["color"], alpha // 3), (radius, radius), radius)
        pygame.draw.circle(surface, (*s["color"], alpha), (radius, radius), radius, 2)
        for i in range(8):
            angle = i * math.tau / 8
            distance = radius * 0.75
            pos = (int(radius + math.cos(angle) * distance),
                   int(radius + math.sin(angle) * distance))
            pygame.draw.circle(surface, (*s["color"], alpha), pos, 2)
        screen.blit(surface, (s["x"] - radius, s["y"] - radius))

    # --- Визуальный эффект погоды ---
    w_key = getattr(state, "active_weather", None)
    if w_key == "blizzard":
        ui.draw_snow(screen)
    elif w_key == "blood_moon":
        tint = pygame.Surface((FIELD_W, FIELD_H), pygame.SRCALPHA)
        tint.fill((140, 20, 30, 28))
        screen.blit(tint, (FIELD_X, FIELD_Y))
    elif w_key == "dense_fog":
        tint = pygame.Surface((FIELD_W, FIELD_H), pygame.SRCALPHA)
        tint.fill((140, 175, 165, 34))
        screen.blit(tint, (FIELD_X, FIELD_Y))

