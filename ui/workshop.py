"""Витрина постоянных улучшений и открываемых противников."""
from functools import lru_cache
import math

import pygame

from game.core.config import ENEMY_TYPES, WIDTH, HEIGHT, get_font
from game.core.game_rules import UPGRADES
from game.media.sprites_loader import get_enemy_sprite, get_sprite
from game.progression.unlocks import UNLOCKABLE_MONSTERS, is_monster_unlocked
from ui.atmosphere import _haze, _place
from ui.tavern_menu import GOLD, IVORY, _art, _label, _panel

ICONS = ("strong_tavern", "ases_endurance", "ancestors_wrath", "rune_wisdom",
         "stone_masonry", "rune_bastion", "rich_hand", "coin", "purse")
MINT = (139, 231, 205)
DIM = (192, 201, 212)


def get_shop_upgrade_rects(num_upgrades):
    return [pygame.Rect(58, 135 + i*116, 804, 106) for i in range(num_upgrades)]


def get_shop_monster_rects():
    return [(key, pygame.Rect(951 + i*467, 813, 448, 215))
            for i, key in enumerate(UNLOCKABLE_MONSTERS)]


def get_shop_back_button():
    return {"rect": pygame.Rect(58, 966, 280, 62), "text": "Назад   ·   Esc", "action": "back"}


