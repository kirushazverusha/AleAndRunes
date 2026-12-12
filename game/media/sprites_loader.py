# ============================================================
#  SPRITES_LOADER.PY — загрузка спрайтов из assets/images
#  get_sprite(name, size)      — спрайт по имени файла;
#  get_rune_sprite(rune, size) — спрайт руны по её названию
#                                (русский ключ из RUNE_STATS).
#  Если файла нет — возвращается None: рисующий код рисует
#  старый кружок, игра не падает на недорисованных спрайтах.
# ============================================================

import os
from functools import lru_cache
import pygame
from game.core.config import IMAGES_DIR as SPRITES_DIR

_cache = {}

from game.towers.towers_setup import RUNES_CONFIG

# Мост «название руны → имя файла» собирается автоматически из RUNES_CONFIG
RUNE_SPRITE_FILES = {k: v["sprite"] for k, v in RUNES_CONFIG.items() if "sprite" in v}

def get_sprite(name, size=None):
    """PNG из assets/images с кешем. Нет файла — вернёт None."""
    key = (name, tuple(size) if size else None)
    if key in _cache:
        return _cache[key]

    path = os.path.join(SPRITES_DIR, name)
    if not os.path.exists(path):
        return None
    try:
        img = pygame.image.load(path)
        # convert_alpha требует созданного окна. Пока окно не создано
        # (консольный тест, ранний импорт) — отдаём «сырую» поверхность,
        # она всё равно отрисуется, а конверсия пройдёт позже в игре.
        if pygame.display.get_surface() is not None:
            img = img.convert_alpha()
    except Exception:
        return None


    if size:
        # scale, а не smoothscale: пиксель-арт при растяжении
        # должен остаться резким, а не размытым
        img = pygame.transform.scale(img, size)

    _cache[key] = img
    return img


def get_rune_sprite(rune_name, size=None):
    """Спрайт руны по названию из RUNE_STATS.

    Вернёт None, если руны нет в словаре или файла нет —
    тогда рисующий код рисует старый кружок (фолбэк).
    """
    fname = RUNE_SPRITE_FILES.get(rune_name)
    if not fname:
        return None
    return get_sprite(fname, size)

# Авторские PNG из Canva. Они используются первыми; старые процедурные
# спрайты остаются безопасным фолбэком для отсутствующих файлов.
ENEMY_ASSET_FILES = {
    "wolf": "wolf-v2.png",
    "draugr": "draugr-v2.png",
    "troll": "troll-v2.png",
    "seer": "seer.png",
    "hel": "hel.png",
    "dragon": "dragon-v2.png",
    "jotun": "jotun.png",
}

ENEMY_SHEET_FILES = {
    "skeleton": "skeleton-sheet.png",
    "wolf": "wolf-sheet-v2.png",
    "draugr": "draugr-sheet-v2.png",
    "troll": "troll-sheet-v2.png",
    "seer": "seer-sheet-v2.png",
    "hel": "hel-sheet-v2.png",
    "dragon": "dragon-sheet-v2.png",
    "jotun": "jotun-sheet-v2.png",
}

ENEMY_SHEET_COLUMNS = {"draugr": 4}
ENEMY_SHEET_FACING = {"skeleton": 1}  # Новый скелет нарисован вправо.

# В общих атласах одна строка на существо, четыре фазы шага.
# У третьего листа нестандартные границы волка и морского великана.
WALK_ROWS = {
    "berserker": (1, 0), "aptergang": (1, 1), "haugbui": (1, 2), "einherjar": (1, 3),
    "warg": (2, 0), "fossegrim": (2, 1), "nix": (2, 2), "lindworm": (2, 3),
    "valkyrie": (3, 0), "fenrir_spawn": (3, 1), "aegir": (3, 2),
}


