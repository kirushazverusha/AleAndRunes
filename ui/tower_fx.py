"""Локальные анимации построек. Время в мс, без участия боевого RNG."""

import math
from functools import lru_cache

import pygame

from game.core.config import CELL, FIELD_X, FIELD_Y, FIELD_W, FIELD_H
from game.towers.towers_setup import RECIPES, RUNE_COLORS


def _signature(data):
    return data.get("rune"), data.get("recipe"), data.get("level")


def start_tower_effect(state, cell, cells=()):
    data = state.placed_runes[cell]
    sources = tuple(c for c in cells if c != cell)
    for source in sources:
        state.tower_effects.pop(source, None)
    duration = (1100 if data.get("recipe") else 800) if sources else 420
    state.tower_effects[cell] = (pygame.time.get_ticks(), duration, sources, _signature(data))


def sync_tower_effects(state, previous):
    """Клиент видит только подтверждённые изменения двух соседних снимков."""
    if not previous:
        return
    changed = []
    consumed = []
    for cell, data in state.placed_runes.items():
        old = previous.get(cell, {})
        if data["type"] == "wall":
            if old.get("type") in ("tower", "recipe_tower"):
                consumed.append(cell)
        elif _signature(data) != _signature(old):
            changed.append(cell)
    for cell in changed:
        # При нескольких одновременных сборках нельзя угадать пары по снимку.
        replacing = previous.get(cell, {}).get("type") in ("tower", "recipe_tower")
        sources = consumed if len(changed) == 1 and replacing else ()
        start_tower_effect(state, cell, sources)


def _center(cell):
    return FIELD_X + cell[0]*CELL + CELL//2, FIELD_Y + cell[1]*CELL + CELL//2


@lru_cache(maxsize=256)
def _glow(color, power):
    stamp = pygame.Surface((36, 36))
    for r in range(18, 0, -1):
        tint = tuple(round(v * power / 20 * (1-r/18)**2) for v in color)
        pygame.draw.circle(stamp, tint, (18, 18), r)
    return stamp


def _light(screen, xy, color, power):
    stamp = _glow(color, power)
    screen.blit(stamp, stamp.get_rect(center=xy), special_flags=pygame.BLEND_RGB_ADD)