@lru_cache(maxsize=24)
def _icon(key, size):
    atlas = get_sprite("shop-icons.png")
    if atlas is None or key not in ICONS:
        return get_font(size//2, bold=True).render("◆", True, GOLD)
    row, col = divmod(ICONS.index(key), 3)
    side = atlas.get_width()//3
    # Вершина кристалла выступает выше границы второй строки.
    y = (0, 398, 829)[row] if col == 2 else (0, 409, 825)[row]
    bottom = (395, 823, atlas.get_height())[row]
    tile = atlas.subsurface((col*side, y, side, bottom-y))
    return pygame.transform.smoothscale(tile, (size, size))


def _background(screen, t):
    hall = get_sprite("shop-hall.png", (WIDTH, HEIGHT))
    if hall is None:
        screen.fill((14, 22, 32))
        return
    screen.blit(hall, (0, 0))
    pulse = round(3*math.sin(2*t))
    _place(screen, _haze((305, 290), (52, 233, 239), 60+12*pulse), 1292, 602)
    for x, y in ((1860, 598), (990, 399)):
        flicker = round(2*math.sin(7*t+x)+math.sin(13*t))
        _place(screen, _haze((245, 296), (255, 157, 41), 65+12*flicker), x, y)
    for i in range(18):
        age = (t*.35+i*.618) % 1
        _place(screen, _haze((9, 12), (121, 253, 255), 35*round(6*math.sin(age*math.pi))),
               1292 + 57*math.sin(i*2.7+t) + 32*age, 596-165*age)


def _price(screen, pos, price, silver, hover, done):
    x, y = pos
    if price is None:
        _label(screen, done, 20, pos, MINT)
        return
    available = silver >= price
    color = IVORY if available else DIM
    _place(screen, _icon("coin", 32), x-34, y-12)
    _label(screen, str(price), 24, (x+16, y-12), color)
    hint = "Купить" if available else f"Нужно ещё {price-silver}"
    _label(screen, hint, 17, (x, y+18),
           (IVORY if hover else GOLD) if available else (241, 161, 133), 165)


def _card(screen, rect, key, price, silver, mouse, purchase, now):
    hot = rect.collidepoint(mouse) and price is not None and price <= silver
    screen.blit(_panel(*rect.size), rect)
    if hot:
        pygame.draw.rect(screen, GOLD, rect, 2, border_radius=12)
        _place(screen, _haze((168, 90), (255, 179, 69), 65), rect.right-106, rect.centery)
    if purchase and key == purchase[0]:
        progress = (now-purchase[1])/900
        if 0 <= progress < 1:
            fx = pygame.Surface(rect.size, pygame.SRCALPHA)
            alpha = round(220*(1-progress))
            pygame.draw.rect(fx, (*MINT, alpha), fx.get_rect(), 3, border_radius=12)
            for i in range(15):
                age = (progress + i*.12) % 1
                pygame.draw.circle(fx, (*GOLD, alpha),
                                   (15+(i*137)%(rect.w-30), round((1-age)*rect.h)), 2)
            screen.blit(fx, rect)
    return hot


def draw_shop_screen(screen, save_data, upgrades_list, get_price_func, purchase=None):
    now = pygame.time.get_ticks()
    _background(screen, now/1000)
    mouse = pygame.mouse.get_pos()
    silver = save_data["silver"]
    hovered = -1
    _label(screen, "ЛАВКА", 46, (167, 55), GOLD)
    _label(screen, "Улучшения действуют во всех забегах", 19, (258, 102), DIM)
    screen.blit(_panel(251, 79), (611, 31))
    _place(screen, _icon("purse", 66), 663, 68)
    _label(screen, "СЕРЕБРО", 15, (770, 54), GOLD)
    _label(screen, str(int(silver)), 27, (770, 84), IVORY, 138)
    for i, (key, rect) in enumerate(zip(upgrades_list, get_shop_upgrade_rects(len(upgrades_list)))):
        cfg = UPGRADES[key]
        level = save_data["upgrades"].get(key, 0)
        price = get_price_func(save_data, key)
        hot = _card(screen, rect, key, price, silver, mouse, purchase, now)
        if hot:
            hovered = i
        x, y = rect.topleft
        _place(screen, _icon(key, 88), x+63, y+53)
        screen.blit(get_font(25, bold=True).render(cfg["name"], True, IVORY), (x+128, y+20))
        screen.blit(get_font(19).render(cfg["desc"], True, DIM), (x+128, y+59))
        _label(screen, f'{level} / {cfg["max_level"]}', 18, (x+520, y+36), GOLD)
        for j in range(cfg["max_level"]):
            px = x+520+round((j-(cfg["max_level"]-1)/2)*23)
            points = [(px-8,y+70),(px,y+61),(px+8,y+70),(px,y+79)]
            pygame.draw.polygon(screen, MINT if j < level else (132, 123, 108),
                                points, 0 if j < level else 2)
        pygame.draw.line(screen, (88, 75, 58), (x+607, y+21), (x+607, y+85))
        _price(screen, (rect.right-106, rect.centery), price, silver, hot, "Максимум")

    _place(screen, _haze((805, 108), (9, 13, 19), 245), 1409, 775)
    _label(screen, "НОВЫЕ ВРАГИ В ЗАБЕГАХ", 26, (1409, 775), IVORY)
    for i, (key, rect) in enumerate(get_shop_monster_rects()):
        cfg = UNLOCKABLE_MONSTERS[key]
        price = None if is_monster_unlocked(save_data, key) else cfg["price"]
        hot = _card(screen, rect, key, price, silver, mouse, purchase, now)
        if hot:
            hovered = 100+i
        sprite = get_enemy_sprite(key, (135, 135), "walk", (now//180)%4 if hot else 0, 1)
        if sprite:
            _place(screen, sprite, rect.x+87, rect.y+87)
        _label(screen, ENEMY_TYPES[key]["name"], 23, (rect.x+289, rect.y+46), IVORY, 265)
        _price(screen, (rect.x+289, rect.y+110), price, silver, hot, "Открыто")
        _label(screen, cfg["hint"], 16, (rect.centerx, rect.y+177), DIM, 405)

    back = get_shop_back_button()
    hot = back["rect"].collidepoint(mouse)
    screen.blit(pygame.transform.smoothscale(_art(2, hot), back["rect"].size), back["rect"])
    _label(screen, back["text"], 21, back["rect"].center)
    if purchase and now-purchase[1] < 1700:
        key = purchase[0]
        if key in UPGRADES:
            msg = f'{UPGRADES[key]["name"]}   ·   Уровень {save_data["upgrades"][key]}'
        else:
            msg = f'{ENEMY_TYPES[key]["name"]}   ·   Открыто'
        screen.blit(_panel(488, 62), (374, 966))
        _label(screen, msg, 21, (618, 997), MINT, 456)
    return 99 if hot else hovered