def _walk_frame(kind, size, animation, frame, facing):
    number, row = WALK_ROWS[kind]
    sheet = get_sprite(f"enemy-walk-{number}.png")
    if sheet is None:
        return None
    edges = (0, 312, 622, 936, 1254) if number != 3 else (0, 314, 576, 931, 1254)
    if kind == "aegir" and animation == "death":
        row = 3
    elif animation != "walk":
        frame = 1
    col = int(frame) % 4
    w, h = sheet.get_size()
    x = col*w//4
    y = edges[row]*h//1254
    tile = sheet.subsurface((x, y, (col+1)*w//4-x, edges[row+1]*h//1254-y))
    bounds = tile.get_bounding_rect(min_alpha=130)
    if not bounds:
        return None
    # Одинаковый масштаб для всех фаз, нижний край закреплён на земле.
    scale = min(size[0] / (w/4), size[1] / (h * .265)) * .9
    image = pygame.transform.smoothscale(tile.subsurface(bounds),
                                        (max(1, round(bounds.w*scale)), max(1, round(bounds.h*scale))))
    if facing == 1:
        image = pygame.transform.flip(image, True, False)
    result = pygame.Surface(size, pygame.SRCALPHA)
    result.blit(image, image.get_rect(midbottom=(size[0]//2, round(size[1]*.92))))
    return result


@lru_cache(maxsize=32)
def _aligned_enemy_sheet(sheet, columns):
    """Выравнивает размеры атласа под сетку без накопления ошибки нарезки."""
    width, height = sheet.get_size()
    aligned_size = (width - width % columns, height - height % 4)
    if aligned_size == sheet.get_size():
        return sheet
    return pygame.transform.scale(sheet, aligned_size)


@lru_cache(maxsize=32)
def _enemy_sheet_bounds(sheet, columns):
    cell_w, cell_h = sheet.get_width() // columns, sheet.get_height() // 4
    bounds = pygame.Rect(0, 0, 0, 0)
    for row in range(4):
        for col in range(columns):
            cell = sheet.subsurface((col * cell_w, row * cell_h, cell_w, cell_h))
            frame_bounds = cell.get_bounding_rect(min_alpha=1)
            if frame_bounds.width and frame_bounds.height:
                bounds = bounds.union(frame_bounds) if bounds.width else frame_bounds
    return bounds.inflate(4, 4).clip(pygame.Rect(0, 0, cell_w, cell_h))

def _draw_asset_enemy(kind, size, animation="idle", frame=0, facing=-1):
    """Берёт кадр из sprite-sheet или одиночного PNG (поддерживает автопоиск по ключу)."""
    target = size or (32, 32)
    if kind in WALK_ROWS:
        sprite = _walk_frame(kind, target, animation, frame, facing)
        if sprite is not None:
            return sprite
    sheet_name = ENEMY_SHEET_FILES.get(kind) or f"{kind}-sheet-v2.png"
    sheet = get_sprite(sheet_name)
    if sheet is None:
        sheet = get_sprite(f"{kind}-sheet.png")
    if sheet is not None:
        columns = ENEMY_SHEET_COLUMNS.get(kind, 4)
        sheet = _aligned_enemy_sheet(sheet, columns)
        cell_w = max(1, sheet.get_width() // columns)
        cell_h = max(1, sheet.get_height() // 4)
        rows = {"idle": 0, "walk": 1, "hit": 2, "death": 3}
        row = rows.get(animation, 0)
        col = int(frame) % columns
        base = sheet.subsurface(
            (col * cell_w, row * cell_h, cell_w, cell_h)
        ).copy()
        bounds = _enemy_sheet_bounds(sheet, columns)
        if bounds.width and bounds.height:
            base = base.subsurface(bounds).copy()

        fit = min(target[0] * 0.9 / max(1, base.get_width()),
                  target[1] * 0.9 / max(1, base.get_height()))
        fitted = pygame.transform.scale(
            base,
            (max(1, int(base.get_width() * fit)),
             max(1, int(base.get_height() * fit))),
        )
        framed = pygame.Surface(target, pygame.SRCALPHA)
        framed.blit(fitted, fitted.get_rect(center=(target[0] // 2, target[1] // 2)))
        base = framed
        if facing != ENEMY_SHEET_FACING.get(kind, -1):
            base = pygame.transform.flip(base, True, False)
        return base

    base = None
    for cand in (ENEMY_ASSET_FILES.get(kind), f"{kind}-v2.png", f"{kind}.png"):
        if cand:
            base = get_sprite(cand, target)
            if base is not None:
                break
    if base is None:
        return None

    surface = pygame.Surface(target, pygame.SRCALPHA)
    dx = 0
    dy = 0
    if animation == "walk":
        dy = -1 if frame % 2 else 1
    elif animation == "hit":
        tint = pygame.Surface(target, pygame.SRCALPHA)
        tint.fill((255, 58, 38, 90))
        surface.blit(base, (0, 0))
        surface.blit(tint, (0, 0), special_flags=pygame.BLEND_RGBA_ADD)
        return surface
    elif animation == "death":
        angle = -8 * min(2, int(frame))
        rotated = pygame.transform.rotate(base, angle)
        surface.blit(rotated, rotated.get_rect(center=(target[0] // 2, target[1] // 2)))
        return surface

    surface.blit(base, (dx, dy))
    return surface


def _scale_pixel_art(surface, size):
    """Масштабирует маленький спрайт без сглаживания."""
    return pygame.transform.scale(surface, size) if size else surface


def _draw_enemy_pixel_art(kind, size, animation="idle", frame=0):
    """Процедурные силуэты врагов в общей пиксельной стилистике."""
    surface = pygame.Surface((32, 32), pygame.SRCALPHA)
    pygame.draw.ellipse(surface, (8, 10, 18, 130), (5, 25, 22, 5))

    if kind == "wolf":
        fur, dark = (74, 91, 116, 255), (31, 42, 62, 255)
        pygame.draw.polygon(surface, dark, [(4, 17), (8, 11), (16, 10), (23, 14), (28, 17), (22, 23), (10, 23)])
        pygame.draw.polygon(surface, fur, [(7, 14), (13, 11), (22, 14), (25, 18), (19, 22), (9, 21)])
        pygame.draw.polygon(surface, dark, [(19, 11), (22, 6), (25, 13), (28, 15), (22, 17)])
        pygame.draw.polygon(surface, dark, [(10, 12), (9, 6), (14, 11), (15, 15)])
        pygame.draw.polygon(surface, (137, 159, 181, 255), [(22, 16), (30, 18), (22, 20)])
        pygame.draw.rect(surface, (197, 229, 255, 255), (22, 15, 2, 2))
        pygame.draw.rect(surface, dark, (10, 21, 3, 6))
        pygame.draw.rect(surface, dark, (19, 21, 3, 6))
        pygame.draw.line(surface, dark, (7, 14), (2, 10), 2)
        pygame.draw.rect(surface, (28, 31, 45, 255), (27, 18, 3, 2))
        pygame.draw.rect(surface, (175, 199, 222, 255), (11, 16, 2, 1))
        pygame.draw.rect(surface, (175, 199, 222, 255), (16, 18, 2, 1))
        pygame.draw.line(surface, (102, 122, 145, 255), (12, 12), (16, 15), 1)

    elif kind == "draugr":
        bone, shadow, rust = (128, 145, 151, 255), (58, 72, 81, 255), (119, 49, 48, 255)
        pygame.draw.rect(surface, shadow, (9, 12, 14, 13))
        pygame.draw.polygon(surface, bone, [(10, 10), (12, 6), (21, 6), (24, 11), (22, 16), (11, 16)])
        pygame.draw.rect(surface, (39, 49, 59, 255), (12, 10, 3, 3))
        pygame.draw.rect(surface, (39, 49, 59, 255), (19, 10, 3, 3))
        pygame.draw.rect(surface, rust, (15, 17, 3, 5))
        pygame.draw.rect(surface, bone, (6, 14, 4, 10))
        pygame.draw.rect(surface, bone, (23, 14, 4, 10))
        leg_shift = 1 if animation == "walk" and frame == 1 else 0
        pygame.draw.rect(surface, shadow, (11 + leg_shift, 24, 4, 4))
        pygame.draw.rect(surface, shadow, (19 - leg_shift, 24, 4, 4))
        pygame.draw.line(surface, (186, 202, 202, 255), (10, 6), (22, 6), 2)
        pygame.draw.line(surface, (176, 191, 194, 255), (12, 18), (21, 18), 1)
        pygame.draw.line(surface, (176, 191, 194, 255), (13, 20), (20, 20), 1)
        pygame.draw.rect(surface, (83, 46, 45, 255), (9, 22, 14, 2))
        pygame.draw.line(surface, (35, 44, 53, 255), (24, 17), (28, 25), 1)
        if animation == "walk":
            pygame.draw.line(surface, (176, 191, 194, 255),
                             (7, 16 + leg_shift), (5, 23 - leg_shift), 2)
        elif animation == "hit":
            pygame.draw.line(surface, (255, 108, 78, 255), (8, 8), (24, 24), 2)
            pygame.draw.rect(surface, (255, 225, 160, 255), (12, 10, 3, 2))
        elif animation == "death":
            pygame.draw.line(surface, (112, 42, 48, 255), (5, 7), (27, 26), 2)
            pygame.draw.line(surface, (112, 42, 48, 255), (26, 7), (7, 25), 1)
            pygame.draw.rect(surface, (55, 39, 45, 255), (9, 25, 14, 2))

    elif kind == "troll":
        skin, dark, stone = (82, 125, 79, 255), (39, 66, 52, 255), (118, 130, 116, 255)
        pygame.draw.rect(surface, dark, (8, 12, 16, 14))
        pygame.draw.polygon(surface, skin, [(9, 13), (12, 8), (21, 8), (25, 13), (24, 23), (8, 23)])
        pygame.draw.rect(surface, stone, (11, 12, 4, 5))
        pygame.draw.rect(surface, stone, (20, 17, 4, 5))
        pygame.draw.rect(surface, dark, (10, 23, 5, 6))
        pygame.draw.rect(surface, dark, (19, 23, 5, 6))
        pygame.draw.rect(surface, skin, (4, 14, 5, 11))
        pygame.draw.rect(surface, skin, (24, 14, 5, 11))
        pygame.draw.rect(surface, (216, 227, 181, 255), (13, 10, 2, 3))
        pygame.draw.rect(surface, (216, 227, 181, 255), (19, 10, 2, 3))
        pygame.draw.polygon(surface, (91, 63, 39, 255), [(26, 19), (29, 17), (31, 19), (29, 21), (31, 27), (28, 28)])
        pygame.draw.line(surface, (48, 82, 57, 255), (13, 15), (16, 20), 1)
        pygame.draw.line(surface, (48, 82, 57, 255), (21, 14), (18, 18), 1)
        pygame.draw.rect(surface, (111, 76, 43, 255), (9, 22, 15, 2))
        pygame.draw.rect(surface, (181, 126, 67, 255), (28, 20, 2, 2))

    elif kind == "seer":
        pygame.draw.polygon(surface, (31, 22, 51, 255), [(8, 27), (11, 11), (16, 7), (22, 11), (25, 27)])
        pygame.draw.polygon(surface, (84, 49, 128, 255), [(10, 26), (12, 13), (20, 13), (23, 26)])
        pygame.draw.polygon(surface, (48, 29, 75, 255), [(9, 13), (16, 5), (24, 13), (20, 17), (12, 17)])
        pygame.draw.rect(surface, (221, 175, 255, 255), (15, 12, 3, 2))
        pygame.draw.rect(surface, (147, 91, 214, 255), (13, 22, 2, 4))
        pygame.draw.rect(surface, (147, 91, 214, 255), (20, 22, 2, 4))
        pygame.draw.circle(surface, (178, 98, 255, 100), (16, 28), 5, 1)
        pygame.draw.line(surface, (185, 140, 230, 255), (25, 10), (27, 28), 1)
        pygame.draw.rect(surface, (221, 175, 255, 255), (26, 8, 2, 2))
        pygame.draw.line(surface, (119, 70, 177, 255), (13, 19), (20, 19), 1)

    elif kind == "hel":
        pygame.draw.polygon(surface, (45, 28, 65, 255), [(5, 27), (7, 10), (12, 5), (20, 5), (26, 11), (27, 27)])
        pygame.draw.polygon(surface, (183, 190, 185, 255), [(8, 12), (12, 7), (16, 8), (16, 25), (9, 27)])
        pygame.draw.polygon(surface, (133, 65, 174, 255), [(16, 8), (21, 8), (25, 13), (25, 27), (16, 25)])
        pygame.draw.rect(surface, (28, 22, 37, 255), (11, 12, 5, 5))
        pygame.draw.rect(surface, (255, 224, 120, 255), (12, 13, 2, 2))
        pygame.draw.rect(surface, (76, 35, 91, 255), (17, 13, 5, 4))
        pygame.draw.polygon(surface, (205, 164, 232, 255), [(10, 5), (13, 1), (16, 5), (19, 1), (22, 6)])
        pygame.draw.circle(surface, (176, 76, 230, 120), (16, 16), 14, 1)
        pygame.draw.line(surface, (224, 232, 220, 255), (10, 18), (14, 23), 1)
        pygame.draw.line(surface, (98, 42, 128, 255), (18, 18), (22, 24), 1)
        pygame.draw.rect(surface, (255, 224, 120, 255), (20, 16, 2, 1))

    elif kind == "dragon":
        pygame.draw.polygon(surface, (67, 25, 38, 255), [(4, 20), (10, 12), (16, 13), (21, 8), (27, 10), (24, 16), (30, 20), (23, 23), (12, 24)])
        pygame.draw.polygon(surface, (142, 49, 54, 255), [(8, 19), (12, 14), (20, 13), (24, 17), (21, 21), (12, 22)])
        pygame.draw.polygon(surface, (67, 25, 38, 255), [(13, 14), (7, 5), (15, 10), (18, 14)])
        pygame.draw.polygon(surface, (67, 25, 38, 255), [(18, 13), (24, 5), (24, 14), (21, 17)])
        pygame.draw.rect(surface, (224, 144, 67, 255), (24, 14, 2, 2))
        pygame.draw.rect(surface, (67, 25, 38, 255), (12, 21, 3, 6))
        pygame.draw.rect(surface, (67, 25, 38, 255), (20, 21, 3, 6))
        pygame.draw.line(surface, (205, 100, 79, 255), (13, 16), (20, 18), 1)
        pygame.draw.line(surface, (205, 100, 79, 255), (15, 19), (21, 20), 1)
        pygame.draw.line(surface, (121, 38, 50, 255), (8, 12), (12, 14), 1)

    elif kind in ("small_rat", "big_rat"):
        is_big = (kind == "big_rat")
        fur = (115, 92, 85, 255) if is_big else (155, 138, 130, 255)
        dark = (68, 52, 48, 255) if is_big else (98, 84, 78, 255)
        # Хвост
        pygame.draw.line(surface, (195, 135, 140, 255), (9, 21), (2, 16), 2 if is_big else 1)
        # Тело и голова
        body_rect = (8, 13, 17, 11) if is_big else (11, 16, 12, 8)
        pygame.draw.ellipse(surface, dark, body_rect)
        pygame.draw.ellipse(surface, fur, (body_rect[0] + 1, body_rect[1] + 1, body_rect[2] - 2, body_rect[3] - 3))
        # Ухо и красный глаз
        ear_pos = (20, 13) if is_big else (19, 16)
        pygame.draw.circle(surface, (185, 125, 130, 255), ear_pos, 3 if is_big else 2)
        eye_pos = (22, 17) if is_big else (20, 19)
        pygame.draw.rect(surface, (240, 60, 60, 255), (eye_pos[0], eye_pos[1], 2, 2))
        if is_big:
            # Шрам на спине у большой крысы
            pygame.draw.line(surface, (210, 110, 110, 255), (13, 15), (17, 19), 1)

    elif kind == "berserker":
        skin = (195, 142, 114, 255)
        beard = (165, 62, 42, 255)
        steel = (175, 185, 195, 255)
        # Могучий торс и штаны
        pygame.draw.rect(surface, (62, 46, 42, 255), (10, 19, 12, 8))
        pygame.draw.polygon(surface, skin, [(9, 10), (23, 10), (21, 20), (11, 20)])
        # Рыжая борода и шлем
        pygame.draw.polygon(surface, beard, [(12, 11), (20, 11), (18, 18), (14, 18)])
        pygame.draw.arc(surface, steel, (11, 5, 10, 8), 0, 3.14, 3)
        # Два топора в руках
        pygame.draw.line(surface, (110, 75, 45, 255), (6, 8), (8, 22), 2)
        pygame.draw.polygon(surface, steel, [(3, 8), (9, 6), (9, 12)])
        pygame.draw.line(surface, (110, 75, 45, 255), (25, 8), (23, 22), 2)
        pygame.draw.polygon(surface, steel, [(28, 8), (22, 6), (22, 12)])

    elif kind == "aptergang":
        # Зеленоватый мертвец в ядовитых испарениях
        rot, dark = (98, 138, 92, 255), (48, 72, 46, 255)
        pygame.draw.rect(surface, dark, (10, 12, 12, 13))
        pygame.draw.polygon(surface, rot, [(10, 11), (13, 6), (20, 6), (22, 12), (20, 17), (11, 17)])
        pygame.draw.rect(surface, (180, 245, 110, 255), (13, 10, 2, 2))
        pygame.draw.rect(surface, (180, 245, 110, 255), (18, 10, 2, 2))
        # Ядовитые капли/споры вокруг
        pygame.draw.circle(surface, (130, 220, 90, 200), (7, 13), 2)
        pygame.draw.circle(surface, (130, 220, 90, 200), (25, 16), 2)

    elif kind == "haugbui":
        # Древний курганный страж с массивным бронзовым щитом
        armor, gold = (85, 92, 105, 255), (215, 175, 75, 255)
        pygame.draw.rect(surface, armor, (10, 8, 13, 18))
        pygame.draw.rect(surface, gold, (12, 6, 9, 4))
        # Большой круглый щит спереди
        pygame.draw.circle(surface, (125, 95, 50, 255), (19, 17), 8)
        pygame.draw.circle(surface, gold, (19, 17), 8, 2)
        pygame.draw.circle(surface, gold, (19, 17), 2)

    elif kind == "einherjar":
        # Воин Валгаллы в крылатом шлеме с копьём
        mail, wing = (155, 168, 185, 255), (235, 240, 250, 255)
        pygame.draw.rect(surface, (70, 82, 105, 255), (10, 12, 12, 13))
        pygame.draw.circle(surface, mail, (16, 9), 5)
        # Крылья на шлеме
        pygame.draw.polygon(surface, wing, [(11, 9), (6, 4), (11, 6)])
        pygame.draw.polygon(surface, wing, [(21, 9), (26, 4), (21, 6)])
        # Копьё
        pygame.draw.line(surface, (130, 95, 60, 255), (24, 5), (24, 26), 2)
        pygame.draw.polygon(surface, wing, [(24, 2), (22, 6), (26, 6)])

    elif kind == "warg":
        # Крупный чёрно-бурый зверь с оскалом и шипами на спине
        fur, dark = (68, 56, 52, 255), (32, 26, 25, 255)
        pygame.draw.polygon(surface, dark, [(3, 18), (8, 10), (18, 9), (25, 13), (29, 17), (22, 23), (9, 23)])
        pygame.draw.polygon(surface, fur, [(6, 15), (13, 11), (22, 13), (26, 17), (19, 21), (9, 21)])
        # Шипы на загривке
        pygame.draw.polygon(surface, (140, 130, 125, 255), [(11, 10), (13, 6), (15, 10)])
        pygame.draw.polygon(surface, (140, 130, 125, 255), [(16, 10), (18, 6), (20, 10)])
        # Красный глаз и клыки
        pygame.draw.rect(surface, (240, 70, 60, 255), (22, 14, 2, 2))
        pygame.draw.rect(surface, (235, 235, 235, 255), (25, 18, 2, 2))

    elif kind == "fossegrim":
        # Речной дух в голубом плаще со скрипкой/арфой
        cloak, water = (55, 135, 165, 255), (140, 225, 245, 255)
        pygame.draw.polygon(surface, cloak, [(9, 26), (11, 11), (16, 7), (21, 11), (23, 26)])
        pygame.draw.circle(surface, (215, 195, 175, 255), (16, 9), 4)
        # Золотистая арфа в руках
        pygame.draw.polygon(surface, (235, 195, 85, 255), [(18, 13), (24, 11), (22, 20), (18, 19)], 2)
        pygame.draw.line(surface, water, (8, 26), (24, 26), 1)

    elif kind == "nix":
        # Тёмно-синий водяной чародей с короной из водорослей и посохом
        robe, glow = (35, 70, 115, 255), (90, 215, 255, 255)
        pygame.draw.polygon(surface, robe, [(7, 27), (10, 10), (16, 6), (22, 10), (25, 27)])
        pygame.draw.circle(surface, (125, 175, 195, 255), (16, 9), 4)
        # Корона и водяной посох
        pygame.draw.line(surface, (70, 165, 110, 255), (12, 5), (20, 5), 2)
        pygame.draw.line(surface, (80, 130, 175, 255), (25, 7), (25, 27), 2)
        pygame.draw.circle(surface, glow, (25, 6), 3)

    elif kind == "aegir":
        # Могучий морской великан в коралловой короне с трезубцем
        deep, armor, gold = (24, 68, 105, 255), (52, 128, 175, 255), (235, 195, 85, 255)
        pygame.draw.polygon(surface, deep, [(5, 27), (8, 9), (16, 5), (24, 9), (27, 27)])
        pygame.draw.polygon(surface, armor, [(9, 25), (11, 11), (21, 11), (23, 25)])
        pygame.draw.circle(surface, (130, 185, 210, 255), (16, 8), 5)
        # Корона морского владыки и трезубец
        pygame.draw.polygon(surface, gold, [(11, 5), (13, 1), (16, 4), (19, 1), (21, 5)])
        pygame.draw.line(surface, gold, (27, 5), (27, 27), 2)
        pygame.draw.line(surface, gold, (24, 7), (30, 7), 2)
        pygame.draw.line(surface, gold, (24, 3), (24, 7), 1)
        pygame.draw.line(surface, gold, (30, 3), (30, 7), 1)


    elif kind == "lindworm":
        # Могучий бескрылый дракон-змей с гребнем и чешуёй
        scales, belly, crest = (65, 115, 88, 255), (145, 175, 120, 255), (210, 95, 65, 255)
        # Извивающееся тело и хвост
        pygame.draw.polygon(surface, scales, [
            (2, 22), (7, 16), (14, 14), (20, 9), (27, 10), (29, 15),
            (23, 18), (21, 23), (11, 24), (5, 25)
        ])
        pygame.draw.polygon(surface, belly, [(11, 20), (19, 17), (22, 21), (13, 22)])
        # Огненный гребень на спине
        pygame.draw.polygon(surface, crest, [(11, 14), (13, 10), (15, 13), (17, 8), (19, 11)])
        # Лапы и жёлтый глаз
        pygame.draw.rect(surface, scales, (13, 22, 3, 5))
        pygame.draw.rect(surface, scales, (20, 21, 3, 5))
        pygame.draw.rect(surface, (255, 215, 70, 255), (24, 12, 2, 2))

    else:
        from game.core.config import ENEMY_TYPES
        base_col = ENEMY_TYPES.get(kind, {}).get("color", (170, 90, 110))
        r, g, b = base_col[0], base_col[1], base_col[2]
        dark_col = (max(0, r - 55), max(0, g - 55), max(0, b - 55), 255)
        light_col = (min(255, r + 45), min(255, g + 45), min(255, b + 45), 255)
        # Универсальный пиксельный силуэт воина для новых монстров без отдельного арта
        pygame.draw.polygon(surface, dark_col, [(9, 25), (11, 10), (16, 6), (21, 10), (23, 25)])
        pygame.draw.polygon(surface, (r, g, b, 255), [(11, 24), (12, 11), (16, 8), (20, 11), (21, 24)])
        pygame.draw.rect(surface, light_col, (13, 10, 2, 2))
        pygame.draw.rect(surface, light_col, (17, 10, 2, 2))
    if kind != "draugr":
        if animation == "walk":
            step = 1 if frame else -1
            if kind == "wolf":
                pygame.draw.line(surface, (182, 205, 225, 220),
                                 (7, 26 + step), (2, 27 - step), 1)
                pygame.draw.line(surface, (182, 205, 225, 220),
                                 (22, 26 - step), (29, 27 + step), 1)
            elif kind == "troll":
                pygame.draw.rect(surface, (46, 74, 57, 255), (10 + step, 27, 4, 2))
                pygame.draw.rect(surface, (46, 74, 57, 255), (18 - step, 27, 4, 2))
            elif kind == "seer":
                pygame.draw.line(surface, (189, 134, 245, 220),
                                 (11, 25 + step), (8, 29 - step), 1)
                pygame.draw.line(surface, (189, 134, 245, 220),
                                 (21, 25 - step), (24, 29 + step), 1)
            elif kind == "hel":
                pygame.draw.line(surface, (224, 172, 245, 220),
                                 (10, 25 + step), (7, 29 - step), 1)
                pygame.draw.line(surface, (224, 172, 245, 220),
                                 (22, 25 - step), (25, 29 + step), 1)
            elif kind == "dragon":
                pygame.draw.line(surface, (197, 90, 77, 255),
                                 (8, 12 + step), (4, 7 - step), 1)
                pygame.draw.line(surface, (197, 90, 77, 255),
                                 (22, 12 - step), (27, 7 + step), 1)
        elif animation == "hit":
            hit_color = {
                "wolf": (255, 182, 120, 255),
                "troll": (255, 205, 116, 255),
                "seer": (242, 171, 255, 255),
                "hel": (255, 232, 150, 255),
                "dragon": (255, 130, 80, 255),
            }.get(kind, (255, 180, 120, 255))
            pygame.draw.line(surface, hit_color, (7, 7), (25, 25), 2)
            pygame.draw.circle(surface, (255, 248, 210, 255), (16, 16), 3, 1)
        elif animation == "death":
            pygame.draw.line(surface, (126, 40, 52, 255), (5, 6), (27, 26), 2)
            pygame.draw.line(surface, (126, 40, 52, 255), (26, 7), (6, 25), 1)

    return _scale_pixel_art(surface, size)


def _draw_tower_pixel_art(kind, size, level=1):
    """Пиксельный силуэт башни: форма подсказывает её тип ещё до атаки."""
    level = max(1, min(5, int(level)))
    surface = pygame.Surface((32, 32), pygame.SRCALPHA)
    pygame.draw.ellipse(surface, (8, 10, 18, 150), (4, 26, 24, 4))
    pygame.draw.rect(surface, (45, 37, 45, 255), (6, 22, 20, 6))
    pygame.draw.rect(surface, (104, 83, 75, 255), (8, 25, 16, 3))

    if kind == "uruz":
        pygame.draw.polygon(surface, (104, 43, 42, 255), [(10, 23), (11, 10), (16, 5), (21, 10), (22, 23)])
        pygame.draw.polygon(surface, (224, 75, 65, 255), [(13, 20), (13, 11), (16, 8), (19, 11), (19, 20)])
        pygame.draw.line(surface, (255, 170, 100, 255), (13, 16), (19, 16), 1)
        pygame.draw.line(surface, (255, 170, 100, 255), (16, 12), (16, 20), 1)
        pygame.draw.rect(surface, (255, 220, 130, 255), (15, 7, 2, 2))
    elif kind == "isa":
        pygame.draw.polygon(surface, (37, 77, 120, 255), [(8, 23), (12, 9), (16, 3), (20, 9), (24, 23)])
        pygame.draw.polygon(surface, (115, 205, 255, 255), [(12, 21), (15, 8), (16, 5), (18, 10), (20, 21)])
        pygame.draw.line(surface, (225, 250, 255, 255), (16, 5), (16, 20), 1)
        pygame.draw.rect(surface, (145, 230, 255, 255), (10, 14, 2, 2))
        pygame.draw.rect(surface, (145, 230, 255, 255), (20, 12, 2, 2))
    elif kind == "eihwaz":
        pygame.draw.rect(surface, (48, 80, 52, 255), (10, 9, 12, 16))
        pygame.draw.polygon(surface, (95, 155, 83, 255), [(12, 8), (16, 4), (20, 8), (19, 22), (13, 22)])
        pygame.draw.line(surface, (187, 230, 112, 255), (16, 7), (16, 21), 2)
        pygame.draw.line(surface, (187, 230, 112, 255), (12, 17), (20, 13), 1)
        pygame.draw.rect(surface, (46, 99, 52, 255), (7, 20, 5, 3))
        pygame.draw.rect(surface, (46, 99, 52, 255), (20, 20, 5, 3))
    elif kind == "sowilo":
        pygame.draw.rect(surface, (102, 74, 30, 255), (12, 14, 8, 10))
        pygame.draw.polygon(surface, (255, 197, 54, 255), [(16, 3), (19, 10), (26, 11), (20, 15), (22, 22), (16, 17), (10, 22), (12, 15), (6, 11), (13, 10)])
        pygame.draw.rect(surface, (255, 245, 160, 255), (15, 9, 3, 10))
        pygame.draw.rect(surface, (255, 245, 160, 255), (11, 13, 11, 2))
    elif kind == "algiz":
        pygame.draw.rect(surface, (61, 35, 91, 255), (11, 10, 21, 14))
        pygame.draw.polygon(surface, (174, 89, 226, 255), [(16, 5), (16, 23), (9, 13), (11, 11), (16, 16), (21, 11), (23, 13)])
        pygame.draw.rect(surface, (238, 191, 255, 255), (15, 8, 2, 4))
        pygame.draw.circle(surface, (112, 54, 170, 255), (16, 17), 3, 1)
    elif kind in ("stonebreaker", "ice_hammer"):
        accent = (220, 150, 90, 255) if kind == "stonebreaker" else (150, 200, 255, 255)
        pygame.draw.rect(surface, (82, 73, 71, 255), (8, 10, 16, 14))
        pygame.draw.polygon(surface, accent, [(10, 11), (16, 5), (22, 11), (20, 20), (12, 20)])
        pygame.draw.rect(surface, (54, 43, 43, 255), (20, 7, 3, 15))
        pygame.draw.rect(surface, accent, (21, 5, 8, 5))
        pygame.draw.line(surface, (255, 230, 170, 255), (13, 12), (19, 18), 1)
    elif kind == "fenrir_hunt":
        pygame.draw.polygon(surface, (91, 38, 51, 255), [(8, 23), (10, 11), (16, 6), (22, 11), (24, 23)])
        pygame.draw.polygon(surface, (220, 120, 120, 255), [(12, 20), (13, 12), (16, 9), (19, 12), (20, 20)])
        pygame.draw.polygon(surface, (245, 188, 130, 255), [(16, 8), (18, 12), (22, 13), (18, 15), (16, 20), (14, 15), (10, 13), (14, 12)])
        pygame.draw.rect(surface, (255, 225, 180, 255), (19, 10, 2, 2))
    elif kind == "rune_mark":
        pygame.draw.polygon(surface, (60, 39, 78, 255), [(8, 24), (10, 10), (16, 5), (22, 10), (24, 24)])
        pygame.draw.polygon(surface, (190, 110, 230, 255), [(16, 8), (19, 14), (23, 16), (18, 18), (16, 24), (14, 18), (9, 16), (14, 14)])
        pygame.draw.circle(surface, (255, 210, 255, 255), (16, 16), 3, 1)
        pygame.draw.rect(surface, (255, 210, 255, 255), (15, 15, 2, 2))
    elif kind == "mjoelnir":
        pygame.draw.rect(surface, (91, 67, 45, 255), (10, 11, 12, 14))
        pygame.draw.rect(surface, (255, 201, 72, 255), (13, 7, 6, 8))
        pygame.draw.rect(surface, (255, 244, 157, 255), (19, 9, 8, 4))
        pygame.draw.line(surface, (255, 244, 157, 255), (16, 15), (16, 23), 2)
    elif kind == "fimbulwinter":
        pygame.draw.polygon(surface, (45, 80, 125, 255), [(7, 24), (11, 7), (16, 2), (21, 7), (25, 24)])
        pygame.draw.polygon(surface, (150, 225, 255, 255), [(12, 22), (16, 6), (20, 22)])
        pygame.draw.line(surface, (240, 255, 255, 255), (16, 5), (16, 21), 2)
        pygame.draw.circle(surface, (100, 190, 255, 255), (8, 13), 2)
        pygame.draw.circle(surface, (100, 190, 255, 255), (24, 13), 2)
    elif kind == "jormungandr":
        pygame.draw.circle(surface, (52, 98, 56, 255), (16, 16), 10, 4)
        pygame.draw.circle(surface, (125, 225, 105, 255), (16, 16), 6, 2)
        pygame.draw.circle(surface, (225, 255, 160, 255), (16, 12), 2)
        pygame.draw.rect(surface, (45, 83, 49, 255), (13, 21, 6, 5))
    elif kind == "gridrvel":
        pygame.draw.rect(surface, (63, 38, 90, 255), (9, 9, 14, 16))
        pygame.draw.polygon(surface, (194, 110, 242, 255), [(16, 3), (20, 11), (27, 16), (20, 20), (16, 28), (12, 20), (5, 16), (12, 11)])
        pygame.draw.circle(surface, (255, 224, 255, 255), (16, 16), 4)
    elif kind == "plasma":
        pygame.draw.polygon(surface, (92, 40, 100, 255), [(8, 24), (11, 9), (16, 4), (21, 9), (24, 24)])
        pygame.draw.circle(surface, (255, 105, 225, 255), (16, 15), 7)
        pygame.draw.circle(surface, (255, 229, 255, 255), (16, 15), 3)
        pygame.draw.line(surface, (255, 170, 240, 255), (8, 11), (24, 20), 1)
    elif kind == "squall":
        pygame.draw.rect(surface, (91, 79, 45, 255), (11, 11, 10, 14))
        pygame.draw.polygon(surface, (246, 245, 148, 255), [(4, 17), (13, 13), (8, 8), (16, 12), (24, 8), (19, 15), (28, 17), (19, 19), (24, 26), (16, 21), (8, 26), (13, 19)])
        pygame.draw.circle(surface, (255, 255, 220, 255), (16, 16), 3)
    elif kind == "fire_shield":
        pygame.draw.rect(surface, (98, 56, 38, 255), (10, 9, 12, 16))
        pygame.draw.circle(surface, (255, 111, 44, 255), (16, 14), 8, 3)
        pygame.draw.polygon(surface, (255, 226, 99, 255), [(16, 4), (20, 15), (16, 25), (12, 15)])
        pygame.draw.circle(surface, (255, 245, 170, 255), (16, 14), 3)
    elif kind == "gungnir":
        pygame.draw.rect(surface, (74, 62, 48, 255), (11, 12, 10, 13))
        pygame.draw.line(surface, (215, 175, 95, 255), (16, 2), (16, 25), 2)
        pygame.draw.polygon(surface, (255, 235, 140, 255), [(16, 1), (12, 9), (16, 7), (20, 9)])
        pygame.draw.circle(surface, (255, 245, 190, 255), (16, 14), 3)
    elif kind == "svartalf_twilight":
        pygame.draw.polygon(surface, (58, 42, 76, 255), [(9, 24), (11, 9), (16, 4), (21, 9), (23, 24)])
        pygame.draw.circle(surface, (150, 95, 205, 255), (16, 14), 6)
        pygame.draw.circle(surface, (120, 225, 120, 255), (16, 14), 2)
    elif kind == "nidhogg_eye":
        pygame.draw.polygon(surface, (42, 82, 74, 255), [(8, 24), (11, 8), (16, 4), (21, 8), (24, 24)])
        pygame.draw.ellipse(surface, (95, 230, 185, 255), (10, 11, 12, 7))
        pygame.draw.rect(surface, (20, 35, 35, 255), (15, 11, 2, 7))
    elif kind == "ragnarok":
        pygame.draw.polygon(surface, (95, 32, 48, 255), [(7, 25), (10, 8), (16, 2), (22, 8), (25, 25)])
        pygame.draw.circle(surface, (255, 90, 115, 255), (16, 14), 8)
        pygame.draw.circle(surface, (255, 230, 130, 255), (16, 14), 4)
        pygame.draw.line(surface, (140, 220, 255, 255), (8, 9), (24, 19), 2)
    else:
        pygame.draw.polygon(surface, (90, 75, 100, 255), [(9, 24), (11, 10), (16, 5), (21, 10), (23, 24)])
        pygame.draw.circle(surface, (220, 190, 120, 255), (16, 15), 4)

    tier_color = (205, 178, 107, 255)
    for index in range(level - 1):
        px = 9 + index * 5
        pygame.draw.rect(surface, tier_color, (px, 27, 3, 2))
    if level >= 2:
        pygame.draw.rect(surface, tier_color, (5, 20, 3, 4))
        pygame.draw.rect(surface, tier_color, (24, 20, 3, 4))
    if level >= 3:
        pygame.draw.circle(surface, tier_color, (16, 4), 2, 1)
    if level >= 4:
        pygame.draw.line(surface, (242, 220, 145, 255), (6, 7), (10, 11), 1)
        pygame.draw.line(surface, (242, 220, 145, 255), (22, 11), (26, 7), 1)
    if level >= 5:
        pygame.draw.circle(surface, (255, 241, 166, 255), (5, 10), 2)
        pygame.draw.circle(surface, (255, 241, 166, 255), (27, 10), 2)

    return _scale_pixel_art(surface, size)


# Атласы 1774×887. Границы проходят по прозрачным промежуткам между
# рисунками, крайняя колонка шире остальных из-за крыльев и ветвей.
_LEVEL_SHEETS = {
    "uruz": ("levels-uruz-isa.png", 0),
    "isa": ("levels-uruz-isa.png", 1),
    "eihwaz": ("levels-eihwaz-sowilo.png", 0),
    "sowilo": ("levels-eihwaz-sowilo.png", 1),
    "algiz": ("levels-algiz-thurisaz.png", 0),
    "thurisaz": ("levels-algiz-thurisaz.png", 1),
}


def _level_frame(kind, level):
    filename, row = _LEVEL_SHEETS[kind]
    sheet = get_sprite(filename)
    if sheet is None or sheet.get_size() != (1774, 887):
        return None
    columns = (0, 350, 680, 1026, 1382, 1774)
    rows = (0, 439, 887)
    x, y = columns[level-1], rows[row]
    frame = sheet.subsurface((x, y, columns[level]-x, rows[row+1]-y))
    bounds = frame.get_bounding_rect(min_alpha=48)
    if not bounds:
        return None
    return frame.subsurface(bounds)


def get_tower_sprite(tower_key, size=None, level=1):
    """Возвращает уникальную башню для руны или рецепта."""
    key_text = (tower_key or "").lower()
    kinds = {
        "stonebreaker": "stonebreaker", "ice_hammer": "ice_hammer",
        "fenrir_hunt": "fenrir_hunt", "rune_mark": "rune_mark",
        "mjoelnir": "mjoelnir", "squall": "squall",
        "fimbulwinter": "fimbulwinter", "jormungandr": "jormungandr",
        "gridrvel": "gridrvel", "plasma": "plasma",
        "fire_shield": "fire_shield",
        "gungnir": "gungnir", "svartalf_twilight": "svartalf_twilight",
        "nidhogg_eye": "nidhogg_eye", "ragnarok": "ragnarok",
    }

    rune_kind = next(
        (v["kind"] for name, v in RUNES_CONFIG.items() if name.lower() == key_text and "kind" in v),
        None,
    )
    kind = rune_kind or kinds.get(key_text, key_text if key_text in _LEVEL_SHEETS else "recipe")
    level = int(level)
    if kind in _LEVEL_SHEETS:
        level = max(1, min(5, level))
    cache_key = ("tower", kind, level, tuple(size) if size else None)
    if cache_key not in _cache:
        if kind in _LEVEL_SHEETS:
            frame = _level_frame(kind, level)
            if frame is not None:
                w, h = frame.get_size()
                tw, th = size or (56, 56)
                scale = min(tw / w, th / h)
                dims = (max(1, round(w * scale)), max(1, round(h * scale)))
                _cache[cache_key] = pygame.transform.smoothscale(frame, dims)
                return _cache[cache_key]
        # Резервные ресурсы старой версии и отдельные башни рецептов.
        atlas = get_sprite("rune-towers-atlas.png")
        atlas_kinds = ("uruz", "isa", "eihwaz", "sowilo", "algiz")
        if atlas is not None and kind in atlas_kinds:
            cell_width = atlas.get_width() // len(atlas_kinds)
            frame = atlas.subsurface((atlas_kinds.index(kind) * cell_width, 0,
                                      cell_width, atlas.get_height()))
            source = frame
        else:
            source = get_sprite(f"tower-{kind}.png")
        if source is not None:
            bounds = source.get_bounding_rect(min_alpha=40)
            if bounds.width and bounds.height:
                target = size or (56, 56)
                scale = min(target[0] / bounds.width, target[1] / bounds.height)
                _cache[cache_key] = pygame.transform.scale(
                    source.subsurface(bounds),
                    (max(1, round(bounds.width * scale)),
                     max(1, round(bounds.height * scale))),
                )
            else:
                source = None
        if source is None:
            _cache[cache_key] = _draw_tower_pixel_art(kind, size or (56, 56), level)
    return _cache[cache_key]


def get_enemy_sprite(etype, size=None, animation="idle", frame=0, facing=-1):
    """Спрайт врага по типу (русское или латинское имя из ENEMY_TYPES).

    Нет файла или типа — None: рисующий код рисует старый кружок (фолбэк).
    """
    e = (etype or "").lower()
    kind = None
    if "seer" in e or "провидец" in e:
        kind = "seer"
    elif "skeleton" in e or "скелет" in e:
        kind = "skeleton"
    elif "hel" in e or "хель" in e:
        kind = "hel"
    elif "wolf" in e or "волк" in e:
        kind = "wolf"
    elif "draugr" in e or "драугр" in e:
        kind = "draugr"
    elif "troll" in e or "тролль" in e:
        kind = "troll"
    elif "dragon" in e or "дракон" in e:
        kind = "dragon"
    elif "jotun" in e or "йотун" in e:
        kind = "jotun"
    elif "big_rat" in e or "большая крыса" in e:
        kind = "big_rat"
    elif "small_rat" in e or "rat" in e or "крыса" in e:
        kind = "small_rat"
    elif "berserker" in e or "берсерк" in e:
        kind = "berserker"
    elif "aptergang" in e or "аптерганг" in e:
        kind = "aptergang"
    elif "haugbui" in e or "хёгбуй" in e:
        kind = "haugbui"
    elif "einherjar" in e or "эйнхерий" in e:
        kind = "einherjar"
    elif "warg" in e or "варг" in e:
        kind = "warg"
    elif "fossegrim" in e or "фоссегрим" in e:
        kind = "fossegrim"
    elif "nix" in e or "никс" in e:
        kind = "nix"
    elif "lindworm" in e or "линдворм" in e:
        kind = "lindworm"
    elif e:
        kind = e.strip()

    if kind:
        asset_key = ("asset_enemy", kind, animation, int(frame),
                     int(facing), tuple(size) if size else None)
        if asset_key not in _cache:
            _cache[asset_key] = _draw_asset_enemy(
                kind, size or (32, 32), animation, frame, facing
            )
        if _cache[asset_key] is not None:
            return _cache[asset_key]

        key = ("procedural_enemy", kind, animation,
               frame, tuple(size) if size else None)
        if key not in _cache:
            _cache[key] = _draw_enemy_pixel_art(
                kind, size or (32, 32), animation, frame
            )
        return _cache[key]

    return None
