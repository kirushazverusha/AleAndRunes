"""Декоративные слои поля. Время в секундах, без изменения состояния боя."""

import math
import random
from functools import lru_cache

import pygame

from game.core.config import FIELD_X, FIELD_Y, FIELD_W, FIELD_H


_FIELD = pygame.Rect(FIELD_X, FIELD_Y, FIELD_W, FIELD_H)
_TAVERN_WINDOWS = ((1233, 740), (1352, 732), (1202, 803),
                   (1259, 818), (1292, 827), (1401, 812))
_WINDOW_STRENGTH = ((1, 1, 1, 1, 1, 1),
                    (.65, .9, .65, 0, .8, .65),
                    (0, .55, 0, 0, 0, 0),
                    (0, .35, 0, 0, 0, 0),
                    (0, 0, 0, 0, 0, 0))
_ROOF_BREACH = (1257, 710)
_ROOF_FIRE = ((1241, 721), (1269, 705), (1283, 680), (1355, 725), (1205, 771))
_RUIN_COALS = ((1227, 814), (1255, 793), (1274, 828),
               (1306, 807), (1342, 819), (1380, 820))


def _anchor(x, y):
    # Координаты деталей иллюстрации map-background в масштабе 19×13 клеток.
    return FIELD_X + round(x * FIELD_W / 1463), FIELD_Y + round(y * FIELD_H / 1001)


@lru_cache(maxsize=64)
def _haze(size, color, opacity):
    """Мягкое пятно для дыма, тумана и локального света."""
    stamp = pygame.Surface((64, 64), pygame.SRCALPHA)
    for r in range(32, 0, -1):
        alpha = round(opacity * (1 - (r / 32)**2)**3)
        pygame.draw.circle(stamp, (*color, alpha), (32, 32), r)
    return pygame.transform.smoothscale(stamp, size)


def _place(screen, sprite, x, y):
    screen.blit(sprite, sprite.get_rect(center=(round(x), round(y))))





def _tavern_smoke(screen, t, wind, source, count, rise, color, opacity, lifetime):
    x, y = _anchor(*source)
    for i in range(count):
        age = (t / lifetime + i / count) % 1
        step = int(age * 12)
        size = 24 + step * 6
        alpha = round(opacity * (1 - age) / 5) * 5
        if alpha <= 0:
            continue
        puff = _haze((size, size), color, alpha)
        drift = age * (25 * wind + 13 * math.sin(t * .9 + i * 1.7))
        _place(screen, puff, x + drift, y - age * rise)


def _tavern_sparks(screen, t, wind, sources, count, smolder=False):
    for i in range(count):
        age = (t / (3.4 if smolder else 1.7) + i * .618) % 1
        fade = math.sin(age * math.pi)
        x, y = _anchor(*sources[i % len(sources)])
        x += age * wind * (9 if smolder else 18) + 3 * math.sin(i * 2.4 + age * 5)
        y -= age * (22 if smolder else 82) + i % 4 * 3
        alpha = round(fade * (3 if smolder else 6)) * 25
        if alpha:
            _place(screen, _haze((10, 14), (255, 146, 44), alpha), x, y)
            _place(screen, _haze((4, 6), (255, 220, 136), alpha), x, y)


def _tavern(screen, t, wind, stage):
    if stage < 2:
        # Preserve the intact chimney exactly, including its original timing.
        x, y = _anchor(1214, 661)
        for i in range(15):
            age = (t / 5.6 + i / 15) % 1
            step = int(age * 15)
            size = 22 + 5 * step
            smoke = _haze((size, size), (162, 175, 187), 45 - 3 * step)
            drift = age * (42 * wind + 15 * math.sin(t * 1.4 - age * 6))
            _place(screen, smoke, x + drift, y - 4 - 125 * age)

    for i, pos in enumerate(_TAVERN_WINDOWS):
        strength = _WINDOW_STRENGTH[stage][i]

        if not strength:
            continue
        flicker = math.sin(t * 3.2 + i) + .5 * math.sin(t * 8.3 + i * 2)
        opacity = round((60 + 10 * round(flicker * 2)) * strength)
        glow = _haze((51, 56), (255, 155, 44), opacity)
        _place(screen, glow, *_anchor(*pos))

    if stage == 2:
        _tavern_smoke(screen, t, wind, _ROOF_BREACH, 13, 135, (103, 111, 116), 80, 5)
    elif stage == 3:
        for i, source in enumerate(_ROOF_FIRE):
            _tavern_smoke(screen, t + i * .41, wind, source, 6, 165,
                          (75, 79, 84), 90, 4.2)
        for i, source in enumerate(_ROOF_FIRE):
            x, y = _anchor(*source)
            flicker = 70 + 10 * round(2 * math.sin(t * 6.7 + i * 1.9))
            _place(screen, _haze((78, 70), (255, 114, 28), flicker), x, y)
            # Подсвечиваем нарисованные языки пламени изнутри.
            rise = 9 * math.sin(t * 9 + i * 2)
            _place(screen, _haze((28, 48), (255, 164, 52), flicker + 25), x, y + rise)
        _tavern_sparks(screen, t, wind, _ROOF_FIRE, 24)
    elif stage == 4:
        # No surviving chimney, window light or tall flames over the ruin art.
        for i, source in enumerate(_RUIN_COALS):
            x, y = _anchor(*source)
            pulse = 35 + 5 * round(3 * math.sin(t * 1.8 + i * 2.1))
            _place(screen, _haze((26, 16), (219, 75, 24), pulse), x, y)
            _place(screen, _haze((8, 5), (255, 149, 58), pulse + 50), x, y)
        for source in _RUIN_COALS[1::2]:
            _tavern_smoke(screen, t, wind, source, 4, 65, (100, 105, 110), 35, 7)
        _tavern_sparks(screen, t, wind, _RUIN_COALS, 5, smolder=True)


