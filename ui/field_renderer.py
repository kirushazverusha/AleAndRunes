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
from ui import enemy_fx
from ui.atmosphere import draw_atmosphere
from ui.boss_fx import draw_boss_intro
from ui.patron_fx import draw_patron, draw_patron_event
from ui.tower_fx import draw_tower, draw_transitions
from game.core.combat_helpers import get_effective_tower_stats, get_aura_bonus
from game.towers import projectiles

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


@lru_cache(maxsize=12)
def _frost_rim(radius):
    """Иней по краю ауры. Центр прозрачен и при наложении нескольких башен."""
    c = radius + 2
    layer = pygame.Surface((2*c, 2*c), pygame.SRCALPHA)
    for width, alpha in ((10, 10), (4, 23), (1, 90)):
        pygame.draw.circle(layer, (125, 210, 241, alpha), (c, c), radius, width)
    for i in range(24):
        angle = math.tau * i / 24
        dx, dy = math.cos(angle), math.sin(angle)
        length = 13 if i % 3 == 0 else 6
        def point(depth, side=0):
            return (round(c + (radius-depth)*dx - side*dy),
                    round(c + (radius-depth)*dy + side*dx))
        pygame.draw.line(layer, (188, 236, 249, 156), point(0), point(length))
        if length == 13:
            for side in (-4, 4):
                pygame.draw.line(layer, (130, 212, 248, 128), point(4), point(9, side))
    return layer


@lru_cache(maxsize=10)
def _speed_rim(radius):
    """Разорванное кольцо с парными штрихами ускорения."""
    c = radius + 4
    layer = pygame.Surface((2*c, 2*c), pygame.SRCALPHA)
    bounds = pygame.Rect(4, 4, radius*2, radius*2)
    for i in range(12):
        a = i * math.tau / 12
        pygame.draw.arc(layer, (183, 118, 236, 100), bounds, a + .04, a + .45, 2)
        if i % 3 == 0:
            dx, dy = round(math.cos(a)), round(math.sin(a))
            for offset in (-3, 2):
                x, y = c + radius*dx - offset*dy, c + radius*dy + offset*dx
                pygame.draw.lines(layer, (231, 183, 255, 195), False,
                                  [(x-3*dx, y-3*dy), (x-3*dy, y+3*dx), (x+3*dx, y+3*dy)], 2)
    return layer


@lru_cache(maxsize=64)
def _rune_burst(style, frame):
    """Небольшие кадры попаданий, общие для всех целей."""
    layer = pygame.Surface((64, 64), pygame.SRCALPHA)
    t = frame / 12
    alpha = round(245 * (1 - t))
    for i in range(8):
        angle = math.tau * i / 8
        dx, dy = math.cos(angle), math.sin(angle)
        reach = 6 + (17 + i % 3 * 3) * t
        if style == "venom":
            x, y = round(32 + dx * reach), round(32 + dy * reach - 7*t)
            pygame.draw.circle(layer, (85, 186, 72, alpha), (x, y), 2 + i % 3)
            pygame.draw.circle(layer, (223, 255, 147, alpha), (x-1, y-1), 1)
        elif style == "sun":
            outer = reach + (7 if i % 2 == 0 else 0)
            pygame.draw.line(layer, (255, 223, 111, alpha),
                             (32 + dx * (reach-4), 32 + dy * (reach-4)),
                             (32 + dx * outer, 32 + dy * outer), 2)
        else:
            x, y = round(32 + dx * reach), round(32 + dy * reach)
            pygame.draw.polygon(layer, (239, 156, 88, alpha),
                                [(x-3, y), (x, y-3), (x+2, y+2)])
    if style == "stun":
        pygame.draw.circle(layer, (255, 212, 125, alpha), (32, 32), round(12 + 18*t), 2)
    return layer


