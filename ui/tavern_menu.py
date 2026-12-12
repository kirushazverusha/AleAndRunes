"""Главное меню в логическом разрешении 1920×1080."""
from functools import lru_cache
import math

import pygame

from game.core.config import WIDTH, HEIGHT, get_font
from game.core.game_rules import DIFFICULTY_MODES
from game.media.sprites_loader import get_sprite
from game.progression.pantheon import PATRON_GODS
from ui.atmosphere import _haze, _place
from ui.patron_fx import emblem

GOLD = (232, 191, 122)
IVORY = (255, 242, 213)
ACTIONS = (("start_run", "Начать забег"), ("multiplayer", "Мультиплеер"),
           ("difficulty", "Сложность"), ("shop", "Лавка"),
           ("bestiary", "Бестиарий"), ("achievements", "Достижения"),
           ("settings", "Настройки"), ("quit", "Выход"))


def get_prepare_buttons():
    buttons = [
        {"rect": pygame.Rect(88, 326 + i*73, 426, 67), "action": action, "text": label}
        for i, (action, label) in enumerate(ACTIONS)
    ]
    for i, (key, god) in enumerate(PATRON_GODS.items()):
        buttons.append({"rect": pygame.Rect(1326+i*83, 869, 72, 72),
                        "action": "patron", "key": key, "text": god["name"]})
    return buttons


@lru_cache(maxsize=8)
def _art(index, hover=False):
    atlas = get_sprite("menu-art.png")
    top, bottom, size = ((0, 763, (476, 286)), (766, 990, (426, 67)),
                         (1012, 1245, (426, 67)))[index]
    if atlas is None:
        part = pygame.Surface(size)
        part.fill((22, 30, 40))
        pygame.draw.rect(part, GOLD, part.get_rect(), 2)
        if index == 0:
            _label(part, "ALE & RUNES", 48, part.get_rect().center)
        return part
    part = pygame.transform.smoothscale(atlas.subsurface((0, top, 1254, bottom-top)), size)
    if hover:
        part.fill((46, 36, 20), special_flags=pygame.BLEND_RGB_ADD)
    return part


def _label(screen, text, size, pos, color=IVORY, limit=600):
    font = get_font(size, bold=True)
    while size > 13 and font.size(text)[0] > limit:
        size -= 1
        font = get_font(size, bold=True)
    _place(screen, font.render(text, True, (10, 8, 8)), pos[0]+1, pos[1]+2)
    _place(screen, font.render(text, True, color), *pos)


@lru_cache(maxsize=4)
def _panel(w, h):
    panel = pygame.Surface((w, h), pygame.SRCALPHA)
    for margin, color, stroke in ((0, (6, 14, 23, 237), 0), (1, (166, 125, 73), 2),
                                   (7, (85, 74, 58), 1)):
        pygame.draw.rect(panel, color, panel.get_rect().inflate(-2*margin, -2*margin),
                         stroke, border_radius=12)
    return panel


def _hall(screen, t):
    hall = get_sprite("menu-hall.png", (WIDTH, HEIGHT))
    if hall is None:
        screen.fill((10, 21, 32))
        return
    screen.blit(hall, (0, 0))
    for i, (x, y) in enumerate(((1334, 179), (1394, 211), (1791, 183),
                                 (1837, 126), (1886, 572), (1288, 254))):
        phase = t*8 + i*2.7
        flicker = math.sin(phase) + .55*math.sin(phase*2.6)
        _place(screen, _haze((128, 148), (255, 166, 54), 75+15*round(flicker*2)), x, y)
        _place(screen, _haze((10, 32), (255, 250, 192), 195), x+2*flicker, y-3*flicker)
    for i in range(7):
        phase = t*5 + i*2.3
        _place(screen, _haze((126, 202), (255, 185, 48), 65+15*round(2*math.cos(phase))),
               1500+i*30+6*math.cos(phase), 585+30*math.sin(phase))
    for i in range(26):
        age = (t*(.35+.04*(i%6))+i*.618) % 1
        x = 1490 + i*73%202 + 16*math.cos(t*2+i) + age*24
        y = 677-age*(175+i%7*18)
        _place(screen, _haze((9, 18), (255, 190, 62), round(7*math.sin(age*math.pi))*35), x, y)
        if i < 9:
            _place(screen, _haze((134, 98), (187, 162, 140), 22),
                   1580+45*math.sin(i+t), 560-185*age)
    for i in range(38):
        x = 760+(i*137+t*10)%440
        y = 176+(i*97+t*17)%572
        _place(screen, _haze((8, 8), (165, 235, 248), 60+20*round(3*math.sin(i+t))), x, y)