def _landmarks(screen, t, wind, weather, tavern_stage=0):
    _tavern(screen, t, wind, tavern_stage)

    x, y = _anchor(228, 150)
    for i in range(17):
        age = (t * (.18 + .025 * (i % 5)) + i * .618) % 1
        a = i * 2.4 + age * 4
        px = x + (18 + i % 4 * 4) * math.cos(a)
        py = y + 42 - age * 93 + 4 * math.sin(a)
        spark = _haze((14, 14), (86, 255, 226), 30 * round(6 * math.sin(age * math.pi)))
        _place(screen, spark, px, py)
        if .25 < age < .75:
            pygame.draw.circle(screen, (169, 250, 229), (round(px), round(py)), 1)

    moon = _anchor(1131, 42)
    if weather == "blood_moon":
        _place(screen, _haze((680, 440), (202, 39, 38), 115), *moon)
        _place(screen, _haze((120, 120), (255, 65, 27), 195), *moon)
    else:
        strength = 24 + 4 * round(2 * math.sin(t * .42))
        _place(screen, _haze((430, 270), (148, 195, 244), strength), *moon)


@lru_cache(maxsize=8)
def _fog_bank(variant, dense):
    rng = random.Random(217 + variant)
    bank = pygame.Surface((520, 180), pygame.SRCALPHA)
    color = (155, 192, 182) if dense else (131, 167, 193)
    for i in range(18):
        x = 70 + i * 22
        y = 90 + round(18 * math.sin(i * .49 + variant)) + rng.randrange(-12, 12)
        w = min(2*x, 2*(520-x), rng.randrange(140, 320))
        h = rng.randrange(48, 120)
        puff = _haze((w, h), color, rng.randrange(14, 33) if dense else 11)
        _place(bank, puff, x, y)
    return bank


def _mist(screen, t, weather, wind):
    dense = weather == "dense_fog"
    for i in range(16 if dense else 9):
        # Отдельные полосы движутся с разной скоростью за границами кадра.
        layer = i % 2
        bank = _fog_bank(i % 4, dense)
        x = (i * 719 + t * (11 + layer * 8) * wind) % (FIELD_W + 520) - 260
        if i < 9:
            y = (145 if layer else FIELD_H - 130) + 52 * math.sin(i * 4 + t * .17)
        else:
            y = 220 + (i - 9) * 90 + 72 * math.sin(i * 2.4 + t * .23)
        _place(screen, bank, FIELD_X + x, FIELD_Y + y)


def _particles(screen, t, weather, wind):
    snow = weather == "blizzard"
    rain = weather == "storm"
    for i in range(135 if snow or rain else 23):
        speed = (390 if rain else 90 if snow else 23) * (1 + (i % 9) / 10)
        y = (i * 397 + t * speed) % FIELD_H
        x = (i * 853 + t * wind * 39 + 10 * math.sin(i + t * 1.7)) % FIELD_W
        if not (rain or snow):
            # Хвоя падает с крон по краям, оставляя центр открытым.
            x = x * .14 if i % 2 else FIELD_W - x * .14
        px, py = FIELD_X + int(x), FIELD_Y + int(y)
        if rain:
            pygame.draw.aaline(screen, (88, 112, 132), (px, py), (px - 3, py - 11))
        elif snow:
            pygame.draw.circle(screen, (181, 206, 221), (px, py), 2 if i % 7 == 0 else 1)
        else:
            angle = i + t * (1 + i % 3)
            end = (px + round(5 * math.cos(angle)), py + round(5 * math.sin(angle)))
            if i % 4:
                pygame.draw.line(screen, (94, 122, 91), (px, py), end)
            else:
                pygame.draw.polygon(screen, (166, 115, 59), [(px-2, py), (px+2, py+2), end])


def draw_atmosphere(screen, weather, effects, illustrated, t, tavern_stage=0):
    """Draw ambient effects; tavern_stage: 0 intact, 1 worn, 2 breached,
    3 burning roof, 4 smoldering ruins. Structural damage comes from map art.
    Time is in seconds; no particle state or gameplay RNG is advanced here.
    """
    previous = screen.get_clip()
    screen.set_clip(previous.clip(_FIELD))
    try:
        wind = 3 if weather in ("storm", "blizzard") else 1
        _mist(screen, t, weather, wind)
        if illustrated:
            _landmarks(screen, t, wind, weather, max(0, min(4, tavern_stage)))
        if weather == "storm":
            for event in effects:
                if event.get("kind") == "storm":
                    x, y = event["points"][-1]
                    halo = _haze((300, 240), (185, 204, 255), round(event["timer"] / 2) * 13)
                    _place(screen, halo, x, y)
        _particles(screen, t, weather, wind)
    finally:
        screen.set_clip(previous)
