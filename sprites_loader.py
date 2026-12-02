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

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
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
