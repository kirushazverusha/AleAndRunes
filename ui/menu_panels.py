"""Настройки и пауза в логических координатах интерфейса."""
from functools import lru_cache

import pygame

from game.core.config import HEIGHT, WIDTH
from game.media.sprites_loader import get_sprite
from ui.atmosphere import _place
from ui.tavern_menu import GOLD, IVORY, _art, _hall, _label, _panel

DROPDOWN_VISIBLE = 6
RIME = (121, 232, 223)
IRON = (13, 26, 34)
CX = WIDTH // 2


@lru_cache(maxsize=2)
def _shade(alpha):
    layer = pygame.Surface((WIDTH, HEIGHT))
    layer.fill((4, 10, 18))
    layer.set_alpha(alpha)
    return layer


def _frame(screen, size, title, title_y, field):
    if not field:
        _hall(screen, pygame.time.get_ticks()/1000)
    screen.blit(_shade(158 if field else 96), (0, 0))
    frame = get_sprite("menu-frame.png", size)
    _place(screen, frame or _panel(*size), CX, HEIGHT//2)
    _label(screen, title, 39, (CX, title_y), IVORY)
    for sign in (-1, 1):
        x = CX+sign*148
        pygame.draw.line(screen, (169, 125, 70), (x, title_y), (x+sign*84, title_y))
        pygame.draw.polygon(screen, GOLD, [(x-6,title_y), (x,title_y-6),
                                          (x+6,title_y), (x,title_y+6)])


def get_menu_buttons():
    actions = [("resume", "Продолжить"), ("restart", "Заново"),
               ("settings", "Настройки"), ("main_menu", "Главное меню"), ("quit", "Выход")]
    return [{"rect": pygame.Rect(CX-213, 376+i*78, 426, 67), "text": label, "action": action}
            for i, (action, label) in enumerate(actions)]


def draw_pause_menu(screen):
    _frame(screen, (644, 676), "ПАУЗА", 314, True)
    hovered = -1
    for i, btn in enumerate(get_menu_buttons()):
        rect = btn["rect"]
        hot = rect.collidepoint(pygame.mouse.get_pos())
        if hot:
            hovered = i
        screen.blit(_art(1 if i == 0 else 2, hot), rect)
        _label(screen, btn["text"], 25, rect.center, GOLD if hot and i else IVORY)
    _label(screen, "Esc   ·   Продолжить", 18, (CX, 789), GOLD)
    return hovered


def get_settings_sliders():
    return [{"rect": pygame.Rect(CX-268, y, 536, 16), "action": key}
            for key, y in (("music", 340), ("sfx", 433))]


def get_settings_buttons(resolution_name="1920x1080"):
    return [
        {"rect": pygame.Rect(CX-280, 514, 560, 68), "action": "resolution", "text": resolution_name},
        {"rect": pygame.Rect(CX-280, 605, 560, 68), "action": "fullscreen", "text": "Полный экран"},
        {"rect": pygame.Rect(CX-213, 749, 426, 67), "action": "back", "text": "Назад"},
    ]


def get_resolution_items(labels, scroll=0):
    rect = get_settings_buttons()[0]["rect"]
    start = max(0, min(scroll, len(labels)-DROPDOWN_VISIBLE))
    return [{"rect": pygame.Rect(rect.x, rect.bottom+8+row*46, rect.w, 46),
             "label": label, "idx": start+row}
            for row, label in enumerate(labels[start:start+DROPDOWN_VISIBLE])]


def draw_slider(screen, slider, value):
    rect = slider["rect"]
    value = max(0, min(1, value))
    label = "Музыка" if slider["action"] == "music" else "Звуки"
    _label(screen, label, 23, (rect.x+42, rect.y-26))
    _label(screen, f"{round(value*100)}%", 22, (rect.right-25, rect.y-26), RIME)
    pygame.draw.rect(screen, (107, 78, 45), rect.inflate(6, 6), border_radius=10)
    pygame.draw.rect(screen, IRON, rect, border_radius=8)
    x = rect.x + round(rect.w*value)
    y = rect.centery
    if value:
        pygame.draw.rect(screen, (43, 142, 145), (rect.x,y-5,x-rect.x,10), border_radius=5)
        pygame.draw.line(screen, RIME, (rect.x,y-2), (x,y-2), 2)
    for i in range(11):
        tick = rect.x + round(i*rect.w/10)
        pygame.draw.line(screen, GOLD, (tick,y+14), (tick,y+18 if i%5 else y+22))
    for radius, color in ((19, (83, 51, 25)), (16, GOLD), (12, IRON), (9, RIME)):
        pygame.draw.polygon(screen, color, [(x-radius,y),(x,y-radius),(x+radius,y),(x,y+radius)])


def draw_settings_screen(screen, fullscreen, music_vol, sfx_vol,
                         dropdown_open=False, res_labels=None, res_idx=1,
                         resolution_name="1920x1080", dropdown_scroll=0, from_pause=False):
    _frame(screen, (804, 840), "НАСТРОЙКИ", 239, from_pause)
    mouse = pygame.mouse.get_pos()
    hovered = -1
    for i, slider in enumerate(get_settings_sliders()):
        draw_slider(screen, slider, (music_vol, sfx_vol)[i])
        if not dropdown_open and slider["rect"].inflate(20, 40).collidepoint(mouse):
            hovered = 3+i
    for i, btn in enumerate(get_settings_buttons(resolution_name)):
        rect = btn["rect"]
        hot = rect.collidepoint(mouse) and (not dropdown_open or i == 0)
        if hot:
            hovered = i
        if i == 2:
            screen.blit(_art(1, hot), rect)
            _label(screen, "Назад   ·   Esc", 24, rect.center)
            continue
        screen.blit(_panel(*rect.size), rect)
        if hot:
            pygame.draw.rect(screen, GOLD, rect, 2, border_radius=12)
        y = rect.centery
        if i == 0:
            _label(screen, "Разрешение", 22, (CX-187, y))
            _label(screen, resolution_name, 22, (CX+130, y), GOLD, 186)
            dy = -6 if dropdown_open else 6
            pygame.draw.polygon(screen, GOLD, [(CX+229,y-dy),(CX+249,y-dy),(CX+239,y+dy)])
        else:
            _label(screen, btn["text"], 22, (CX-177, y))
            _label(screen, "Вкл" if fullscreen else "Выкл", 20, (CX+124, y), RIME if fullscreen else IVORY)
            switch = pygame.Rect(CX+170, y-16, 86, 32)
            pygame.draw.rect(screen, (31, 102, 106) if fullscreen else (52, 48, 47), switch, border_radius=16)
            pygame.draw.rect(screen, GOLD, switch, 2, border_radius=16)
            center = (switch.right-17 if fullscreen else switch.left+17, y)
            pygame.draw.circle(screen, GOLD, center, 13)
            pygame.draw.circle(screen, IVORY, center, 9)
    if dropdown_open:
        labels = res_labels or ["1280x720", "1600x900", "1920x1080", "2560x1440"]
        items = get_resolution_items(labels, dropdown_scroll)
        bounds = items[0]["rect"].union(items[-1]["rect"])
        pygame.draw.rect(screen, IRON, bounds.inflate(12, 12))
        pygame.draw.rect(screen, GOLD, bounds.inflate(12, 12), 2)
        for item in items:
            r = item["rect"]
            hot = r.collidepoint(mouse)
            if hot:
                hovered = 5+item["idx"]
                pygame.draw.rect(screen, (71, 58, 42), r)
            current = item["idx"] == res_idx
            if current:
                pygame.draw.circle(screen, RIME, (r.left+26, r.centery), 5)
            _label(screen, item["label"], 21, r.center, RIME if current else IVORY, 470)
        if len(labels) > DROPDOWN_VISIBLE:
            h = max(20, round(bounds.h*DROPDOWN_VISIBLE/len(labels)))
            y = bounds.y + round((bounds.h-h)*items[0]["idx"]/(len(labels)-DROPDOWN_VISIBLE))
            pygame.draw.rect(screen, GOLD, (bounds.right-7, y, 5, h), border_radius=2)
    return hovered
