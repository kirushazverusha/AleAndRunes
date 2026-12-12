"""Панели боя и выбор дара. Не меняют параметры забега."""
from functools import lru_cache
import math

import pygame

from game.core.config import HEIGHT, WIDTH, STATS_X, STATS_Y, STATS_W, STATS_H, get_font
from game.media.sprites_loader import get_sprite
from ui.atmosphere import _haze, _place
from ui.menu_panels import _shade
from ui.tavern_menu import GOLD, IVORY, _label, _panel
from ui.workshop import _icon

# Имена передаются и клиенту, где у карт нет обработчиков.
GIFTS = ("Ярость Уруза", "Взор Хеймдалля", "Скорость Совело", "Милость Фрейи",
         "Стойкость Асов", "Щит Валгаллы", "Кузница Брока", "Око Одина",
         "Мудрость Мимира", "Гнев Тора", "Дыхание Нифльхейма", "Яд Мирового Змея",
         "Проклятие Локи", "Эхо Вальгаллы", "Руна Берсерка", "Молот Громовержца")
MINT = (126, 236, 224)


@lru_cache(maxsize=24)
def gift_icon(name):
    atlas = get_sprite("divine-gifts.png")
    if atlas is None or name not in GIFTS:
        return _icon("rich_hand", 180)
    row, col = divmod(GIFTS.index(name), 4)
    side = atlas.get_width()/4
    x = round(side*col)
    edges = (0, 311, 622, 927, atlas.get_height())
    tile = atlas.subsurface((x, edges[row], round(side*(col+1))-x, edges[row+1]-edges[row]))
    return pygame.transform.smoothscale(tile, (184, 184))


@lru_cache(maxsize=32)
def trim(size):
    # Сохраняем пропорции резных углов на узких и высоких панелях.
    atlas = get_sprite("menu-frame.png")
    if atlas is None:
        return _panel(*size)
    w, h = size
    panel = pygame.Surface(size, pygame.SRCALPHA)
    edge = min(32, w//6, h//6)
    sw, sh = atlas.get_size()
    sx, sy = (0, 212, sw-212, sw), (0, 212, sh-212, sh)
    dx, dy = (0, edge, w-edge, w), (0, edge, h-edge, h)
    for i in range(3):
        for j in range(3):
            part = atlas.subsurface((sx[i], sy[j], sx[i+1]-sx[i], sy[j+1]-sy[j]))
            scaled = pygame.transform.smoothscale(part, (dx[i+1]-dx[i], dy[j+1]-dy[j]))
            panel.blit(scaled, (dx[i], dy[j]))
    return panel


def get_card_rect(index):
    return pygame.Rect(WIDTH//2-621+426*index, HEIGHT//2-242, 390, 508)


def draw_cards(screen, active_cards):
    screen.blit(_shade(190), (0, 0))
    _label(screen, "ДАРЫ БОГОВ", 44, (WIDTH//2, 205), GOLD)
    _label(screen, "Выберите один дар", 23, (WIDTH//2, 257))
    hovered = -1
    t = pygame.time.get_ticks()/1000
    for i, card in enumerate(active_cards):
        name, desc, _, duration = card[:4]
        rare = len(card) > 5 and card[5] == "rare"
        rect = get_card_rect(i)
        x, y = rect.centerx, rect.y
        hot = rect.collidepoint(pygame.mouse.get_pos())
        if hot:
            hovered = i
        accent = GOLD if rare else MINT
        screen.blit(trim(rect.size), rect)
        if hot:
            pygame.draw.rect(screen, accent, rect.inflate(-4, -4), 3, border_radius=6)
        color = (169, 86, 255) if rare else (42, 171, 183)
        _place(screen, _haze((338, 254), color, 156 if hot else 86), x, y+172)
        _label(screen, "РЕДКИЙ ДАР" if rare else "ОБЫЧНЫЙ ДАР", 17, (x, y+49), accent)
        _place(screen, gift_icon(name), x, y+166+round(4*math.sin(2*t+i)))
        _label(screen, name, 26, (x, y+292), IVORY, 336)
        pygame.draw.line(screen, (138, 108, 69), (x-140,y+322), (x+140,y+322))
        font = get_font(22)
        lines = [""]
        for word in desc.split():
            line = (lines[-1]+" "+word).strip()
            if font.size(line)[0] > 315:
                lines.append(word)
            else:
                lines[-1] = line
        for j, line in enumerate(lines):
            _place(screen, font.render(line, True, IVORY), x, y+379+28*(j-(len(lines)-1)/2))
        _label(screen, "До конца забега" if duration == "permanent" else "Сразу",
               19, (x, y+457), accent)
    return hovered


def draw_build_help(screen, hp, maximum):
    x, y = STATS_X+STATS_W//2, STATS_Y+STATS_H+8
    screen.blit(trim((STATS_W, HEIGHT-y-10)), (STATS_X, y))
    _label(screen, "ТАВЕРНА", 20, (x,y+47), GOLD)
    _place(screen, _icon("strong_tavern", 136), x, y+147)
    ratio = max(0, min(1, hp/max(1, maximum)))
    color = MINT if ratio > .5 else GOLD if ratio > .25 else (255, 131, 109)
    _label(screen, f"{hp} / {maximum} HP", 21, (x,y+248), color)
    pygame.draw.rect(screen, (44, 49, 53), (x-104,y+275,208,9))
    pygame.draw.rect(screen, color, (x-104,y+275,round(208*ratio),9))
    _label(screen, "СТРОИТЕЛЬСТВО", 17, (x,y+345), GOLD)
    for i, hint in enumerate(("Выберите руну слева", "ЛКМ по полю — башня", "ПКМ по полю — стена",
                              "ЛКМ по башне — свойства")):
        _label(screen, hint, 16, (x,y+390+30*i), IVORY, 234)
