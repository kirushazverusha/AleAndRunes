"""Вступление босса и здоровье в свободных частях верхней панели."""
import math
from functools import lru_cache

import pygame

from game.core.config import (CELL, ENEMY_TYPES, FIELD_H, FIELD_W, FIELD_X, FIELD_Y,
                              FPS, SPAWN_X, SPAWN_Y, get_font)
from ui.atmosphere import _haze
from ui.enemy_fx import BOSS_COLORS

TITLES = {"hel": "Повелительница мёртвых",
          "dragon": "Пламя северных гор",
          "aegir": "Владыка морских глубин"}
GOLD = (218, 180, 112)
IVORY = (255, 242, 211)


def boss_totals(enemies):
    groups = {}
    for enemy in enemies:
        key = enemy.type_key
        if key in TITLES and enemy.alive and enemy.hp > 0:
            hp, maximum, count = groups.get(key, (0, 0, 0))
            groups[key] = hp + enemy.hp, maximum + enemy.max_hp, count + 1
    return groups


def draw_boss_bars(screen, enemies):
    groups = boss_totals(enemies)
    # Не перекрываем кнопки, орнамент счётчика волны и прогноз погоды.
    slots = [(329, 344), (1080, 274)]
    if len(groups) == 3:
        slots = [(319, 165), (1080, 274), (511, 165)]
    for (key, (hp, maximum, count)), (x, width) in zip(groups.items(), slots):
        color = BOSS_COLORS[key]
        name = ENEMY_TYPES[key]["name"].upper()
        if count > 1:
            name += f" ×{count}"
        font = get_font(15, bold=True)
        label = font.render(name, True, IVORY)
        screen.blit(label, (x, 5))
        value = f"{math.ceil(hp)} / {math.ceil(maximum)}"
        if font.size(value)[0] + label.get_width() + 8 > width:
            value = f"{math.ceil(100 * hp / max(1, maximum))}%"
        text = font.render(value, True, color)
        screen.blit(text, text.get_rect(topright=(x + width, 5)))
        pygame.draw.rect(screen, (48, 34, 39), (x, 26, width, 11))
        pygame.draw.rect(screen, GOLD, (x-1, 25, width+2, 13), 1)
        fill = max(1, round((width - 2) * min(1, hp / max(1, maximum))))
        pygame.draw.rect(screen, color, (x+1, 27, fill, 8))
        pygame.draw.line(screen, IVORY, (x+1, 27), (x+fill, 27))
        for i in range(1, 4):
            px = x + width*i//4
            pygame.draw.line(screen, (47, 29, 22), (px, 26), (px, 36), 2)
        for px in (x-2, x+width+2):
            pygame.draw.polygon(screen, GOLD, [(px-6,31),(px,24),(px+6,31),(px,38)])
            pygame.draw.circle(screen, (28, 30, 34), (px, 31), 3)
            pygame.draw.circle(screen, color, (px, 31), 2)


@lru_cache(maxsize=3)
def _title(key):
    layer = pygame.Surface((600, 110), pygame.SRCALPHA)
    layer.blit(_haze((600, 110), (3, 8, 17), 248), (0, 0))
    color = BOSS_COLORS[key]
    name = "  ".join(ENEMY_TYPES[key]["name"].upper())
    for text, size, y, ink in ((name, 35, 38, IVORY), (TITLES[key], 20, 77, color)):
        font = get_font(size, bold=True)
        glyph = font.render(text, True, ink)
        rect = glyph.get_rect(center=(300, y))
        layer.blit(font.render(text, True, (6, 8, 14)), rect.move(1, 2))
        layer.blit(glyph, rect)
    for sign in (-1, 1):
        for i in range(175):
            x = 300 + sign * (10 + i)
            pygame.draw.line(layer, (*GOLD, round(250 - i*1.4)), (x, 60), (x, 60))
    pygame.draw.polygon(layer, GOLD, [(293,60),(300,54),(307,60),(300,66)], 1)
    pygame.draw.circle(layer, color, (300, 60), 2)
    return layer


@lru_cache(maxsize=1)
def _shade():
    return pygame.Surface((FIELD_W, FIELD_H))


def _portal(screen, key, center, age, strength):
    color = BOSS_COLORS[key]
    layer = pygame.Surface((340, 340), pygame.SRCALPHA)
    glow = _haze((185, 225), color, 180)
    layer.blit(glow, glow.get_rect(center=(170, 170)))
    if key == "aegir":
        for i in range(3):
            t = (age + i / 3) % 1
            r = round(28 + 112*t)
            rect = (170-r, 211-r//3, 2*r, 2*r//3)
            pygame.draw.ellipse(layer, (*color, round(210*(1-t))), rect, 3)
            pygame.draw.arc(layer, IVORY, rect, t*5, t*5+.9, 2)
    for i in range(28):
        t = (age * 1.4 + i * .618) % 1
        angle = i * 2.17 + t * 1.5
        if key == "hel":
            # Блуждающие огни закручиваются вокруг арки.
            x = 170 + (35 + t*76) * math.cos(angle)
            y = 235 - t*170 + 24*math.sin(angle)
        elif key == "dragon":
            x = 170 + math.sin(angle*.42) * (22 + 82*t)
            y = 225 - 191*t*t
            pygame.draw.line(layer, (*color, 155), (x, y), (x-4, y+13*t), 2)
        else:
            x = 170 + math.cos(angle) * 125*t
            y = 212 - (40 + 75*abs(math.sin(angle))) * math.sin(t*math.pi)
        size = 26 if key == "hel" else 14
        mote = _haze((size, size), color, 180)
        layer.blit(mote, mote.get_rect(center=(x, y)))
        pygame.draw.circle(layer, IVORY, (x, y), 2 if key == "hel" else 1)
    layer.set_alpha(round(255*strength))
    screen.blit(layer, layer.get_rect(center=center))


def draw_boss_intro(screen, state, illustrated):
    intro = getattr(state, "boss_intro", None)
    age = (pygame.time.get_ticks() - intro[1]) / 1450 if intro else 1
    if 0 <= age < 1 and intro[0] in boss_totals(state.enemies):
        key = intro[0]
        strength = min(1, .6 + age*4, (1-age)*3)
    elif getattr(state, "wave_in_progress", False) and state.spawn_queue and state.spawn_queue[0] in TITLES:
        key = state.spawn_queue[0]
        strength = .6 * (1 - state.spawn_timer / (.45 * FPS * max(1, state.game_speed)))
        if strength <= 0:
            return
        age = 0
    else:
        return

    clip = screen.get_clip()
    screen.set_clip(clip.clip((FIELD_X, FIELD_Y, FIELD_W, FIELD_H)))
    try:
        shade = _shade()
        shade.set_alpha(round(96 * strength))
        screen.blit(shade, (FIELD_X, FIELD_Y))
        center = ((FIELD_X + 228, FIELD_Y + 150) if illustrated else
                  (FIELD_X + SPAWN_X*CELL + CELL//2, FIELD_Y + SPAWN_Y*CELL + CELL//2))
        _portal(screen, key, center, age, strength)
        if age > 0:
            title = _title(key)
            title.set_alpha(round(255 * min(strength, age*9)))
            y = FIELD_Y + 124 + round(12*(1-min(1, age*4))**2)
            screen.blit(title, title.get_rect(center=(FIELD_X + FIELD_W//2, y)))
    finally:
        screen.set_clip(clip)
