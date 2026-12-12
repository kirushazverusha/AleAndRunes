"""Движение и эффекты рисованных существ. Не меняют координаты боя."""

import math
from functools import lru_cache

import pygame

from game.core.config import CELL, FIELD_X, FIELD_Y, SPAWN_X, SPAWN_Y
from game.media.sprites_loader import WALK_ROWS


BOSS_COLORS = {"aegir": (78, 223, 212), "dragon": (255, 115, 59), "hel": (195, 141, 255)}
_HEAVY = {"troll", "jotun", "haugbui", "lindworm", "aegir"}
_BEASTS = {"wolf", "warg", "fenrir_spawn", "lindworm"}
ANIMATED = set(WALK_ROWS) | {"draugr", "skeleton", "wolf", "troll", "jotun", "dragon", "seer", "hel"}


@lru_cache(maxsize=256)
def _bounds(sprite):
    return sprite.get_bounding_rect(min_alpha=96)


def _entry(screen, x, y, color, size):
    distance = math.hypot(x - (FIELD_X + SPAWN_X*CELL + CELL//2),
                          y - (FIELD_Y + SPAWN_Y*CELL + CELL//2))
    t = distance / (CELL * 1.6)
    if t >= 1:
        return
    r = round(size * (.36 + .34*t))
    layer = pygame.Surface((2*r+8, r+12), pygame.SRCALPHA)
    alpha = round(220*(1-t))
    pygame.draw.ellipse(layer, (*color, alpha//4), (4, 6, 2*r, r))
    pygame.draw.ellipse(layer, (*color, alpha), (4, 6, 2*r, r), 2)
    for i in range(12):
        a = i*math.tau/12 + t*2
        px = r + 4 + round(r*math.cos(a))
        py = r//2 + 6 + round(r*.5*math.sin(a))
        pygame.draw.polygon(layer, (255, 226, 161, alpha),
                            [(px-3, py), (px, py-5), (px+3, py), (px, py+5)])
    screen.blit(layer, layer.get_rect(center=(x, y)))


def _death(screen, enemy, sprite, rect, kind, frame):
    ticks = getattr(enemy, "death_timer", 0) or (24 - 6*frame)
    t = min(1, max(0, 1 - ticks/24))
    spirit = kind in ("nix", "fossegrim", "aptergang", "seer", "hel", "fenrir_spawn")
    color = BOSS_COLORS.get(kind, (126, 222, 219) if spirit else (233, 190, 122))
    # У Эгира и исходных атласов есть собственный ряд гибели.
    if kind in WALK_ROWS and kind != "aegir":
        angle = 0 if spirit else enemy.facing * (12 if kind in _BEASTS else 84) * t
        image = pygame.transform.rotate(sprite, angle)
        foot = rect.top + round(sprite.get_height()*.89)
        rect = image.get_rect(center=rect.center)
        rect.y = foot - image.get_bounding_rect(min_alpha=96).bottom
    else:
        image = sprite.copy()
    image.set_alpha(round(255*min(1, (1-t)*1.8)))
    screen.blit(image, rect)
    for i in range(12):
        a = i*2.4
        dx = math.cos(a)*t*sprite.get_width()*.48
        dy = math.sin(a)*t*22 + (t*28 if kind in _HEAVY else -t*(14+i*2))
        size = round(2*math.sin(math.pi*t))
        if size:
            pygame.draw.circle(screen, color, (round(enemy.x+dx), round(enemy.y+dy)), size)


def _statuses(screen, enemy, x, foot, head, now):
    phase = now / 450
    if max(enemy.slow_timer, enemy.projectile_slow_timer, enemy.aura_slow_timer) > 0:
        for i in range(5):
            px = x + (i-2)*8
            h = 6 + round(3*math.sin(i*3 + phase))
            pygame.draw.polygon(screen, (85, 173, 221), [(px-4, foot), (px, foot-h), (px+3, foot)])
            pygame.draw.line(screen, (199, 242, 255), (px, foot-h), (px-2, foot-2))
    if enemy.poison_timer > 0:
        for i in range(4):
            age = (phase*.42 + i*.25) % 1
            px = x + (-1 if i%2 else 1)*round(20+5*math.sin(phase+i))
            py = foot - round((foot-head)*age*.78)
            pygame.draw.circle(screen, (126, 216, 105), (px, py), 2+i%2, 1)
            pygame.draw.circle(screen, (213, 250, 142), (px-1, py-1), 1)
    if enemy.stun_timer > 0:
        for i in range(3):
            a = phase*2 + i*math.tau/3
            px, py = x+round(17*math.cos(a)), head+round(4*math.sin(a))
            pygame.draw.polygon(screen, (255, 219, 108),
                                [(px-4, py), (px, py-4), (px+4, py), (px, py+4)])


def draw_creature(screen, enemy, sprite, size, now, shadow):
    """Возвращает точку спрайта и стабильные границы для полоски здоровья."""
    kind, animation = enemy.type_key, enemy.animation_state
    x, y = round(enemy.x), round(enemy.y)
    if kind in BOSS_COLORS:
        # В верхнем ряду крупный силуэт иначе уходит под HUD.
        y = max(y, FIELD_Y + _bounds(sprite).height - round(size*.39) + 3)
    foot = y + round(size*.39)
    head = foot - round(size*(.66 if kind in _BEASTS else .9))
    facing = enemy.facing
    frame = int(enemy.animation_frame) % 4
    phase = getattr(enemy, "walk_timer", frame*8) * math.tau/32
    lift = 0
    if animation == "walk" and enemy.stun_timer <= 0:
        if kind in _HEAVY:
            landing = (phase % math.pi) / math.pi
            if landing < .5:
                for i in range(6):
                    dx = (1 if i%2 else -1)*(10 + landing*(35+i*6))
                    dy = -math.sin(landing*math.tau)*(3+i)
                    pygame.draw.circle(screen, (138, 126, 101),
                                       (round(x+dx), round(foot+dy)), round(2-3*landing))
        elif kind == "valkyrie":
            lift = 8 + round(3*math.sin(phase))
            head -= 10
        elif kind in _BEASTS:
            lift = round(4*math.sin(phase)**2)
        elif kind not in WALK_ROWS:
            lift = round(2*math.sin(phase)**2)
    if animation == "hit":
        x -= facing * (2 if kind in _HEAVY else 5) * (1, 1, .6, .2)[frame]
        x = round(x)
    if kind in BOSS_COLORS and animation != "death":
        _entry(screen, x, foot, BOSS_COLORS[kind], size)
    ground = shadow(round(size*.77), round(size*.18))
    screen.blit(ground, ground.get_rect(center=(round(enemy.x), foot)))
    rect = sprite.get_rect(center=(x, y))
    if animation != "death":
        rect.y = foot - _bounds(sprite).bottom - lift
    if animation == "death":
        _death(screen, enemy, sprite, rect, kind, frame)
        return None
    screen.blit(sprite, rect)
    _statuses(screen, enemy, x, foot, head, now)
    bar_y = head - 11
    if kind in BOSS_COLORS and bar_y < FIELD_Y + 34:
        bar_y = foot + 39
    return x, rect.centery, bar_y, round(size*.68)