def draw_prepare_screen(screen, silver, difficulty="normal", best_endless=0, patron_god="none"):
    t = pygame.time.get_ticks()/1000
    _hall(screen, t)
    _place(screen, _art(0), 301, 160)
    _place(screen, _haze((82, 82), (51, 255, 237), 65+15*round(3*math.sin(t*2))), 301, 268)
    screen.blit(_panel(244, 60), (1644, 28))
    _label(screen, f"Серебро   {int(silver)}", 22, (1766, 58), IVORY, 210)
    screen.blit(_panel(580, 252), (1202, 802))
    mouse = pygame.mouse.get_pos()
    hovered = -1
    preview = patron_god if patron_god in PATRON_GODS else "none"
    mode = DIFFICULTY_MODES.get(difficulty, DIFFICULTY_MODES["normal"])
    for i, button in enumerate(get_prepare_buttons()):
        rect = button["rect"]
        action = button["action"]
        hot = rect.collidepoint(mouse)
        if hot:
            hovered = i
        if action == "patron":
            key = button["key"]
            if hot:
                preview = key
            if key == patron_god or hot:
                pygame.draw.circle(screen, GOLD if key == patron_god else IVORY, rect.center, 34, 2)
            if key == "none":
                pygame.draw.circle(screen, IVORY, rect.center, 18, 2)
                pygame.draw.line(screen, IVORY, rect.move(-14, 14).center, rect.move(14, -14).center, 2)
            else:
                _place(screen, emblem(key, 76), *rect.center)
            continue
        start = action == "start_run"
        screen.blit(_art(1 if start else 2, hot), rect)
        label = button["text"]
        if action == "difficulty":
            label = mode["name"]
            _label(screen, "‹", 24, (rect.left+73, rect.centery), GOLD)
            _label(screen, "›", 24, (rect.right-73, rect.centery), GOLD)
        _label(screen, label, 26 if start else 23, rect.center, GOLD if hot else IVORY, 250)
    _label(screen, "СЛОЖНОСТЬ", 16, (301, 938), GOLD)
    _label(screen, mode["desc"], 18, (301, 968), IVORY, 530)
    if best_endless or mode["endless"]:
        _label(screen, f"Рекорд Рагнарёка   {best_endless} волн", 18, (301, 1008), GOLD)
    god = PATRON_GODS[preview]
    title = "Без покровителя" if preview == "none" else "Покровитель   " + god["name"]
    _label(screen, title, 25, (1492, 839), god["color"])
    _label(screen, god["bonus_text"], 20, (1492, 970), IVORY, 540)
    _label(screen, god["malus_text"], 18, (1492, 1007), GOLD, 540)
    return hovered


class MenuTransition:
    """Сохраняет предыдущий кадр только в момент смены экрана."""
    def __init__(self):
        self.in_menu = None
        self.previous = None

    def begin(self, screen, in_menu, now):
        if self.in_menu is not None and in_menu != self.in_menu:
            self.previous = screen.copy()
            self.start = now
        self.in_menu = in_menu

    def draw(self, screen, now):
        if self.previous is None:
            return
        progress = min(1, (now - self.start) / 240)
        if progress >= 1:
            self.previous = None
            return
        self.previous.set_alpha(round(255 * (1 - progress)**2))
        screen.blit(self.previous, (0, 0))
