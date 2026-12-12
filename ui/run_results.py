"""Итоги забега. Отрисовка не начисляет наград и не меняет статистику."""
from functools import lru_cache
import math

import pygame

from game.core.config import WIDTH, HEIGHT, get_font
from game.media.sprites_loader import get_sprite
from ui.atmosphere import _haze, _place
from ui.tavern_menu import GOLD, IVORY, _art, _label, _panel
from ui.workshop import _icon


def get_end_buttons():
    return [{"rect": pygame.Rect(143 + i*321, 831, 302, 62), "text": label, "action": action}
            for i, (label, action) in enumerate((("В меню", "restart"), ("Выход", "quit")))]


@lru_cache(maxsize=2)
def _landscape(win):
    art = get_sprite("run-results.png")
    if art is None:
        return None
    w, h = art.get_size()
    half = h//2
    region = art.subsurface((0, 0 if win else h-half, w, half))
    return pygame.transform.smoothscale(region, (WIDTH, HEIGHT))


def _scene(screen, win, t):
    image = _landscape(win)
    if image is None:
        screen.fill((14, 25, 38))
        return
    screen.blit(image, (0, 0))
    if win:
        _place(screen, _haze((510, 420), (255, 213, 122), 60+10*round(2*math.sin(t))), 1020, 205)
        lights = ((946, 664), (1104, 640), (1238, 622), (1454, 620), (1643, 626), (1848, 649))
    else:
        lights = ((1160, 642), (1388, 547), (1428, 651), (1558, 712))
    for i, (x, y) in enumerate(lights):
        opacity = 80 + 10*round(3*math.sin(5*t+i)+math.cos(t*9+i))
        _place(screen, _haze((124, 121), (255, 167 if win else 81, 32), opacity), x, y)
    for i in range(13):
        age = (t/5 + i/13) % 1
        x, y = (1140, 203) if win else (1390, 540)
        drift = (65 if win else -90)*age + 20*math.sin(i+t)
        puff = _haze((145, 110), (247, 215, 191) if win else (27, 38, 53),
                     round((1-age)*8)*7)
        _place(screen, puff, x+drift, y-age*(225 if win else 340))
    for i in range(74):
        speed = 1 + (i%7)*.15
        x = 806 + (i*397 + t*(15 if win else -53)*speed) % (WIDTH-806)
        y = (i*641 + t*(-27 if win else 68)*speed) % HEIGHT
        alpha = 90 + round(3*math.sin(i+t*2))*25
        color = (255, 203, 86) if win else (192, 219, 244)
        _place(screen, _haze((10, 12), color, alpha), x+9*math.sin(i+t), y)


def _number(value):
    return f"{int(value):,}".replace(",", " ")


def draw_end_screen(screen, win, wave_number, max_waves, tavern_hp, max_tavern_hp,
                    sources, total_damage, *, reward=None, wave_in_progress=False,
                    endless=False, client=False):
    _scene(screen, win, pygame.time.get_ticks()/1000)
    frame = get_sprite("menu-frame.png", (780, 922))
    cx = 455
    _place(screen, frame or _panel(780, 922), cx, 540)
    accent = (255, 214, 125) if win else (255, 139, 110)
    _label(screen, "ПОБЕДА" if win else "ПОРАЖЕНИЕ", 56, (cx, 210), accent)
    subtitle = "Таверна выстояла. Сколь!" if win else f"Таверна пала на волне {wave_number}"
    _label(screen, subtitle, 24, (cx, 270), IVORY)
    completed = max(0, wave_number-int(wave_in_progress))
    waves = str(completed) if endless else f"{completed} / {max_waves}"
    for i, (label, value) in enumerate((("Волн пройдено", waves),
                                         ("HP таверны", f"{tavern_hp} / {max_tavern_hp}"),
                                         ("Общий урон", _number(total_damage)))):
        x = cx + (i-1)*205
        _label(screen, label, 19, (x, 344), GOLD)
        _label(screen, value, 28, (x, 383), IVORY, 192)
    for y in (307, 427, 701):
        pygame.draw.line(screen, (122, 91, 56), (165, y), (745, y))
        pygame.draw.polygon(screen, GOLD, [(cx-7,y),(cx,y-5),(cx+7,y),(cx,y+5)])
    _label(screen, "Лучшие башни по урону", 25, (cx, 466), GOLD)
    if not sources:
        _label(screen, "Нет данных по башням" if total_damage else "Урона не нанесено",
               22, (cx, 579))
    for i, (name, damage, color) in enumerate(sources[:3]):
        y = 505+i*60
        size = 22
        while size > 14 and get_font(size, bold=True).size(name)[0] > 380:
            size -= 1
        screen.blit(get_font(size, bold=True).render(name, True, IVORY), (172,y))
        number = get_font(21, bold=True).render(_number(damage), True, IVORY)
        screen.blit(number, number.get_rect(topright=(738,y)))
        pygame.draw.rect(screen, (47, 55, 62), (172,y+31,566,8), border_radius=4)
        width = round(566*min(1, damage/max(1, sources[0][1])))
        pygame.draw.rect(screen, color, (172,y+31,width,8), border_radius=4)
    if reward is not None:
        _place(screen, _icon("coin", 56), cx-146, 761)
        _label(screen, f"Серебро   +{_number(reward)}", 30, (cx+40, 761), GOLD)
    else:
        _label(screen, "Итоги сетевой игры" if client else "Забег завершён", 23, (cx, 761), GOLD)
    hovered = -1
    for i, button in enumerate(get_end_buttons()):
        rect = button["rect"]
        hot = rect.collidepoint(pygame.mouse.get_pos())
        if hot:
            hovered = i
        screen.blit(pygame.transform.smoothscale(_art(i+1, hot), rect.size), rect)
        _label(screen, button["text"], 23, rect.center)
    return hovered