def _draw_thunder_chain(screen, event):
    # Ломаная проходит через точки попадания. Её форма стабильна до затухания.
    strength = min(1, max(0, event["timer"] / 7))
    points = event["points"]
    for (x, y), (tx, ty) in zip(points, points[1:]):
        dx, dy = tx - x, ty - y
        length = math.hypot(dx, dy)
        if length < 1:
            continue
        pad = 12
        left, top = int(min(x, tx)) - pad, int(min(y, ty)) - pad
        layer = pygame.Surface((int(abs(dx))+2*pad, int(abs(dy))+2*pad), pygame.SRCALPHA)
        path = []
        for i, shift in enumerate((0, -0.4, 0.9, -0.75, 0.15, -0.55, 0)):
            k = shift * min(0.09, 6 / length)
            path.append((round(x-left + dx*i/6 - dy*k), round(y-top + dy*i/6 + dx*k)))
        for width, color in ((11, (155, 112, 253, 38)), (5, (245, 180, 62, 115)),
                             (2, (255, 247, 185, 255))):
            pygame.draw.lines(layer, color, False, path, width)
        layer.set_alpha(round(255 * strength))
        screen.blit(layer, (left, top))


@lru_cache(maxsize=16)
def _ground_shadow(width, height):
    """Кэшированная мягкая контактная тень под объектом."""
    surface = pygame.Surface((width, height), pygame.SRCALPHA)
    cx, cy = width // 2, height // 2
    pygame.draw.ellipse(surface, (6, 8, 14, 105), (0, height // 4, width, height * 3 // 4))
    pygame.draw.ellipse(surface, (6, 8, 14, 65),
                        (width // 8, height // 8, width * 3 // 4, height * 3 // 4))
    return surface


@lru_cache(maxsize=16)
def _landmark_light(color, radius):
    size = radius * 2 + 1
    glow = pygame.Surface((size, size), pygame.SRCALPHA)
    center = (radius, radius)
    for r in range(radius, 0, -1):
        alpha = int(155 * (1 - r / radius) ** 2)
        pygame.draw.circle(glow, (*color, alpha), center, r)
    return glow


def _draw_landmark_glow(screen, center, color, radius, pulse):
    glow = _landmark_light(color, radius + pulse)
    screen.blit(glow, glow.get_rect(center=center))
    x, y = center
    for r, tint in ((10, (13, 27, 34)), (8, color), (5, (26, 42, 48)), (3, (253, 245, 208))):
        pygame.draw.polygon(screen, tint, [(x, y-r), (x+r, y), (x, y+r), (x-r, y)])


@lru_cache(maxsize=64)
def _local_light(color, width, height, strength):
    """Мягкий свет с ограниченной RGB-прибавкой; чёрный край нейтрален."""
    surface = pygame.Surface((width, height))
    surface.fill((0, 0, 0))
    steps = max(width, height) // 2
    for step in range(steps, 0, -1):
        scale = step / steps
        intensity = strength * (1 - scale * scale) ** 3
        tint = tuple(round(channel * intensity / 255) for channel in color)
        w, h = max(1, round(width * scale)), max(1, round(height * scale))
        pygame.draw.ellipse(surface, tint, ((width - w) // 2, (height - h) // 2, w, h))
    return surface


def _draw_local_lighting(screen, state, landmarks_in_background, stage=0):
    """Свет только на поле, под маршрутом, маркерами и постройками."""
    previous_clip = screen.get_clip()
    screen.set_clip(previous_clip.clip((FIELD_X, FIELD_Y, FIELD_W, FIELD_H)))
    try:
        # Меняется только яркость (±2 RGB), геометрия и игровые позиции неизменны.
        phase = pygame.time.get_ticks() / 1700.0
        if landmarks_in_background:
            portal_center = (FIELD_X + round(FIELD_W * 0.156),
                             FIELD_Y + round(FIELD_H * 0.15))
            tavern_center = (FIELD_X + round(FIELD_W * 0.92),
                             FIELD_Y + round(FIELD_H * 0.84))
            portal_size = (round(CELL * 1.8), round(CELL * 2.4))
            tavern_size = (CELL * 3, CELL * 3)
        else:
            portal_center = (FIELD_X + SPAWN_X * CELL + CELL // 2,
                             FIELD_Y + SPAWN_Y * CELL + CELL // 2)
            tavern_center = (FIELD_X + TAVERN_X * CELL + CELL // 2,
                             FIELD_Y + TAVERN_Y * CELL + CELL // 2)
            portal_size = tavern_size = (CELL * 2, CELL * 2)
        for center, color, size, strength in (
            (portal_center, (65, 204, 194), portal_size, 22 + round(2 * math.sin(phase))),
            (tavern_center, (238, 155, 65), tavern_size,
             (20, 16, 8, 24, 2)[stage] + round(2 * math.sin(phase + 1.8))),
        ):
            light = _local_light(color, *size, strength)
            screen.blit(light, light.get_rect(center=center), special_flags=pygame.BLEND_RGB_ADD)

        # Один небольшой blit на башню; стены не светятся. Без расчёта боевых статов.
        for (gx, gy), data in state.placed_runes.items():
            strength = 12
            if data["type"] == "tower":
                color = RUNE_COLORS[data["rune"]]
                strength += 5 * (data.get("level", 1) - 1)
            elif data["type"] == "recipe_tower":
                color = state.recipe_stats[data["recipe"]]["color"]
            else:
                continue
            light = _local_light(tuple(color[:3]), CELL, CELL // 2, strength)
            center = (FIELD_X + gx * CELL + CELL // 2,
                      FIELD_Y + gy * CELL + CELL - 5)
            screen.blit(light, light.get_rect(center=center), special_flags=pygame.BLEND_RGB_ADD)
    finally:
        screen.set_clip(previous_clip)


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


@lru_cache(maxsize=2)
def _preview_thread(occupied):
    # Геометрия зависит от занятых клеток, но не от уровней башен.
    points = _compute_preview_path(occupied)
    if len(points) < 2:
        return None, (), 0
    layer = pygame.Surface((FIELD_W, FIELD_H), pygame.SRCALPHA)
    local = [(x - FIELD_X, y - FIELD_Y) for x, y in points]
    for width, alpha in ((9, 10), (5, 23), (3, 46), (1, 150)):
        pygame.draw.lines(layer, (112, 214, 218, alpha), False, local, width)
    segments = []
    distance = 0
    for a, b in zip(points, points[1:]):
        length = math.dist(a, b)
        segments.append((distance, length, a, b))
        distance += length
    return layer, segments, distance


def _draw_path_preview(screen, placed_runes):
    layer, segments, distance = _preview_thread(frozenset(placed_runes))
    if layer is None:
        return
    screen.blit(layer, (FIELD_X, FIELD_Y))
    spacing = distance / max(1, round(distance / (4 * CELL)))
    offset = (pygame.time.get_ticks() * CELL / 1100) % spacing
    for start, length, a, b in segments:
        if offset < start + length:
            t = (offset - start) / length
            x, y = (round(u + (v - u) * t) for u, v in zip(a, b))
            glow = _landmark_light((106, 224, 240), 10)
            screen.blit(glow, glow.get_rect(center=(x, y)))
            pygame.draw.circle(screen, (192, 249, 246), (x, y), 2)
            offset += spacing

def draw_field(screen, state):
    """Рисует игровое поле, постройки, врагов, снаряды и эффекты."""
    landmarks_in_background = get_sprite("map-background.png") is not None
    stage = ui.tavern_stage(state.tavern_hp, state.max_tavern_hp) if landmarks_in_background else 0
    ui.draw_field_background(screen, stage)
    _draw_local_lighting(screen, state, landmarks_in_background, stage)
    seconds = pygame.time.get_ticks() / 1000
    if landmarks_in_background:
        patron = getattr(state, "remote_patron", None) or getattr(state, "patron_god", "none")
        draw_patron(screen, patron, seconds, stage)
    draw_atmosphere(screen, state.active_weather, state.lightning_effects,
                    landmarks_in_background, seconds, stage)
    draw_boss_intro(screen, state, landmarks_in_background)
    _draw_path_preview(screen, state.placed_runes)
    ui.draw_checkpoints(screen)


    tx = FIELD_X + TAVERN_X * CELL
    ty = FIELD_Y + TAVERN_Y * CELL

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
    now = pygame.time.get_ticks()
    # Обе ауры лежат под всеми башнями независимо от порядка их установки.
    has_algiz = False
    for (gx, gy), tower in state.placed_runes.items():
        if tower.get("type") != "tower" or tower["rune"] not in ("Иса", "Альгиз"):
            continue
        radius = int(get_effective_tower_stats(state, tower)["range"] * CELL)
        if tower["rune"] == "Альгиз":
            has_algiz = True
            rim = _speed_rim(radius)
        else:
            rim = _frost_rim(radius)
        center = FIELD_X + gx * CELL + CELL // 2, FIELD_Y + gy * CELL + CELL // 2
        screen.blit(rim, rim.get_rect(center=center))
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
                ring = pygame.Rect(0, 0, 2 * (radius + 3), 2 * (radius + 3))
                ring.center = (cx, cy)
                for angle in (0, math.pi):
                    pygame.draw.arc(screen, COLOR_HIGHLIGHT, ring, angle - 0.72, angle + 0.72, 2)
                for x in (ring.left, ring.right):
                    pygame.draw.polygon(screen, (255, 225, 156),
                                        [(x-3, cy), (x, cy-5), (x+3, cy), (x, cy+5)])

        if (gx, gy) == info_cell:
            pygame.draw.circle(screen, (255, 255, 255), (cx, cy), radius + 5, 3)

        if data["type"] == "tower":
            effective = get_effective_tower_stats(state, data)
            color = RUNE_COLORS[data["rune"]]
            lvl = data.get("level", 1)
            tier = max(1, min(5, lvl))
            height = CELL - 22 + 7 * (tier - 1)
            spr = get_tower_sprite(data["rune"], (CELL - 3, height), tier)
            shadow = _ground_shadow(44 + 5 * tier, 15 + 2 * tier)
            screen.blit(shadow, shadow.get_rect(center=(cx, cy + CELL // 2 - 1)))
            if spr:
                draw_tower(screen, state, (gx, gy), spr, color, now)
            else:
                pygame.draw.circle(screen, color, (cx, cy), radius)
                pygame.draw.circle(screen, (255, 255, 255), (cx, cy), radius, 2)

            lvl_s = font_lvl.render(str(lvl), True, (255, 255, 255))
            badge_center = (cx + radius - 8, cy + radius - 8)
            pygame.draw.circle(screen, (28, 24, 34), badge_center, 10)
            screen.blit(lvl_s, lvl_s.get_rect(center=badge_center))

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
                draw_tower(screen, state, (gx, gy), spr, color, now)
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

        if has_algiz and data["type"] in ("tower", "recipe_tower"):
            stats = effective if data["type"] == "tower" else recipe
            if stats.get("attack_speed", 0) > 0 and get_aura_bonus(state, (gx, gy), state.placed_runes) > 0:
                x = cx - 25
                for y in (cy + 18, cy + 24):
                    chevron = [(x-5, y+3), (x, y-1), (x+5, y+3)]
                    pygame.draw.lines(screen, (41, 20, 54), False, chevron, 5)
                    pygame.draw.lines(screen, (230, 169, 255), False, chevron, 2)

    draw_transitions(screen, state, now)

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
            animated = spr is not None and getattr(e, "type_key", "") in enemy_fx.ANIMATED
            draw_x, draw_y = ex, ey
            if animated:
                pose = enemy_fx.draw_creature(screen, e, spr, visual_size, now, _ground_shadow)
                if pose is None:
                    continue
                draw_x, draw_y, by, bar_w = pose
            else:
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
                bounds = _sprite_bounds(spr) if spr else pygame.Rect(
                    visual_size // 2 - r, visual_size // 2 - r, r * 2, r * 2)
                bar_w = max(32, bounds.width)
                by = ey - visual_size // 2 + bounds.top - 8

            _draw_enemy_status_outline(screen, e, spr, draw_x, draw_y, state)

            if getattr(e, "hit_flash_timer", 0) > 0:
                if spr:
                    flash = _hit_flash(spr)
                else:
                    flash = pygame.Surface((visual_size, visual_size), pygame.SRCALPHA)
                    pygame.draw.circle(flash, (255, 244, 220, 115),
                                       (visual_size // 2, visual_size // 2), CELL // 2 - 6)
                screen.blit(flash, (draw_x - visual_size // 2, draw_y - visual_size // 2))

            # Полоска HP и числовое значение над ней
            max_hp = getattr(e, "max_hp", 1) or 1
            hp = max(0, getattr(e, "hp", 0))
            bx = ex - bar_w // 2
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
        if le.get("kind") == "patron_impact":
            draw_patron_event(screen, le, landmarks_in_background)
            continue
        if le.get("kind") == "rune_impact":
            frame = max(0, min(12, round(12 * (1 - le["timer"] / le["max_timer"]))))
            burst = _rune_burst(le["style"], frame)
            screen.blit(burst, burst.get_rect(center=(le["x"], le["y"])))
            continue
        if le.get("kind") == "uruz_impact":
            projectiles.draw_uruz_impact(screen, le)
            continue
        if le.get("kind") == "mjoelnir":
            _draw_thunder_chain(screen, le)
            continue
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