def draw_tower(screen, state, cell, sprite, color, now):
    data = state.placed_runes[cell]
    event = state.tower_effects.get(cell)
    if event and event[3] == _signature(data):
        start, duration, sources, _ = event
        t = (now - start) / duration
        # Опора остаётся на земле даже в момент появления.
        if t < .78:
            p = min(1, max(0, (t - (.30 if sources else 0)) / .42))
            scale = .68 + .32 * (1 - (1-p)**3) + .065 * math.sin(math.pi*p)
            sprite = pygame.transform.smoothscale_by(sprite, scale)
    x, y = _center(cell)
    rect = sprite.get_rect(midbottom=(x, y + CELL//2 - 3))
    screen.blit(sprite, rect)
    if data["type"] == "tower":
        draw_magic(screen, rect, data["rune"], color, data.get("level", 1), now)
    else:
        power = round(6 + 3 * math.sin(now * .0026 + x * .023))
        _light(screen, (x, rect.top + rect.height//3), color, power)


def draw_magic(screen, rect, rune, color, tier, now):
    """Свет у навершия и вырезанного знака. У каждой клетки своя фаза."""
    phase = now * .0026 + rect.centerx * .023 + rect.bottom * .041
    x, y = rect.centerx, rect.top + round(rect.height * .29)
    power = round(4 + tier + 3 * math.sin(phase))
    _light(screen, (x, y), color, power)
    _light(screen, (x, rect.top + round(rect.height * .67)), color, 5 + tier + round(3 * math.cos(phase)))
    for i in range(2 + tier//2):
        age = (phase * .32 + i * .38197) % 1
        brightness = math.sin(math.pi * age)
        px = x + round(math.sin(phase*.6 + i*4) * (rect.width*.36 + age*5))
        py = y + round(10 - 27*age)
        tint = tuple(round((c + (255-c)*.48) * brightness) for c in color)
        if brightness < .48:
            continue
        if rune == "Иса":
            py = y + round(24*age - 10)
            pygame.draw.line(screen, tint, (px, py-2), (px, py+2))
            pygame.draw.line(screen, tint, (px-1, py), (px+1, py))
        elif rune == "Эйваз":
            pygame.draw.circle(screen, tint, (px, py), 2, 1)
        elif rune == "Совело":
            a = phase + i*math.tau/3
            pygame.draw.line(screen, tint, (x+16*math.cos(a), y+16*math.sin(a)),
                             (x+20*math.cos(a), y+20*math.sin(a)), 2)
        elif rune == "Альгиз":
            pygame.draw.lines(screen, tint, False, [(px-2, py+2), (px, py), (px+2, py+2)])
        elif rune == "Турисаз":
            pygame.draw.polygon(screen, tint, [(px-1, py+2), (px+2, py+1), (px, py-2)])
        else:
            pygame.draw.line(screen, tint, (px, py), (px+1, py-2), 2)


def draw_transitions(screen, state, now):
    """Нити от израсходованных клеток, печать и расходящиеся искры."""
    if not state.tower_effects:
        return
    clip = screen.get_clip()
    screen.set_clip(clip.clip((FIELD_X, FIELD_Y, FIELD_W, FIELD_H)))
    try:
        for cell, (start, duration, sources, signature) in tuple(state.tower_effects.items()):
            t = (now - start) / duration
            data = state.placed_runes.get(cell, {})
            if t >= 1 or _signature(data) != signature:
                del state.tower_effects[cell]
                continue
            color = (RECIPES[data["recipe"]]["color"] if data.get("recipe")
                     else RUNE_COLORS[data["rune"]])
            x, y = _center(cell)
            if sources and t < .48:
                for source in sources:
                    sx, sy = _center(source)
                    # Летящий сгусток с коротким шлейфом по изогнутой траектории.
                    path = []
                    for j in range(13):
                        u = max(0, min(1, t/.38 - (12-j)*.02))
                        path.append((round(sx + (x-sx)*u), round(sy + (y-sy)*u - 88*u*(1-u))))
                    for j, (a, b) in enumerate(zip(path, path[1:]), 1):
                        tint = tuple(round(v*j/12) for v in color)
                        pygame.draw.line(screen, tint, a, b, 1 if j < 8 else 2)
                    pygame.draw.aalines(screen, (255, 242, 198), False, path[8:])
                    _light(screen, path[-1], color, 16)
            arrival = .38 if sources else 0
            p = max(0, (t-arrival)/(1-arrival))
            radius = round(36 + 15*p) if sources else round(13 + 28*p)
            seal = pygame.Surface((112, 112), pygame.SRCALPHA)
            alpha = round(225 * (1-p)**1.5)
            pygame.draw.circle(seal, (*color, alpha), (56, 56), radius, 2)
            if sources:
                count = 8 if data.get("recipe") else 4
                for i in range(count):
                    a = math.tau*i/count + t*1.6
                    dx, dy = math.cos(a), math.sin(a)
                    points = [(56+dx*r-dy*w, 56+dy*r+dx*w)
                              for r, w in ((radius-5, 0), (radius, 3), (radius+5, 0), (radius, -3))]
                    pygame.draw.polygon(seal, (255, 221, 143, alpha), points)
            if t >= arrival:
                for i in range(12):
                    a = i * math.tau/12
                    r = (31 + i%3 * 9) * math.sqrt(p)
                    pygame.draw.circle(seal, (255, 237, 179, alpha),
                                       (56+math.cos(a)*r, 56+math.sin(a)*r), 2)
                _light(screen, (x, y), color, round(19*(1-p)))
            screen.blit(seal, (x-56, y-56))
    finally:
        screen.set_clip(clip)
