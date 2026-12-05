# ============================================================
#  SPRITES_LOADER.PY — загрузка спрайтов из assets/images
#  get_sprite(name, size)      — спрайт по имени файла;
#  get_rune_sprite(rune, size) — спрайт руны по её названию
#                                (русский ключ из RUNE_STATS).
#  Если файла нет — возвращается None: рисующий код рисует
#  старый кружок, игра не падает на недорисованных спрайтах.
# ============================================================

import os
import pygame

# Корень проекта (на уровень выше папки game/),
# чтобы assets/ находился и при запуске из любой папки
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SPRITES_DIR = os.path.join(BASE_DIR, "assets", "images")
_cache = {}

# Мост «название руны → имя файла».
# Ключи — ровно как в RUNE_STATS (русские).
RUNE_SPRITE_FILES = {
    "Совело": "sovelo.png",
    "Уруз":   "uruz.png",
    "Иса":    "isa.png",
    "Эйваз":  "eihwaz.png",
    "Альгиз": "algiz.png",
}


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


# ============================================================
#  СПРАЙТЫ ВРАГОВ
#  Раньше эта логика дублировалась в enemies.py и main.py —
#  теперь единственная точка правды здесь.
# ============================================================
ENEMY_SPRITE_FILES = {
    "волк": "wolf.png",   "wolf": "wolf.png",
    "босс": "boss.png",   "boss": "boss.png",
    "драугр": "draugr.png", "draugr": "draugr.png",
    "тролль": "troll.png",  "troll": "troll.png",
    "дракон": "dragon.png", "dragon": "dragon.png",
}


def get_enemy_sprite(etype, size=None):
    """Спрайт врага по типу (русское или латинское имя из ENEMY_TYPES).

    Нет файла или типа — None: рисующий код рисует старый кружок (фолбэк).
    """
    e = (etype or "").lower()
    if "seer" in e or "провидец" in e:
        key = ("generated_seer", tuple(size) if size else None)
        if key not in _cache:
            target_size = size or (16, 16)
            surface = pygame.Surface(target_size, pygame.SRCALPHA)
            px = max(1, target_size[0] // 16)

            def block(x, y, w, h, color):
                pygame.draw.rect(surface, color,
                                 (x * px, y * px, w * px, h * px))

            # Пиксельный силуэт в той же ограниченной палитре, что и враги.
            block(4, 1, 8, 2, (55, 35, 85, 255))
            block(2, 3, 12, 9, (75, 45, 115, 255))
            block(3, 4, 10, 8, (110, 65, 155, 255))
            block(4, 6, 8, 4, (35, 25, 55, 255))
            block(5, 7, 2, 1, (220, 180, 255, 255))
            block(9, 7, 2, 1, (220, 180, 255, 255))
            block(4, 11, 3, 2, (55, 35, 85, 255))
            block(9, 11, 3, 2, (55, 35, 85, 255))
            _cache[key] = surface
        return _cache[key]
    fname = ENEMY_SPRITE_FILES.get(e)
    if not fname:  # мягкий поиск: "босс Хель", "jotun dragon" и т. п.
        if any(w in e for w in ("boss", "босс", "hel", "хель")):
            fname = "boss.png"
        elif any(w in e for w in ("wolf", "волк")):
            fname = "wolf.png"
        elif any(w in e for w in ("draugr", "драугр")):
            fname = "draugr.png"
        elif any(w in e for w in ("troll", "тролль")):
            fname = "troll.png"
        elif any(w in e for w in ("dragon", "дракон")):
            fname = "dragon.png"
    if not fname:
        return None
    return get_sprite(fname, size)
