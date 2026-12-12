"""Покровители. Рисунок зависит от времени и подтверждённых событий боя."""
import math
from functools import lru_cache

import pygame

from game.core.config import FIELD_X, FIELD_Y, FIELD_W, FIELD_H, get_font
from game.progression.pantheon import PATRON_GODS
from ui.atmosphere import _anchor, _haze, _place


# Авторские знаки в сетке от -10 до 10. У каждого собственный силуэт.
SIGNS = {
    "odin": (((0, 10), (0, -10), (7, -4)), ((-7, -4), (0, -10)),
             ((-9, 2), (0, -3), (9, 2), (0, 7), (-9, 2))),
    "thor": (((-9, -6), (0, -10), (9, -6), (9, -2), (-9, -2), (-9, -6)),
             ((2, -2), (-4, 4), (1, 4), (-2, 10), (6, 1), (2, 1))),
    "freya": (((0, -10), (6, -2), (0, 5), (-6, -2), (0, -10)),
              ((-9, -5), (-8, 3), (0, 8), (8, 3), (9, -5)), ((0, 10), (0, -3))),
    "loki": (((-7, -10), (5, -4), (-5, 4), (7, 10)),
             ((7, -10), (-5, -4), (5, 4), (-7, 10))),
}


@lru_cache(maxsize=16)
def emblem(key, size):
    color = PATRON_GODS[key]["color"]
    seal = pygame.Surface((128, 128), pygame.SRCALPHA)
    seal.blit(_haze((128, 128), color, 170), (0, 0))
    center = (64, 64)
    pygame.draw.circle(seal, (6, 15, 25, 195), center, 43)
    pygame.draw.circle(seal, (*color, 165), center, 43, 2)
    for i in range(4):
        a = i * math.pi / 2
        pygame.draw.arc(seal, (225, 184, 114), (16, 16, 96, 96), a+.16, a+1.41, 3)
        x, y = 64 + round(48*math.cos(a)), 64 + round(48*math.sin(a))
        pygame.draw.polygon(seal, color, [(x-5,y), (x,y-8), (x+5,y), (x,y+8)])
    for path in SIGNS[key]:
        points = [(64+x*3, 64+y*3) for x, y in path]
        pygame.draw.lines(seal, color, False, points, 7)
        pygame.draw.lines(seal, (255, 246, 221), False, points, 3)
    return pygame.transform.smoothscale(seal, (size, size))


@lru_cache(maxsize=4)
def _canopy(key):
    """Свечение над кронами. Центр игрового поля остаётся свободным."""
    color = PATRON_GODS[key]["color"]
    layer = pygame.Surface((FIELD_W, 230), pygame.SRCALPHA)
    for x, y in ((100, 30), (570, -25), (925, 0), (1410, 75)):
        _place(layer, _haze((720, 340), color, 46), x, y)
    if key in ("odin", "loki"):
        for x in range(240, 1080, 3):
            y = 35 + 20*math.sin(x*.021) + 35*math.cos(x*.009)
            length = round(y + 45 + 11*math.sin(x*.14))
            alpha = round(20 + 10*math.cos(x*.065))
            pygame.draw.aaline(layer, (*color, alpha), (x-48, 0), (x, length))
    return layer


@lru_cache(maxsize=64)
def _mote(key, frame):
    color = PATRON_GODS[key]["color"]
    s = pygame.Surface((32, 32), pygame.SRCALPHA)
    s.blit(_haze((32, 32), color, 90), (0, 0))
    if key == "freya":
        pygame.draw.ellipse(s, color, (12, 14, 9, 5))
        pygame.draw.line(s, (255, 223, 201), (13, 16), (18, 15))
        s = pygame.transform.rotate(s, frame*22.5)
    elif key == "thor":
        pygame.draw.lines(s, color, False, [(20, 8), (14, 16), (18, 16), (12, 24)], 2)
    elif key == "odin":
        pygame.draw.polygon(s, color, [(12, 16), (16, 9), (20, 16), (16, 23)], 1)
        pygame.draw.line(s, (207, 240, 255), (16, 14), (16, 18))
    else:
        pygame.draw.arc(s, color, (10, 10, 12, 12), frame*.393, frame*.393+3.9, 2)
        pygame.draw.circle(s, (220, 255, 192), (16, 16), 1)
    return s


def draw_patron(screen, key, t, stage):
    if key not in SIGNS:
        return
    clip = screen.get_clip()
    screen.set_clip(clip.clip((FIELD_X, FIELD_Y, FIELD_W, FIELD_H)))
    try:
        sky = _canopy(key)
        sky.set_alpha(round(205 + 45*math.sin(t*.8)))
        screen.blit(sky, (FIELD_X, FIELD_Y))
        color = PATRON_GODS[key]["color"]
        pulse = 85 + 10*round(2*math.sin(t*1.6))
        _place(screen, _haze((230, 250), color, pulse), *_anchor(228, 143))
        _place(screen, emblem(key, 58), *_anchor(228, 138))
        if stage < 3:
            _place(screen, _haze((170, 140), color, pulse//2), *_anchor(1352, 766))
            _place(screen, emblem(key, 32), *_anchor(1352, 766))
        for i in range(30):
            phase = t*(.6 + i%3*.15) + i*2.4
            x = 26 + (i*67 % 126) + 18*math.sin(phase)
            y = (i*317 + t*(32 if key == "freya" else -23)) % FIELD_H
            if i % 2:
                x = FIELD_W - x
            if stage >= 3 and x > FIELD_W-210 and y > 590:
                continue
            sprite = _mote(key, int(phase*3)%16 if key in ("freya", "loki") else 0)
            sprite.set_alpha(round(125 + 96*math.sin(phase)))
            _place(screen, sprite, FIELD_X+x, FIELD_Y+y)
    finally:
        screen.set_clip(clip)


def draw_odin_range(overlay, radius):
    center = radius + 2
    for i in range(16):
        a = math.tau*i/16
        x, y = math.cos(a), math.sin(a)
        if i % 4:
            pygame.draw.aaline(overlay, (160, 215, 255, 200),
                               (center+x*radius, center+y*radius),
                               (center+x*(radius-9), center+y*(radius-9)))
        else:
            _place(overlay, emblem("odin", 28), center+x*(radius-13), center+y*(radius-13))


@lru_cache(maxsize=38)
def _impact(key, frame):
    layer = pygame.Surface((112, 112), pygame.SRCALPHA)
    t = frame/18
    color = PATRON_GODS[key]["color"]
    _place(layer, _haze((94, 94), color, 100), 56, 56)
    if key == "thor":
        for i in range(5):
            a = math.tau*i/5
            points = [(56+r*math.cos(a+b), 56+r*math.sin(a+b))
                      for r, b in ((9, 0), (16+t*9, .18), (18+t*9, -.15), (24+30*t, 0))]
            pygame.draw.lines(layer, color, False, points, 2)
            pygame.draw.aalines(layer, (255, 254, 211), False, points)
    else:
        for i in range(2):
            angle = i*math.pi + t*3
            r = round(19 + 27*t)
            pygame.draw.arc(layer, color, (56-r, 56-r, 2*r, 2*r), angle, angle+2.25, 3)
        _place(layer, emblem(key, 36), 56, 35-18*t)
    layer.set_alpha(round(255*(1-t*t)))
    return layer


def draw_patron_event(screen, event, illustrated):
    t = 1 - max(0, min(1, event["timer"]/event["max_timer"]))
    clip = screen.get_clip()
    screen.set_clip(clip.clip((FIELD_X, FIELD_Y, FIELD_W, FIELD_H)))
    try:
        if event["patron"] == "freya":
            x, y = _anchor(1352, 766) if illustrated else _anchor(1424, 950)
            for i in range(12):
                a = i*math.tau/12 + t*1.2
                petal = _mote("freya", (i+int(t*16))%16)
                petal.set_alpha(round(255*(1-t*t)))
                _place(screen, petal, x+(12+74*t)*math.cos(a), y-70*t+42*t*math.sin(a))
            text = get_font(22, bold=True).render(f'+{event["amount"]} HP', True, (161, 255, 180))
            text.set_alpha(round(255*(1-t**4)))
            _place(screen, text, x, y-42-55*t)
        else:
            _place(screen, _impact(event["patron"], round(18*t)), event["x"], event["y"])
    finally:
        screen.set_clip(clip)
