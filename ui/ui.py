# ============================================================
#  UI.PY — интерфейс игры Ale & Runes
# ============================================================

import math
from functools import lru_cache
import random
import pygame
from ui.patron_fx import draw_odin_range

from game.core.config import (
    WIDTH, HEIGHT,
    FIELD_W, FIELD_H, FIELD_X, FIELD_Y,
    FIELD_AREA_W, FIELD_AREA_H,
    HUD_TOP,
    SIDEBAR_X,
    HAND_X, HAND_Y, HAND_W, HAND_H,
    UI_X, UI_Y, UI_W, UI_HEIGHT,
    STATS_X, STATS_Y, STATS_W, STATS_H,
    DEBUG_X, DEBUG_Y, DEBUG_W, DEBUG_H,
    GRID_COLS, GRID_ROWS, CELL,
    COLOR_BG,
    COLOR_HUD_BG, COLOR_UI_BG, COLOR_STATS_BG, COLOR_TEXT, COLOR_TEXT_DIM,
    COLOR_BTN_BG, COLOR_BTN_HOVER, COLOR_BTN_BORDER, COLOR_BTN_TEXT,
    COLOR_BTN_START, COLOR_BTN_START_HOVER, COLOR_BTN_DISABLED,
    COLOR_CARD_BG, COLOR_CARD_BORDER, COLOR_CARD_HOVER, COLOR_OVERLAY,
    COLOR_HIGHLIGHT, COLOR_SPEED, COLOR_ERROR, COLOR_GRID,
    CHECKPOINTS,
    TAVERN_X, TAVERN_Y, SPAWN_X, SPAWN_Y,
    get_font,
)
from game.towers.towers_setup import (
    RUNE_COLORS, RECIPES, RUNE_STATS, RUNE_EFFECTS, RUNE_COMBAT_PROPS,
    SCHOOL_LABELS, MODE_LABELS,
    get_effect_ui_pair, get_effect_description, get_effect_short_name,
)
from game.media.sprites_loader import get_rune_sprite, get_sprite, get_tower_sprite
from game.core.game_rules import TARGET_MODES

# Шрифты
font_small = None
font_mid = None
font_big = None
font_huge = None
font_card = None
font_btn = None
font_lvl = None
_field_texture = None
_field_texture_size = None
_field_grid = None
_field_grid_size = None
_field_torches = ()


def _draw_skeleton(surface, cx, cy, scale=1):
    bone = (128, 139, 139, 165)
    bone_light = (181, 190, 185, 125)
    shade = (34, 43, 54, 220)
    pygame.draw.ellipse(surface, shade,
                        (cx - 9 * scale, cy - 5 * scale,
                         18 * scale, 7 * scale))
    pygame.draw.circle(surface, shade, (cx + 2 * scale, cy - 8 * scale), 7 * scale)
    pygame.draw.circle(surface, bone, (cx, cy - 10 * scale), 6 * scale)
    pygame.draw.arc(surface, bone_light,
                    (cx - 5 * scale, cy - 15 * scale,
                     10 * scale, 10 * scale), 0.3, 2.8, max(1, scale))
    pygame.draw.circle(surface, (28, 38, 49, 255),
                       (cx - 2 * scale, cy - 11 * scale), max(1, scale))
    pygame.draw.circle(surface, (28, 38, 49, 255),
                       (cx + 2 * scale, cy - 11 * scale), max(1, scale))
    pygame.draw.line(surface, bone, (cx, cy - 4 * scale),
                     (cx, cy + 10 * scale), max(1, scale + 1))
    pygame.draw.line(surface, bone, (cx - 8 * scale, cy - 1 * scale),
                     (cx + 8 * scale, cy + 3 * scale), max(1, scale))
    for offset in (-5, 0, 5):
        pygame.draw.line(surface, bone,
                         (cx, cy + offset * scale),
                         (cx + 8 * scale, cy + (offset + 5) * scale),
                         max(1, scale))
    pygame.draw.line(surface, bone, (cx, cy + 9 * scale),
                     (cx - 8 * scale, cy + 16 * scale), max(1, scale + 1))
    pygame.draw.line(surface, bone, (cx, cy + 9 * scale),
                     (cx + 8 * scale, cy + 16 * scale), max(1, scale + 1))
    pygame.draw.line(surface, bone_light, (cx - 2 * scale, cy - 3 * scale),
                     (cx - 2 * scale, cy + 8 * scale), 1)


def _draw_shield(surface, cx, cy, scale=1, color=(119, 57, 48, 255)):
    pygame.draw.ellipse(surface, (18, 24, 35, 235),
                        (cx - 12 * scale, cy - 14 * scale,
                         24 * scale, 28 * scale))
    pygame.draw.ellipse(surface, (52, 48, 51, 230),
                        (cx - 11 * scale, cy - 13 * scale,
                         22 * scale, 26 * scale))
    pygame.draw.ellipse(surface, color,
                        (cx - 10 * scale, cy - 12 * scale,
                         20 * scale, 24 * scale))
    pygame.draw.arc(surface, (171, 151, 112, 190),
                    (cx - 9 * scale, cy - 11 * scale,
                     18 * scale, 22 * scale), 0.5, 2.8, max(1, scale + 1))
    pygame.draw.ellipse(surface, (166, 145, 105, 170),
                        (cx - 8 * scale, cy - 10 * scale,
                         16 * scale, 20 * scale), max(1, scale))
    pygame.draw.line(surface, (196, 170, 116, 170),
                     (cx, cy - 9 * scale), (cx, cy + 9 * scale), max(1, scale))
    pygame.draw.line(surface, (196, 170, 116, 170),
                     (cx - 7 * scale, cy), (cx + 7 * scale, cy), max(1, scale))
    pygame.draw.circle(surface, (213, 182, 119, 210),
                       (cx, cy), max(2, 2 * scale))
    pygame.draw.line(surface, (42, 48, 55, 190),
                     (cx - 5 * scale, cy - 3 * scale),
                     (cx + 3 * scale, cy + 5 * scale), max(1, scale))


def _draw_broken_drakkar(surface, x, y, flip=1):
    wood_shadow = (28, 29, 36, 235)
    wood_dark = (53, 43, 43, 245)
    wood = (91, 67, 57, 235)
    wood_light = (134, 97, 70, 185)
    ice = (170, 193, 198, 125)
    points = [(x, y + 18), (x + 25, y + 11), (x + 72, y + 12),
              (x + 104, y + 21), (x + 82, y + 31), (x + 24, y + 30)]
    pygame.draw.ellipse(surface, (13, 19, 29, 150), (x - 5, y + 23, 112, 17))
    pygame.draw.polygon(surface, wood_shadow, points)
    pygame.draw.polygon(surface, wood, [(x + 7, y + 19), (x + 27, y + 15),
                                        (x + 79, y + 16), (x + 96, y + 22),
                                        (x + 77, y + 27), (x + 25, y + 26)])
    for plank in range(4):
        pygame.draw.line(surface, wood_light,
                         (x + 22 + plank * 17, y + 17),
                         (x + 28 + plank * 16, y + 26), 2)
    pygame.draw.line(surface, (190, 145, 100, 145),
                     (x + 18, y + 18), (x + 77, y + 17), 2)
    pygame.draw.line(surface, wood_shadow, (x + 24, y + 27),
                     (x + 78, y + 28), 3)
    pygame.draw.line(surface, wood_dark, (x + 55, y + 17),
                     (x + 45 + 10 * flip, y - 25), 4)
    pygame.draw.line(surface, wood, (x + 45 + 10 * flip, y - 25),
                     (x + 73, y - 3), 3)
    pygame.draw.line(surface, wood_light, (x + 45 + 10 * flip, y - 25),
                     (x + 74, y - 18), 2)
    pygame.draw.line(surface, wood_dark, (x + 12, y + 10),
                     (x + 34, y - 7), 3)
    pygame.draw.line(surface, wood_light, (x + 34, y - 7),
                     (x + 45, y + 2), 2)
    pygame.draw.polygon(surface, ice, [(x + 11, y + 17), (x + 29, y + 14),
                                       (x + 37, y + 16), (x + 26, y + 19)])
    pygame.draw.polygon(surface, ice, [(x + 72, y + 13), (x + 91, y + 18),
                                       (x + 82, y + 20)])
    pygame.draw.circle(surface, (188, 151, 105, 180), (x + 31, y + 21), 2)
    pygame.draw.circle(surface, (188, 151, 105, 180), (x + 72, y + 20), 2)


def _draw_torch(surface, cx, cy):
    pygame.draw.ellipse(surface, (12, 18, 29, 200), (cx - 10, cy + 18, 20, 7))
    pygame.draw.rect(surface, (61, 48, 42, 255), (cx - 3, cy - 2, 6, 25))
    pygame.draw.rect(surface, (121, 76, 48, 235), (cx - 6, cy - 5, 12, 6))
    pygame.draw.polygon(surface, (210, 82, 35, 210),
                        [(cx, cy - 22), (cx + 7, cy - 8), (cx, cy - 3),
                         (cx - 7, cy - 8)])
    pygame.draw.polygon(surface, (246, 183, 77, 235),
                        [(cx, cy - 18), (cx + 3, cy - 9), (cx, cy - 6),
                         (cx - 3, cy - 9)])


def _build_field_texture():
    """Статичная основа северного поля: каменные плиты, иней и рунические следы."""
    texture = pygame.Surface((FIELD_W, FIELD_H), pygame.SRCALPHA)
    rng = random.Random(1907)

    for y in range(FIELD_H):
        ratio = y / max(1, FIELD_H - 1)
        color = (
            int(18 + 13 * ratio),
            int(27 + 17 * ratio),
            int(43 + 22 * ratio),
            255,
        )
        pygame.draw.line(texture, color, (0, y), (FIELD_W, y))

    for gy in range(GRID_ROWS):
        for gx in range(GRID_COLS):
            x = gx * CELL
            y = gy * CELL
            tile_color = rng.choice([
                (39, 51, 70, 255),
                (42, 55, 74, 255),
                (35, 48, 67, 255),
                (46, 58, 76, 255),
            ])
            inset = 2
            rect = (x + inset, y + inset, CELL - inset * 2, CELL - inset * 2)
            pygame.draw.rect(texture, tile_color, rect)
            pygame.draw.rect(texture, (17, 25, 39, 210), rect, 2)
            pygame.draw.line(texture, (84, 99, 119, 70),
                             (x + 7, y + 8), (x + CELL - 9, y + 8), 1)

            # Ледяные пятна: неравномерные, чтобы поле не выглядело как таблица.
            if rng.random() < 0.62:
                for _ in range(rng.randint(1, 3)):
                    px = x + rng.randint(8, CELL - 18)
                    py = y + rng.randint(13, CELL - 14)
                    pygame.draw.line(texture, (157, 188, 205, 95),
                                     (px, py), (px + rng.randint(5, 14), py + 2), 2)
            if rng.random() < 0.38:
                px = x + rng.randint(10, CELL - 20)
                py = y + rng.randint(14, CELL - 20)
                pygame.draw.polygon(texture, (190, 211, 221, 80), [
                    (px, py), (px + 9, py - 2), (px + 15, py + 4),
                    (px + 6, py + 8),
                ])

            # Трещины в камне.
            if rng.random() < 0.42:
                px = x + rng.randint(8, CELL - 12)
                py = y + rng.randint(12, CELL - 16)
                points = [(px, py)]
                for _ in range(rng.randint(2, 4)):
                    px += rng.randint(-7, 8)
                    py += rng.randint(4, 10)
                    points.append((px, py))
                pygame.draw.lines(texture, (12, 21, 34, 180), False, points, 2)

            # Редкие рунические насечки на плитах.
            if (gx * 17 + gy * 11) % 31 == 0:
                cx = x + CELL // 2
                cy = y + CELL // 2
                rune = (103, 151, 170, 105)
                pygame.draw.line(texture, rune, (cx - 9, cy + 10), (cx, cy - 11), 2)
                pygame.draw.line(texture, rune, (cx, cy - 11), (cx + 9, cy + 10), 2)
                pygame.draw.line(texture, rune, (cx - 5, cy), (cx + 5, cy), 1)

    # Декоративные остатки старого сражения: они не участвуют в коллизиях.
    _draw_broken_drakkar(texture, 118, FIELD_H - 134, flip=1)
    _draw_broken_drakkar(texture, FIELD_W - 250, 126, flip=-1)
    _draw_skeleton(texture, 5 * CELL + 28, 8 * CELL + 38, scale=1)
    _draw_skeleton(texture, 14 * CELL + 43, 4 * CELL + 39, scale=1)
    _draw_shield(texture, 1 * CELL + 25, 10 * CELL + 39, scale=1,
                 color=(76, 57, 55, 235))
    _draw_shield(texture, 17 * CELL + 42, 2 * CELL + 37, scale=1,
                 color=(56, 75, 88, 235))
    for torch_gx, torch_gy in _field_torches:
        _draw_torch(texture, torch_gx * CELL + CELL // 2,
                    torch_gy * CELL + CELL // 2)

    # Тонкие швы между плитами остаются частью кэшируемой текстуры.
    for i in range(GRID_COLS + 1):
        x = i * CELL
        pygame.draw.line(texture, (121, 145, 164, 52), (x, 0), (x, FIELD_H), 1)
    for i in range(GRID_ROWS + 1):
        y = i * CELL
        pygame.draw.line(texture, (121, 145, 164, 52), (0, y), (FIELD_W, y), 1)

    # Холодная рамка поля и затемнение углов.
    pygame.draw.rect(texture, (112, 145, 164, 100), (3, 3, FIELD_W - 6, FIELD_H - 6), 2)
    vignette = pygame.Surface((FIELD_W, FIELD_H), pygame.SRCALPHA)
    pygame.draw.rect(vignette, (4, 9, 20, 85), (0, 0, FIELD_W, 34))
    pygame.draw.rect(vignette, (4, 9, 20, 65), (0, FIELD_H - 50, FIELD_W, 50))
    pygame.draw.rect(vignette, (4, 9, 20, 50), (0, 0, 34, FIELD_H))
    pygame.draw.rect(vignette, (4, 9, 20, 50), (FIELD_W - 34, 0, 34, FIELD_H))
    texture.blit(vignette, (0, 0))
    return texture


def init_ui():
    """Инициализирует шрифты."""
    global font_small, font_mid, font_big, font_huge, font_card, font_btn, font_lvl
    font_small = get_font(13)
    font_mid = get_font(16)
    font_big = get_font(24)
    font_huge = get_font(36, bold=True)
    font_card = get_font(18)
    font_btn = get_font(14, bold=True)
    font_lvl = get_font(16, bold=True)


# ============================================================
#  ВЕРХНИЙ HUD
# ============================================================
def get_hud_buttons():
    """Кнопки верхнего HUD: меню слева, игровые — группой у сайдбара."""
    btn_h = 26
    btn_y = (HUD_TOP - btn_h) // 2
    start_x = SIDEBAR_X - 240          # группа Старт/x1/⚙ над полем, у сайдбара
    return [
        {"rect": pygame.Rect(10, btn_y, 80, btn_h), "text": "Меню", "action": "menu"},
        {"rect": pygame.Rect(100, btn_y, 100, btn_h), "text": "Рецепты", "action": "recipes"},
        {"rect": pygame.Rect(210, btn_y, 85, btn_h), "text": "Дебаг", "action": "debug_menu"},
        {"rect": pygame.Rect(start_x, btn_y, 90, btn_h), "text": "Старт", "action": "start"},
        {"rect": pygame.Rect(start_x + 100, btn_y, 60, btn_h), "text": "x1", "action": "speed"},
        {"rect": pygame.Rect(start_x + 170, btn_y, 60, btn_h), "text": "⚙", "action": "settings"},
    ]


def get_debug_dropdown_items():
    """Пункты выпадающего меню кнопки 'Дебаг' в верхнем HUD."""
    x, y = 210, HUD_TOP + 2
    w, h, gap = 250, 34, 3
    return [
        {"rect": pygame.Rect(x, y, w, h), "text": "Поставить башню  [D]", "action": "toggle_towers"},
        {"rect": pygame.Rect(x, y + (h + gap), w, h), "text": "Открыть карты  [C]", "action": "toggle_cards"},
        {"rect": pygame.Rect(x, y + (h + gap) * 2, w, h), "text": "Создать волну", "action": "build_wave"},
    ]


def draw_debug_dropdown(screen, state):
    """Рисует выпадающее меню под кнопкой 'Дебаг'."""
    items = get_debug_dropdown_items()
    mx, my = pygame.mouse.get_pos()

    bg_rect = pygame.Rect(
        items[0]["rect"].x - 4,
        items[0]["rect"].y - 4,
        items[0]["rect"].w + 8,
        items[-1]["rect"].bottom - items[0]["rect"].top + 8,
    )
    pygame.draw.rect(screen, COLOR_HUD_BG, bg_rect, border_radius=6)
    pygame.draw.rect(screen, COLOR_HIGHLIGHT, bg_rect, 2, border_radius=6)

    for item in items:
        r = item["rect"]
        is_active = (
            (item["action"] == "toggle_towers" and state.debug_open)
            or (item["action"] == "toggle_cards" and state.game_mode == "card")
            or (item["action"] == "build_wave" and bool(state.debug_override_wave))
        )
        is_hover = r.collidepoint((mx, my))
        bg = COLOR_BTN_HOVER if is_hover else ((55, 85, 65) if is_active else COLOR_BTN_BG)
        pygame.draw.rect(screen, bg, r, border_radius=5)
        pygame.draw.rect(screen, COLOR_HIGHLIGHT if is_active else COLOR_BTN_BORDER, r, 1, border_radius=5)

        txt = font_small.render(item["text"], True, COLOR_BTN_TEXT)
        screen.blit(txt, txt.get_rect(midleft=(r.x + 12, r.centery)))

_BRONZE = (152, 121, 78)
_IVORY = (239, 228, 202)
_RIME = (132, 221, 214)


@lru_cache(maxsize=32)
def _iron_plate(size, active=False, hover=False):
    """Матовая сталь со скошенными углами и бронзовой фаской."""
    w, h = size
    plate = pygame.Surface(size, pygame.SRCALPHA)
    edge = _RIME if active else (_BRONZE if hover else (78, 93, 99))
    if active:
        top = (54, 99, 102) if hover else (41, 79, 84)
    else:
        top = (52, 65, 72) if hover else (36, 49, 58)
    for y in range(h):
        inset = max(0, 5 - min(y, h-1-y))
        shade = tuple(channel - 15 * y // h for channel in top)
        pygame.draw.line(plate, shade, (inset, y), (w-1-inset, y))
    pygame.draw.polygon(plate, edge, [(5, 0), (w-6, 0), (w-1, 5), (w-1, h-6),
                                     (w-6, h-1), (5, h-1), (0, h-6), (0, 5)], 1)
    pygame.draw.line(plate, (5, 12, 18), (6, h-2), (w-7, h-2))
    return plate


def draw_hud_top(screen, game_state):
    """Верхняя панель с номером волны по центру поля."""
    pygame.draw.rect(screen, (14, 23, 31), (0, 0, WIDTH, HUD_TOP))
    pygame.draw.line(screen, _BRONZE, (0, HUD_TOP-1), (WIDTH, HUD_TOP-1))

    mx, my = pygame.mouse.get_pos()
    hovered = -1

    for i, btn in enumerate(get_hud_buttons()):
        rect = btn["rect"]
        is_hover = rect.collidepoint(mx, my)
        if is_hover:
            hovered = i

        if btn["action"] == "start" and game_state.get("can_start", False):
            pygame.draw.rect(screen, (248, 216, 145) if is_hover else (217, 174, 105),
                             rect, border_radius=4)
            pygame.draw.line(screen, (255, 236, 178), (rect.left+4, rect.top), (rect.right-5, rect.top))
            txt = font_btn.render(btn["text"], True, (32, 24, 16))
            screen.blit(txt, txt.get_rect(center=rect.center))
            continue
        screen.blit(_iron_plate(rect.size, hover=is_hover), rect)

        if btn["action"] == "settings":
            center = rect.center
            pygame.draw.circle(screen, COLOR_BTN_TEXT, center, 6, 2)
            for angle in range(0, 360, 45):
                radians = math.radians(angle)
                inner = (center[0] + int(math.cos(radians) * 7),
                         center[1] + int(math.sin(radians) * 7))
                outer = (center[0] + int(math.cos(radians) * 10),
                         center[1] + int(math.sin(radians) * 10))
                pygame.draw.line(screen, COLOR_BTN_TEXT, inner, outer, 2)
            continue

        if btn["action"] == "speed":
            txt_str = f"x{game_state.get('game_speed', 1):.0f}"
        else:
            txt_str = btn["text"]
        txt = font_btn.render(txt_str, True, COLOR_TEXT_DIM if btn["action"] == "start" else _IVORY)
        screen.blit(txt, txt.get_rect(center=rect.center))
    limit = "∞" if game_state.get("endless", False) else str(game_state.get("max_waves", 10))
    wave = font_big.render(f"Волна  {game_state.get('wave_number', 0)} / {limit}", True, _IVORY)
    center = FIELD_X + FIELD_W // 2, HUD_TOP // 2
    screen.blit(wave, wave.get_rect(center=center))
    for sign in (-1, 1):
        x = center[0] + sign * (wave.get_width() // 2 + 20)
        y = center[1]
        pygame.draw.line(screen, _BRONZE, (x, y), (x + sign * 88, y))
        pygame.draw.polygon(screen, _BRONZE, [(x-5,y), (x,y-5), (x+5,y), (x,y+5)])
        pygame.draw.circle(screen, _RIME, (x, y), 2)
    return hovered


# ============================================================
#  СТАТИСТИКА (справа сверху)
# ============================================================
def draw_stats_panel(screen, sources, total_damage):
    """Статистика урона — правая колонка сверху."""
    panel_x = STATS_X
    panel_y = STATS_Y

    screen.blit(_iron_plate((STATS_W, STATS_H)), (panel_x, panel_y))

    title = font_big.render("Статистика урона", True, COLOR_TEXT)
    screen.blit(title, title.get_rect(center=(panel_x + STATS_W // 2, panel_y + 20)))
    pygame.draw.line(screen, (60, 60, 80),
                     (panel_x + 10, panel_y + 40),
                     (panel_x + STATS_W - 10, panel_y + 40))

    max_dmg = max(1, max((s[1] for s in sources), default=0))
    y = panel_y + 55
    row_h = 50
    for name, dmg, color in sources[:8]:
        dmg_txt = f"{int(dmg):,}".replace(",", " ")
        dsurf = font_mid.render(dmg_txt, True, _IVORY)
        available = STATS_W - 40 - dsurf.get_width()
        label_font = font_mid if font_mid.size(name)[0] <= available else font_small
        if label_font.size(name)[0] > available:
            while name and label_font.size(name + "…")[0] > available:
                name = name[:-1]
            name += "…"
        screen.blit(label_font.render(name, True, _IVORY), (panel_x + 15, y))
        screen.blit(dsurf, dsurf.get_rect(topright=(panel_x + STATS_W - 15, y)))
        bar = pygame.Rect(panel_x + 15, y + 24, STATS_W - 30, 7)
        pygame.draw.rect(screen, (10, 17, 24), bar)
        bar.width = int(bar.width * dmg / max_dmg)
        if bar.width > 0:
            pygame.draw.rect(screen, color, bar)
            pygame.draw.line(screen, _IVORY, (bar.right-1, bar.top), (bar.right-1, bar.bottom-1))
        y += row_h

    # Общий урон — в самом низу панели
    pygame.draw.line(screen, (60, 60, 80),
                     (panel_x + 10, panel_y + STATS_H - 60),
                     (panel_x + STATS_W - 10, panel_y + STATS_H - 60))
    tl = font_mid.render("Всего:", True, COLOR_TEXT)
    screen.blit(tl, (panel_x + 15, panel_y + STATS_H - 45))
    tt = font_mid.render(f"{int(total_damage):,}".replace(",", " "), True, (255, 220, 100))
    screen.blit(tt, tt.get_rect(topright=(panel_x + STATS_W - 15, panel_y + STATS_H - 45)))


# ============================================================
#  РУКА (слева снизу)
# ============================================================
def _hand_slot_metrics(count=5):
    """Рассчитывает (slot_h, step_y) так, чтобы любое число слотов (5..10+)
    аккуратно помещалось выше кнопки «Перековать»."""
    top_y = HAND_Y + 48
    bottom_limit = HAND_Y + HAND_H - 132
    avail_h = max(200, bottom_limit - top_y)
    n = max(1, count)
    step = min(105, avail_h // n)
    slot_h = max(56, step - 10)
    return slot_h, step

def get_hand_rect(index, total_count=5):
    slot_h, step = _hand_slot_metrics(total_count)
    return pygame.Rect(HAND_X + 11, HAND_Y + 48 + index * step, 118, slot_h)

def get_reroll_button_rect():
    return pygame.Rect(HAND_X + 10, HAND_Y + HAND_H - 122, HAND_W - 20, 30)

def draw_hand(screen, hand_runes, selected_index, walls_placed, MAX_WALLS,
              tower_placed, wave_in_progress, wave_number=0, tower_count=0,
              reroll_used=False, max_towers=16):
    """Вертикальная панель руки слева."""
    pygame.draw.rect(screen, COLOR_UI_BG, (HAND_X, HAND_Y, HAND_W, HAND_H))
    pygame.draw.line(screen, COLOR_GRID, (HAND_W - 1, HAND_Y),
                     (HAND_W - 1, HAND_Y + HAND_H), 2)

    screen.blit(font_small.render("Рука", True, COLOR_TEXT), (HAND_X + 10, HAND_Y + 6))
    screen.blit(font_small.render("ЛКМ — выбрать", True, COLOR_TEXT_DIM),
                (HAND_X + 10, HAND_Y + 24))

    total = len(hand_runes)
    slot_h, _ = _hand_slot_metrics(total)
    icon_sz = min(52, max(32, slot_h - 28))

    for i, rune in enumerate(hand_runes):
        slot = get_hand_rect(i, total)
        color = RUNE_COLORS[rune["type"]]

        selected = i == selected_index
        screen.blit(_iron_plate(slot.size, selected, slot.collidepoint(pygame.mouse.get_pos())), slot)
        if selected:
            pygame.draw.polygon(screen, _RIME, [(slot.left+5, slot.centery-6),
                                                (slot.left+11, slot.centery),
                                                (slot.left+5, slot.centery+6)])

        spr = get_tower_sprite(rune["type"], (icon_sz, icon_sz), rune["level"])
        icon_cy = slot.y + (slot_h - 18) // 2 + 2
        if spr:
            screen.blit(spr, spr.get_rect(center=(slot.centerx, icon_cy)))
        else:
            r = icon_sz // 2
            pygame.draw.circle(screen, color, (slot.centerx, icon_cy), r)
            pygame.draw.circle(screen, (255, 255, 255), (slot.centerx, icon_cy), r, 2)

        name = font_small.render(f"{rune['type']} {rune['level']}", True, COLOR_TEXT)
        screen.blit(name, name.get_rect(center=(slot.centerx, slot.bottom - 11)))

    # Кнопка перековки выбранной руны (1 раз за волну)
    rrect = get_reroll_button_rect()
    can_reroll = (not reroll_used) and (0 <= selected_index < len(hand_runes))
    mx, my = pygame.mouse.get_pos()
    rhover = can_reroll and rrect.collidepoint((mx, my))
    screen.blit(_iron_plate(rrect.size, can_reroll, rhover), rrect)
    r_label = "Перековано" if reroll_used else "Перековать"
    r_surf = font_small.render(r_label, True, COLOR_TEXT if can_reroll else COLOR_TEXT_DIM)
    screen.blit(r_surf, r_surf.get_rect(center=rrect.center))

    # Статус башен и стен — в самом низу панели
    status_y = HAND_Y + HAND_H - 84
    tower_status = "1/1" if tower_placed else "0/1"
    tower_label = "До старта:" if wave_number == 0 else "За волну:"
    screen.blit(font_small.render(f"{tower_label} {tower_status}", True, COLOR_TEXT),
                (HAND_X + 10, status_y))
    limit_col = (255, 160, 110) if tower_count >= max_towers else COLOR_TEXT
    screen.blit(font_small.render(f"На поле: {tower_count}/{max_towers}", True, limit_col),
                (HAND_X + 10, status_y + 19))
    screen.blit(font_small.render(f"Стены: {walls_placed}/{MAX_WALLS}", True, COLOR_TEXT),
                (HAND_X + 10, status_y + 38))

    if wave_in_progress:
        hint = font_small.render("Волна идёт...", True, (255, 200, 100))
    elif tower_placed:
        hint = font_small.render("Жми «Старт»!", True, (150, 255, 150))
    else:
        hint = font_small.render("ПКМ — стена", True, COLOR_TEXT)
    screen.blit(hint, (HAND_X + 10, status_y + 57))

# ============================================================
#  ПАНЕЛЬ ВЫБОРА БАШНИ
# ============================================================
def get_recipe_choice_rects(num_cards):
    """Прямоугольники карточек в панели выбора."""
    panel_y = UI_Y
    card_w = 160
    card_h = 110
    gap = 20
    total_w = card_w * num_cards + gap * (num_cards - 1)
    start_x = UI_X + (UI_W - total_w) // 2
    start_y = panel_y + 15
    rects = []
    for i in range(num_cards):
        rects.append(pygame.Rect(start_x + i * (card_w + gap), start_y, card_w, card_h))
    return rects


def draw_tower_choice_panel(screen, available_recipes, rune_summary):
    """Панель выбора башни (вместо руки)."""
    panel_y = UI_Y
    pygame.draw.rect(screen, COLOR_UI_BG, (UI_X, panel_y, UI_W, UI_HEIGHT))

    title = font_mid.render(f"Собранные руны: {rune_summary}", True, (255, 220, 100))
    screen.blit(title, title.get_rect(center=(UI_X + UI_W // 2, panel_y + 10)))

    if not available_recipes:
        hint = font_mid.render("Нет доступных башен. ESC — отмена.", True, COLOR_TEXT)
        screen.blit(hint, hint.get_rect(center=(UI_X + UI_W // 2, panel_y + UI_HEIGHT // 2)))
        return -1

    rects = get_recipe_choice_rects(len(available_recipes))
    mx, my = pygame.mouse.get_pos()
    hovered = -1

    for i, (rkey, rect) in enumerate(zip(available_recipes, rects)):
        recipe = RECIPES[rkey]
        is_hover = rect.collidepoint(mx, my)
        if is_hover:
            hovered = i
            pygame.draw.rect(screen, COLOR_CARD_HOVER, rect, border_radius=8)
        else:
            pygame.draw.rect(screen, COLOR_CARD_BG, rect, border_radius=8)
        pygame.draw.rect(screen, recipe["color"], rect, 3, border_radius=8)

        name = font_card.render(recipe["name"], True, (255, 220, 100))
        screen.blit(name, name.get_rect(center=(rect.centerx, rect.y + 22)))

        # Короткое имя эффекта — из config
        etext = get_effect_short_name(recipe)
        es = font_small.render(etext, True, COLOR_TEXT)
        screen.blit(es, es.get_rect(center=(rect.centerx, rect.y + 50)))
        if recipe.get("effect") == "aura_damage":
            ds_text = f"Урон/сек: {recipe['damage']}"
        else:
            ds_text = f"Урон: {recipe['damage']}"
        ds = font_small.render(ds_text, True, COLOR_TEXT)
        screen.blit(ds, ds.get_rect(center=(rect.centerx, rect.y + 72)))

        runes = recipe["rune_types"]
        icon_x_start = rect.centerx - (len(runes) * 18) // 2
        for j, rtype in enumerate(runes):
            ix = icon_x_start + j * 18 + 9
            iy = rect.y + 92
            pygame.draw.circle(screen, RUNE_COLORS[rtype], (ix, iy), 7)

    hint = font_small.render("Клик — создать башню. ESC — отмена.", True, COLOR_TEXT)
    screen.blit(hint, hint.get_rect(center=(UI_X + UI_W // 2, panel_y + UI_HEIGHT - 12)))
    return hovered


# ============================================================
#  КАРТОЧКИ БОНУСОВ
# ============================================================
def get_card_rect(index):
    return pygame.Rect((WIDTH - 580) // 2 + index * 200,
                       HEIGHT // 2 - 100, 180, 260)


def draw_cards(screen, active_cards):
    """3 карточки бонусов."""
    overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
    overlay.fill(COLOR_OVERLAY)
    screen.blit(overlay, (0, 0))

    title = font_big.render("Выбери дар богов", True, COLOR_HIGHLIGHT)
    screen.blit(title, title.get_rect(center=(WIDTH // 2, HEIGHT // 2 - 180)))

    mx, my = pygame.mouse.get_pos()
    hovered = -1

    for i, card in enumerate(active_cards):
        name, desc, func, ctype, amount = card[:5]
        rarity = card[5] if len(card) >= 6 else "common"
        is_rare = (rarity == "rare")

        rect = get_card_rect(i)
        x, y, card_w = rect.x, rect.y, rect.w

        bg_col = (52, 38, 68) if is_rare else COLOR_CARD_BG
        hover_col = (72, 52, 92) if is_rare else COLOR_CARD_HOVER
        border_col = (245, 195, 75) if is_rare else COLOR_CARD_BORDER
        title_col = (255, 225, 110) if is_rare else COLOR_HIGHLIGHT

        if rect.collidepoint(mx, my):
            hovered = i
            pygame.draw.rect(screen, hover_col, rect, border_radius=10)
        else:
            pygame.draw.rect(screen, bg_col, rect, border_radius=10)
        pygame.draw.rect(screen, COLOR_HIGHLIGHT if rect.collidepoint(mx, my)
                         else border_col, rect, 3, border_radius=10)
        pygame.draw.rect(screen, border_col if is_rare else COLOR_BTN_BORDER,
                         rect.inflate(-12, -12), 1, border_radius=6)
        pygame.draw.line(screen, border_col if is_rare else COLOR_BTN_BORDER,
                         (x + 20, y + 78), (x + card_w - 20, y + 78), 1)

        ns = font_card.render(name, True, title_col)
        if ns.get_width() > card_w - 16:
            ns = font_small.render(name, True, title_col)
        screen.blit(ns, ns.get_rect(center=(x + card_w // 2, y + 28)))

        if is_rare:
            rs = font_small.render("★ РЕДКИЙ ДАР", True, (245, 195, 75))
            screen.blit(rs, rs.get_rect(center=(x + card_w // 2, y + 48)))

        type_text = "Навсегда" if ctype == "permanent" else "Сейчас"
        ts = font_small.render(type_text, True, COLOR_TEXT_DIM)
        screen.blit(ts, ts.get_rect(center=(x + card_w // 2, y + 66 if is_rare else y + 60)))

        words = desc.split()
        lines, line = [], ""
        for w in words:
            test = line + " " + w if line else w
            if font_mid.size(test)[0] < card_w - 20:
                line = test
            else:
                lines.append(line)
                line = w
        if line:
            lines.append(line)

        for j, ln in enumerate(lines):
            ls = font_mid.render(ln, True, COLOR_TEXT)
            screen.blit(ls, ls.get_rect(center=(x + card_w // 2, y + 110 + j * 22)))

    hint = font_small.render("Клик по карточке — выбрать", True, COLOR_TEXT)
    screen.blit(hint, hint.get_rect(center=(WIDTH // 2, HEIGHT // 2 + 200)))
    return hovered


# ============================================================
#  МЕНЮ-ПАУЗА
# ============================================================
def get_menu_buttons():
    btn_w, btn_h, gap = 220, 50, 15
    total_h = btn_h * 5 + gap * 4   # пять кнопок — у каждой своя строка
    start_y = HEIGHT // 2 - total_h // 2 + 20
    start_x = WIDTH // 2 - btn_w // 2
    return [
        {"rect": pygame.Rect(start_x, start_y, btn_w, btn_h), "text": "Продолжить", "action": "resume"},
        {"rect": pygame.Rect(start_x, start_y + (btn_h + gap), btn_w, btn_h), "text": "Заново", "action": "restart"},
        {"rect": pygame.Rect(start_x, start_y + (btn_h + gap) * 2, btn_w, btn_h), "text": "Настройки", "action": "settings"},
        {"rect": pygame.Rect(start_x, start_y + (btn_h + gap) * 3, btn_w, btn_h), "text": "Главное меню", "action": "main_menu"},
        {"rect": pygame.Rect(start_x, start_y + (btn_h + gap) * 4, btn_w, btn_h), "text": "Выход", "action": "quit"},
    ]


def draw_pause_menu(screen):
    overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
    overlay.fill((0, 0, 0, 200))
    screen.blit(overlay, (0, 0))

    frame = pygame.Rect(WIDTH // 2 - 150, HEIGHT // 2 - 220, 300, 410)
    pygame.draw.rect(screen, COLOR_UI_BG, frame, border_radius=8)
    pygame.draw.rect(screen, COLOR_BTN_BORDER, frame, 2, border_radius=8)

    title = font_huge.render("ПАУЗА", True, COLOR_HIGHLIGHT)
    screen.blit(title, title.get_rect(center=(WIDTH // 2, HEIGHT // 2 - 190)))

    mx, my = pygame.mouse.get_pos()
    hovered = -1
    for i, btn in enumerate(get_menu_buttons()):
        rect = btn["rect"]
        is_hover = rect.collidepoint(mx, my)
        if is_hover:
            hovered = i
            pygame.draw.rect(screen, COLOR_BTN_HOVER, rect, border_radius=8)
        else:
            pygame.draw.rect(screen, COLOR_BTN_BG, rect, border_radius=8)
        pygame.draw.rect(screen, COLOR_BTN_BORDER, rect, 2, border_radius=8)
        txt = font_mid.render(btn["text"], True, COLOR_BTN_TEXT)
        screen.blit(txt, txt.get_rect(center=rect.center))
    return hovered


# ============================================================
#  КНИГА РЕЦЕПТОВ
# ============================================================
def get_recipe_supply(recipe, hand_runes, placed_runes):
    """Считает только руны нужного типа и уровня для книги рецептов."""
    if "ingredients" in recipe:
        required, field, hand = {}, {}, {}
        for item in recipe["ingredients"]:
            required[item] = required.get(item, 0) + 1
        for item in required:
            if item[0] == "recipe":
                field[item] = sum(data.get("type") == "recipe_tower" and data.get("recipe") == item[1]
                                  for data in placed_runes.values())
            else:
                field[item] = sum(data.get("type") == "tower" and data.get("rune") == item[1]
                                  and data.get("level", 1) == item[2] for data in placed_runes.values())
                hand[item] = sum(rune.get("type") == item[1] and rune.get("level", 1) == item[2]
                                 for rune in hand_runes)
        return required, field, hand
    required_level = recipe.get("rune_level", 1)
    required = {}
    field = {}
    hand = {}
    for rune_type in recipe["rune_types"]:
        required[rune_type] = required.get(rune_type, 0) + 1
    for rune in hand_runes:
        if rune.get("level", 1) == required_level:
            hand[rune["type"]] = hand.get(rune["type"], 0) + 1
    for data in placed_runes.values():
        if (data.get("type") == "tower"
                and data.get("level", 1) == required_level):
            field[data["rune"]] = field.get(data["rune"], 0) + 1
    return required, field, hand


def get_recipes_back_button():
    btn_w, btn_h = 120, 40
    x = RECIPE_BOOK_RECT.right - btn_w - 18
    y = RECIPE_BOOK_RECT.y + 16
    return {"rect": pygame.Rect(x, y, btn_w, btn_h), "text": "Назад", "action": "back"}


RECIPE_BOOK_RECT = pygame.Rect(WIDTH - 720, 74, 690, 932)
RECIPE_BOOK_LIST_RECT = pygame.Rect(RECIPE_BOOK_RECT.x + 18,
                                    RECIPE_BOOK_RECT.y + 112, 250, 790)
RECIPE_BOOK_DETAIL_RECT = pygame.Rect(RECIPE_BOOK_LIST_RECT.right + 14,
                                      RECIPE_BOOK_LIST_RECT.y, 388, 790)
RECIPE_BOOK_ROW_H = 58


def get_recipe_book_recipe_at(pos, scroll=0):
    """Возвращает рецепт под курсором в компактной книге."""
    if not RECIPE_BOOK_LIST_RECT.collidepoint(pos):
        return None
    row_index, offset = divmod(pos[1] - RECIPE_BOOK_LIST_RECT.y, RECIPE_BOOK_ROW_H)
    if row_index >= RECIPE_BOOK_LIST_RECT.h // RECIPE_BOOK_ROW_H or offset >= RECIPE_BOOK_ROW_H - 6:
        return None
    index = row_index + scroll
    keys = list(RECIPES)
    return keys[index] if 0 <= index < len(keys) else None


def get_recipe_book_scroll_max():
    visible = RECIPE_BOOK_LIST_RECT.h // RECIPE_BOOK_ROW_H
    return max(0, len(RECIPES) - visible)


def draw_recipes_overlay(screen, hand_runes, placed_runes, get_recipe_cells_func,
                         selected_recipe="mjoelnir", scroll=0):
    overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
    overlay.fill((8, 10, 14, 120))
    screen.blit(overlay, (0, 0))

    page = RECIPE_BOOK_RECT
    pygame.draw.rect(screen, (30, 25, 27), page.inflate(12, 12), border_radius=12)
    pygame.draw.rect(screen, (50, 39, 38), page, border_radius=9)
    pygame.draw.rect(screen, (196, 178, 140), page.inflate(-8, -8), 2, border_radius=7)
    pygame.draw.line(screen, (169, 139, 91), (page.x + 18, page.y + 96),
                     (page.right - 18, page.y + 96), 2)

    title = font_big.render("КНИГА РУН", True, (236, 208, 153))
    screen.blit(title, (page.x + 24, page.y + 18))
    screen.blit(font_small.render("Бой продолжается", True, (126, 184, 176)),
                (page.x + 28, page.y + 56))
    screen.blit(font_small.render("Кликни рецепт для подробностей", True, (193, 177, 150)),
                (page.x + 230, page.y + 58))

    mx, my = pygame.mouse.get_pos()
    keys = list(RECIPES)
    scroll = max(0, min(scroll, get_recipe_book_scroll_max()))
    for visible_index, rkey in enumerate(keys[scroll:scroll + RECIPE_BOOK_LIST_RECT.h // RECIPE_BOOK_ROW_H]):
        recipe = RECIPES[rkey]
        row = pygame.Rect(RECIPE_BOOK_LIST_RECT.x,
                          RECIPE_BOOK_LIST_RECT.y + visible_index * RECIPE_BOOK_ROW_H,
                          RECIPE_BOOK_LIST_RECT.w - 8, RECIPE_BOOK_ROW_H - 6)
        hovered = row.collidepoint(mx, my)
        active = rkey == selected_recipe
        color = (72, 92, 88) if active else (65, 53, 52)
        if hovered:
            color = (83, 105, 99)
        pygame.draw.rect(screen, color, row, border_radius=5)
        pygame.draw.rect(screen, (169, 201, 185) if active else (130, 105, 79),
                         row, 2 if active else 1, border_radius=5)
        sprite = get_tower_sprite(rkey, (30, 30))
        screen.blit(sprite, sprite.get_rect(center=(row.x + 24, row.centery)))
        screen.blit(font_small.render(recipe["name"], True, (237, 218, 175)),
                    (row.x + 48, row.y + 7))
        cells = get_recipe_cells_func(rkey, placed_runes)
        status = "ГОТОВО" if cells else "не готово"
        status_color = (231, 197, 120) if status == "ГОТОВО" else (170, 157, 139)
        screen.blit(font_small.render(status, True, status_color),
                    (row.x + 48, row.y + 30))

    if get_recipe_book_scroll_max() > 0:
        screen.blit(font_small.render("колесо — список", True, (171, 155, 132)),
                    (RECIPE_BOOK_LIST_RECT.x, RECIPE_BOOK_LIST_RECT.bottom + 5))

    recipe = RECIPES.get(selected_recipe, RECIPES[keys[0]])
    cells = get_recipe_cells_func(selected_recipe, placed_runes) if selected_recipe in RECIPES else []
    can_build = bool(cells)
    required, field_counts, hand_counts = get_recipe_supply(recipe, hand_runes, placed_runes)
    detail = RECIPE_BOOK_DETAIL_RECT
    pygame.draw.rect(screen, (198, 180, 140), detail, border_radius=7)
    pygame.draw.rect(screen, (43, 39, 36), detail.inflate(-8, -8), border_radius=5)
    pygame.draw.rect(screen, (169, 139, 91), detail.inflate(-8, -8), 1, border_radius=5)
    sprite = get_tower_sprite(keys[0] if selected_recipe not in RECIPES else selected_recipe, (72, 72))
    screen.blit(sprite, sprite.get_rect(center=(detail.x + 58, detail.y + 58)))
    screen.blit(font_card.render(recipe["name"], True, recipe["color"]),
                (detail.x + 108, detail.y + 28))
    status = "Можно собрать" if can_build else "Пока недоступно"
    screen.blit(font_small.render(status, True, (231, 197, 120) if can_build else (177, 164, 145)),
                (detail.x + 108, detail.y + 57))
    pygame.draw.line(screen, (130, 108, 79), (detail.x + 16, detail.y + 100),
                     (detail.right - 16, detail.y + 100))

    lvl = recipe.get("rune_level", 1)
    mode = "Аура" if recipe.get("attack_mode") == "aura" else "Снаряд"
    speed = "постоянно" if mode == "Аура" else f"{recipe.get('attack_speed', 0):g}/с"
    stats = [
        f"Урон: {recipe.get('damage', 0)}",
        f"Радиус: {recipe.get('range', 0):g} клеток",
        f"Тип: {mode} · темп {speed}",
        "Составной рецепт" if "ingredients" in recipe else f"Уровень ингредиентов: {lvl}",
    ]
    for i, line in enumerate(stats):
        screen.blit(font_small.render(line, True, (222, 207, 177)),
                    (detail.x + 20, detail.y + 120 + i * 22))
    effect_lines = _wrap_small(f"Эффект: {get_effect_description(recipe)}", detail.w - 40)
    screen.blit(font_small.render("ЭФФЕКТ", True, (190, 210, 183)),
                (detail.x + 20, detail.y + 220))
    for i, line in enumerate(effect_lines[:3]):
        screen.blit(font_small.render(line, True, (202, 190, 166)),
                    (detail.x + 20, detail.y + 244 + i * 18))
    screen.blit(font_small.render("ИНГРЕДИЕНТЫ", True, (190, 210, 183)),
                (detail.x + 20, detail.y + 304))
    for i, (rune_type, count) in enumerate(required.items()):
        if isinstance(rune_type, tuple):
            name = (RECIPES[rune_type[1]]["name"] if rune_type[0] == "recipe"
                    else f"{rune_type[1]} {rune_type[2]}")
            color = RECIPES[rune_type[1]]["color"] if rune_type[0] == "recipe" else RUNE_COLORS[rune_type[1]]
        else:
            name, color = f"{rune_type} {lvl}", RUNE_COLORS[rune_type]
        line = (f"{name}    поле {field_counts.get(rune_type, 0)}/{count}"
                f"    рука {hand_counts.get(rune_type, 0)}")
        screen.blit(font_small.render(line, True, color),
                    (detail.x + 20, detail.y + 330 + i * 22))
    screen.blit(font_small.render("ESC — закрыть книгу", True, (172, 157, 136)),
                (detail.x + 20, detail.bottom - 34))

    back_btn = get_recipes_back_button()
    back_rect = back_btn["rect"]
    is_hover_back = back_rect.collidepoint(mx, my)

    pygame.draw.rect(screen, (130, 102, 71) if is_hover_back else (91, 70, 53),
                     back_rect, border_radius=6)
    pygame.draw.rect(screen, (210, 174, 111), back_rect, 2, border_radius=6)
    back_txt = font_mid.render(back_btn["text"], True, (245, 224, 178))
    screen.blit(back_txt, back_txt.get_rect(center=back_rect.center))


def draw_recipe_tooltip(screen, rkey, mx, my):
    if rkey not in RECIPES:
        return
    recipe = RECIPES[rkey]

    attack_speed = recipe["attack_speed"]
    attack_time = 1.0 / attack_speed if attack_speed > 0 else 0

    if recipe.get("effect") == "aura_damage":
        lines = [
            recipe["name"],
            "─" * 20,
            f"Урон/сек: {recipe['damage']}",
            f"Радиус: {recipe['range']}",
            "Скорость атаки: — (аура)",
        ]
    else:
        lines = [
            recipe["name"],
            "─" * 20,
            f"Урон: {recipe['damage']}",
            f"Радиус: {recipe['range']}",
            f"Скорость атаки: {attack_time:.2f} сек",
        ]

    # Описание эффекта — генерируется из данных рецепта
    lines.append(f"Эффект: {get_effect_description(recipe)}")

    lines.append("─" * 20)
    if "ingredients" in recipe:
        ing_parts = [
            (RECIPES.get(it[1], {}).get("name", it[1]) if it[0] == "recipe" else f"{it[1]} (ур.{it[2]})")
            for it in recipe["ingredients"]
        ]
        lines.append(f"Собирается: {', '.join(ing_parts)}")
    else:
        lvl = recipe.get("rune_level", 1)
        lines.append(f"Собирается: {', '.join(recipe['rune_types'])} (ур.{lvl})")
    padding = 10
    line_h = 20
    width = 280
    lines = [part for line in lines for part in _wrap_small(line, width - padding * 2)]
    height = len(lines) * line_h + padding * 2

    tx = mx + 15
    ty = my + 15
    if tx + width > WIDTH:
        tx = mx - width - 15
    if ty + height > HEIGHT:
        ty = HEIGHT - height - 10

    tooltip_rect = pygame.Rect(tx, ty, width, height)
    bg = pygame.Surface((width, height), pygame.SRCALPHA)
    bg.fill((20, 20, 30, 240))
    screen.blit(bg, (tx, ty))
    pygame.draw.rect(screen, COLOR_HIGHLIGHT, tooltip_rect, 2, border_radius=6)

    for i, line in enumerate(lines):
        if i == 0:
            surf = font_card.render(line, True, recipe["color"])
        elif line.startswith("─"):
            surf = font_small.render(line, True, (80, 80, 100))
        else:
            surf = font_small.render(line, True, COLOR_TEXT)
        screen.blit(surf, (tx + padding, ty + padding + i * line_h))


# ============================================================
#  ЭКРАН ПОБЕДЫ/ПОРАЖЕНИЯ
# ============================================================
def get_end_buttons():
    btn_w, btn_h, gap = 180, 50, 20
    start_y = HEIGHT - 100
    start_x = WIDTH // 2 - btn_w - gap // 2
    return [
        {"rect": pygame.Rect(start_x, start_y, btn_w, btn_h), "text": "В меню", "action": "restart"},
        {"rect": pygame.Rect(start_x + btn_w + gap, start_y, btn_w, btn_h), "text": "Выход", "action": "quit"},
    ]

@lru_cache(maxsize=2)
def _end_overlay(show_ruins):
    overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
    overlay.fill((0, 0, 0, 220))
    if show_ruins:
        center = FIELD_X + round(.88 * FIELD_W), FIELD_Y + round(.81 * FIELD_H)
        for r in range(300, 0, -3):
            alpha = 220 - round(185 * (1 - (r / 300)**2)**2)
            pygame.draw.circle(overlay, (0, 0, 0, alpha), center, r)
    return overlay


def draw_end_screen(screen, win, wave_number, max_waves, tavern_hp, max_tavern_hp,
                    sources, total_damage):
    overlay = _end_overlay(not win and tavern_hp <= 0)
    screen.blit(overlay, (0, 0))

    if win:
        title = font_huge.render("ПОБЕДА!", True, (255, 220, 100))
        sub = font_mid.render("Таверна выстояла. Сколь!", True, COLOR_TEXT)
    else:
        title = font_huge.render("ПОРАЖЕНИЕ", True, (220, 80, 80))
        sub = font_mid.render("Таверна пала. Твари прорвались.", True, COLOR_TEXT)

    screen.blit(title, title.get_rect(center=(WIDTH // 2, 80)))
    screen.blit(sub, sub.get_rect(center=(WIDTH // 2, 130)))

    stat1 = font_mid.render(f"Волн пройдено: {wave_number} / {max_waves}", True, COLOR_TEXT)
    screen.blit(stat1, stat1.get_rect(center=(WIDTH // 2, 180)))
    stat2 = font_mid.render(f"HP таверны: {tavern_hp} / {max_tavern_hp}", True, COLOR_TEXT)
    screen.blit(stat2, stat2.get_rect(center=(WIDTH // 2, 210)))
    if not win:
        breach = font_mid.render(f"Таверна пала на волне: {wave_number}",
                                 True, (230, 120, 120))
        screen.blit(breach, breach.get_rect(center=(WIDTH // 2, 245)))
    panel_w, panel_h = 460, 250
    panel_x = WIDTH // 2 - panel_w // 2
    panel_y = 290
    pygame.draw.rect(screen, (25, 25, 40),
                     (panel_x, panel_y, panel_w, panel_h), border_radius=10)
    pygame.draw.rect(screen, (90, 90, 120),
                     (panel_x, panel_y, panel_w, panel_h), 2, border_radius=10)

    head = font_mid.render("Топ-3 башни по урону", True, (255, 220, 100))
    screen.blit(head, head.get_rect(center=(WIDTH // 2, panel_y + 22)))

    if not sources:
        empty = font_small.render("Урона не нанесено", True, COLOR_TEXT_DIM)
        screen.blit(empty, empty.get_rect(center=(WIDTH // 2, panel_y + 60)))
    else:
        top = sources[:3]
        max_dmg = top[0][1] if top else 1
        row_y = panel_y + 55
        for i, (name, dmg, color) in enumerate(top):
            screen.blit(font_small.render(f"{i + 1}. {name}", True, color),
                        (panel_x + 25, row_y))
            dmg_txt = f"{int(dmg):,}".replace(",", " ")
            ds = font_small.render(dmg_txt, True, (255, 220, 100))
            screen.blit(ds, ds.get_rect(topright=(panel_x + panel_w - 25, row_y)))
            bar_x = panel_x + 25
            bar_y = row_y + 18
            bar_w = panel_w - 50
            pygame.draw.rect(screen, (50, 50, 65), (bar_x, bar_y, bar_w, 10),
                             border_radius=3)
            if max_dmg > 0:
                pygame.draw.rect(screen, color,
                                 (bar_x, bar_y, int(bar_w * dmg / max_dmg), 10),
                                 border_radius=3)
            row_y += 45

    tl = font_mid.render(f"Всего урона: {int(total_damage):,}".replace(",", " "),
                         True, COLOR_TEXT)
    screen.blit(tl, tl.get_rect(center=(WIDTH // 2, panel_y + panel_h + 25)))


    mx, my = pygame.mouse.get_pos()
    hovered = -1
    for i, btn in enumerate(get_end_buttons()):
        rect = btn["rect"]
        is_hover = rect.collidepoint(mx, my)
        if is_hover:
            hovered = i
            pygame.draw.rect(screen, COLOR_BTN_HOVER, rect, border_radius=8)
        else:
            pygame.draw.rect(screen, COLOR_BTN_BG, rect, border_radius=8)
        pygame.draw.rect(screen, COLOR_BTN_BORDER, rect, 2, border_radius=8)
        txt = font_mid.render(btn["text"], True, COLOR_BTN_TEXT)
        screen.blit(txt, txt.get_rect(center=rect.center))
    return hovered


# ============================================================
#  СЕТКА И ЧЕКПОИНТЫ
# ============================================================
def tavern_stage(hp, maximum):
    """Повреждения зависят только от текущего здоровья, включая лечение."""
    return sum(4 * hp <= threshold * max(1, maximum) for threshold in (3, 2, 1, 0))


@lru_cache(maxsize=4)
def _tavern_patch(stage):
    """Собираем только угол поля под сеткой. Целое здание уже есть на карте."""
    atlas = get_sprite("tavern-damage.png")
    clearing = get_sprite("tavern-clearing.png", (FIELD_W, FIELD_H))
    if atlas is None or clearing is None:
        return None

    def area(x, y, w, h):
        return pygame.Rect(round(x * FIELD_W / 1463), round(y * FIELD_H / 1001),
                           round(w * FIELD_W / 1463), round(h * FIELD_H / 1001))

    bounds = area(1090, 575, 370, 340)
    patch = pygame.Surface(bounds.size, pygame.SRCALPHA)
    patch.blit(clearing, (0, 0), bounds)
    # Мягкий стык двух иллюстраций по периметру поляны.
    mask = pygame.Surface(bounds.size, pygame.SRCALPHA)
    mask.fill("white")
    for i in range(20):
        pygame.draw.rect(mask, (255, 255, 255, round(255 * i / 20)),
                         patch.get_rect().inflate(-2*i, -2*i), 1)
    patch.blit(mask, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
    row, col = divmod(stage - 1, 2)
    side = atlas.get_width() // 2
    sprite = atlas.subsurface((col * side, row * side, side, side))
    target = area(1138, 591, 300, 294).move(-bounds.x, -bounds.y)
    shadow = pygame.Surface(target.size, pygame.SRCALPHA)
    for i in range(16):
        pygame.draw.ellipse(shadow, (4, 9, 15, 9 * i),
                            (i, target.h - 84 + i, target.w - 2*i, 84 - 2*i))
    patch.blit(shadow, target)
    patch.blit(pygame.transform.smoothscale(sprite, target.size), target)
    return patch, bounds.move(FIELD_X, FIELD_Y)


def draw_field_background(screen, stage=0):
    """Детализированный фон северного каменного поля."""
    global _field_texture, _field_texture_size, _field_grid, _field_grid_size
    texture_size = (FIELD_W, FIELD_H, CELL, GRID_COLS, GRID_ROWS)
    if _field_texture is None or _field_texture_size != texture_size:
        _field_texture = get_sprite("map-background.png", (FIELD_W, FIELD_H))
        if _field_texture is None:
            _field_texture = _build_field_texture()
        _field_texture_size = texture_size
    screen.blit(_field_texture, (FIELD_X, FIELD_Y))
    if stage:
        patch = _tavern_patch(stage)
        if patch:
            screen.blit(*patch)

    # Сетка живёт отдельным слоем, потому что внешний фон может быть заменён.
    if _field_grid is None or _field_grid_size != texture_size:
        _field_grid = pygame.Surface((FIELD_W, FIELD_H), pygame.SRCALPHA)
        line = (147, 186, 194, 32)
        for x in range(CELL, FIELD_W, CELL):
            pygame.draw.line(_field_grid, line, (x, 0), (x, FIELD_H))
        for y in range(CELL, FIELD_H, CELL):
            pygame.draw.line(_field_grid, line, (0, y), (FIELD_W, y))
            for x in range(CELL, FIELD_W, CELL):
                pygame.draw.circle(_field_grid, (184, 209, 201, 88), (x, y), 2)
        _field_grid_size = texture_size
    screen.blit(_field_grid, (FIELD_X, FIELD_Y))

    t = pygame.time.get_ticks() / 1000.0

    # Факелы слегка мерцают поверх статичного слоя.
    for index, (torch_gx, torch_gy) in enumerate(_field_torches):
        phase = t * 5.0 + index * 1.7
        pulse = int(5 * math.sin(phase))
        tx = FIELD_X + torch_gx * CELL + CELL // 2
        ty = FIELD_Y + torch_gy * CELL + CELL // 2
        glow = pygame.Surface((90, 90), pygame.SRCALPHA)
        pygame.draw.circle(glow, (213, 104, 45, 16), (45, 45), 32 + pulse)
        pygame.draw.circle(glow, (235, 174, 76, 22), (45, 45), 16 + pulse // 2)
        screen.blit(glow, (tx - 45, ty - 45))
        pygame.draw.polygon(screen, (218, 91, 38),
                            [(tx, ty - 22 - pulse // 3),
                             (tx + 7, ty - 8), (tx, ty - 3),
                             (tx - 7, ty - 8)])
        pygame.draw.polygon(screen, (244, 183, 76),
                            [(tx, ty - 17 - pulse // 4),
                             (tx + 3, ty - 9), (tx, ty - 6),
                             (tx - 3, ty - 9)])






@lru_cache(maxsize=16)
def _waystone(index):
    """Тёмный камень с бронзовой кромкой и четырьмя светлыми засечками."""
    marker = pygame.Surface((CELL, CELL), pygame.SRCALPHA)
    c = CELL // 2
    for radius, color in (
        (24, (5, 11, 16, 145)), (21, (68, 51, 37)), (20, (193, 159, 99)),
        (19, (29, 49, 55)), (16, (68, 107, 110)), (15, (13, 30, 38)),
    ):
        pygame.draw.circle(marker, color, (c, c), radius)
    pygame.draw.arc(marker, (249, 218, 156), (c-20, c-20, 40, 40), 0.6, 2.6)
    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        x, y = c + 20 * dx, c + 20 * dy
        for size, color in ((5, (36, 54, 58)), (3, (143, 226, 218))):
            pygame.draw.polygon(marker, color, [(x, y-size), (x+size, y),
                                                (x, y+size), (x-size, y)])
    number = get_font(18, bold=True).render(str(index), True, (255, 238, 199))
    marker.blit(number, number.get_rect(center=(c, c)))
    return marker


def draw_checkpoints(screen):
    for i, (cx, cy) in enumerate(CHECKPOINTS[1:-1], 1):
        screen.blit(_waystone(i), (FIELD_X + cx * CELL, FIELD_Y + cy * CELL))

def draw_weather_banner(screen, weather_cfg):
    """Показывает плашку активной погоды вверху поля."""
    if not weather_cfg:
        return
    txt = f"Погода: {weather_cfg['name']} — {weather_cfg['desc']}"
    surf = font_small.render(txt, True, weather_cfg.get("color", COLOR_HIGHLIGHT))
    bg = pygame.Surface((surf.get_width() + 20, 26), pygame.SRCALPHA)
    bg.fill((14, 18, 28, 195))
    bx = FIELD_X + (FIELD_W - bg.get_width()) // 2
    by = FIELD_Y + 8
    screen.blit(bg, (bx, by))
    pygame.draw.rect(screen, weather_cfg.get("color", COLOR_BTN_BORDER), (bx, by, bg.get_width(), 26), 1, border_radius=6)
    screen.blit(surf, (bx + 10, by + 5))


def draw_messages(screen, wave_message, wave_message_timer, error_message, error_message_timer):
    """Сообщения."""
    if wave_message_timer > 0:
        msg = font_big.render(wave_message, True, (255, 220, 100))
        screen.blit(msg, msg.get_rect(center=(FIELD_X + FIELD_W // 2, FIELD_Y + 50)))
    if error_message_timer > 0:
        err = font_big.render(error_message, True, COLOR_ERROR)
        screen.blit(err, err.get_rect(center=(FIELD_X + FIELD_W // 2, FIELD_Y + FIELD_H // 2)))

# ============================================================
#  UX: курсор-рука, тултипы, превью радиуса, вспышка, лог волн
# ============================================================
def set_hand_cursor(enabled):
    """Курсор-рука над интерактивными элементами."""
    try:
        pygame.mouse.set_cursor(
            pygame.SYSTEM_CURSOR_HAND if enabled else pygame.SYSTEM_CURSOR_ARROW)
    except Exception:
        pass


def any_hover(mx, my, rect_lists):
    """True, если мышь хотя бы над одним прямоугольником из списков."""
    for rects in rect_lists:
        for r in rects:
            if r.collidepoint((mx, my)):
                return True
    return False


def draw_tower_tooltip(screen, data, level_stats, mx, my, combat_stats=None):
    """Тултип над башней/стеной на поле."""
    lines, color = [], COLOR_TEXT
    if data["type"] == "wall":
        lines = ["Стена", "Блокирует путь врагам"]
    elif data["type"] == "tower":
        stats = combat_stats if combat_stats is not None else level_stats[data["rune"]][data.get("level", 1)]
        color = RUNE_COLORS[data["rune"]]
        lines = [f"{data['rune']} ур.{data.get('level', 1)}",
                 f"Урон: {stats.get('damage', 0)}",
                 f"Радиус: {stats.get('range', 0)}",
                 f"Скор. атаки: {stats.get('attack_speed', 0)}"]
    elif data["type"] == "recipe_tower":
        recipe = combat_stats if combat_stats is not None else RECIPES[data["recipe"]]
        color = recipe["color"]
        lbl = "Урон/сек" if recipe.get("effect") == "aura_damage" else "Урон"
        lines = [recipe["name"],
                 f"{lbl}: {recipe['damage']}",
                 f"Радиус: {recipe['range']}",
                 f"Эффект: {get_effect_short_name(recipe)}"]
    if not lines:
        return

    padding, line_h, width = 8, 18, 200
    height = len(lines) * line_h + padding * 2
    tx, ty = mx + 15, my + 15
    if tx + width > FIELD_X + FIELD_W:
        tx = mx - width - 15
    if ty + height > FIELD_Y + FIELD_H:
        ty = my - height - 15

    bg = pygame.Surface((width, height), pygame.SRCALPHA)
    bg.fill((15, 15, 25, 230))
    screen.blit(bg, (tx, ty))
    pygame.draw.rect(screen, color, (tx, ty, width, height), 1, border_radius=5)
    for i, line in enumerate(lines):
        s = font_small.render(line, True, color if i == 0 else COLOR_TEXT)
        screen.blit(s, (tx + padding, ty + padding + i * line_h))


def draw_range_preview(screen, cell, data, level_stats, combat_stats=None, patron="none"):
    """Пульсирующий круг радиуса при наведении на башню."""
    rng = 0
    if data["type"] == "tower":
        rng = level_stats[data["rune"]][data.get("level", 1)].get("range", 0)
    elif data["type"] == "recipe_tower":
        rng = RECIPES[data["recipe"]]["range"]
    if combat_stats is not None:
        rng = combat_stats.get("range", 0)
    if rng <= 0:
        return
    cx = FIELD_X + (cell[0] + 0.5) * CELL
    cy = FIELD_Y + (cell[1] + 0.5) * CELL
    radius = int(rng * CELL)
    pulse = pygame.time.get_ticks() % 800 / 800.0
    alpha = int(70 - 30 * pulse)
    overlay = pygame.Surface((radius * 2 + 4, radius * 2 + 4), pygame.SRCALPHA)
    pygame.draw.circle(overlay, (255, 255, 255, alpha),
                       (radius + 2, radius + 2), radius, 2)
    pygame.draw.circle(overlay, (255, 255, 255, 12),
                       (radius + 2, radius + 2), radius)
    if patron == "odin":
        pygame.draw.circle(overlay, (130, 195, 255, 145), (radius+2, radius+2), radius, 2)
        draw_odin_range(overlay, radius)
    screen.blit(overlay, (cx - radius - 2, cy - radius - 2))


def draw_tavern_flash(screen, intensity):
    """Вспышка при ударе по таверне: intensity 0..1."""
    if intensity <= 0:
        return
    overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
    overlay.fill((255, 60, 40, int(90 * intensity)))
    screen.blit(overlay, (0, 0))
    tx = FIELD_X + (TAVERN_X + 0.5) * CELL
    ty = FIELD_Y + (TAVERN_Y + 0.5) * CELL
    pygame.draw.circle(screen, (255, 90, 60),
                       (int(tx), int(ty)), int(CELL * (0.6 + 0.5 * (1 - intensity))), 3)

# ============================================================
#  DEBUG-ПАНЕЛЬ (справа, поверх поля по кнопке D)
# ============================================================
def draw_debug_panel(screen, scroll_offset, selected_item):
    """DEBUG-панель — полупрозрачный оверлей в левом верхнем углу,
    поверх пустого отступа: поле и сайдбар не перекрывает."""
    panel_x = DEBUG_X
    panel_y = DEBUG_Y
    panel_w = DEBUG_W
    panel_h = DEBUG_H

    overlay = pygame.Surface((panel_w, panel_h), pygame.SRCALPHA)
    overlay.fill((15, 15, 25, 210))
    screen.blit(overlay, (panel_x, panel_y))
    pygame.draw.rect(screen, (100, 100, 120),
                     (panel_x, panel_y, panel_w, panel_h), 2)

    title = font_big.render("DEBUG", True, (255, 100, 100))
    screen.blit(title, (panel_x + 10, panel_y + 5))

    hint = font_small.render("Клик → выбрать, клик по полю → поставить",
                             True, COLOR_TEXT_DIM)
    screen.blit(hint, (panel_x + 10, panel_y + 35))

    items = []
    for rune_type in RUNE_COLORS:
        for lvl in range(1, 6):
            items.append({
                "kind": "rune",
                "rune": rune_type,
                "level": lvl,
                "label": f"{rune_type} ур.{lvl}",
                "color": RUNE_COLORS[rune_type],
            })

    for rkey, recipe in RECIPES.items():
        items.append({
            "kind": "recipe",
            "rkey": rkey,
            "label": recipe["name"],
            "color": recipe["color"],
        })

    card_h = 40
    card_gap = 3
    list_y_start = panel_y + 60
    visible_h = panel_h - 70

    total_h = len(items) * (card_h + card_gap)
    max_scroll = max(0, total_h - visible_h)

    if scroll_offset < 0:
        scroll_offset = 0
    if scroll_offset > max_scroll:
        scroll_offset = max_scroll

    mx, my = pygame.mouse.get_pos()
    hovered = -1

    for i, item in enumerate(items):
        y = list_y_start + i * (card_h + card_gap) - scroll_offset
        if y + card_h < list_y_start or y > panel_y + panel_h:
            continue

        rect = pygame.Rect(panel_x + 8, y, panel_w - 16, card_h)
        is_hover = rect.collidepoint(mx, my)
        if is_hover:
            hovered = i

        is_selected = (selected_item is not None and
                       selected_item.get("label") == item["label"])

        if is_selected:
            pygame.draw.rect(screen, (80, 120, 80), rect, border_radius=6)
        elif is_hover:
            pygame.draw.rect(screen, (60, 60, 80), rect, border_radius=6)
        else:
            pygame.draw.rect(screen, (40, 40, 55), rect, border_radius=6)

        pygame.draw.rect(screen, item["color"], rect, 2, border_radius=6)

        icon_x = rect.x + 18
        icon_y = rect.centery
        rtype = item.get("type") or (item["label"].split()[0] if item.get("label") else None)
        spr = get_rune_sprite(rtype, (24, 24)) if rtype else None
        if spr:
            screen.blit(spr, spr.get_rect(center=(icon_x, icon_y)))
        else:
            pygame.draw.circle(screen, item["color"], (icon_x, icon_y), 12)
            pygame.draw.circle(screen, (255, 255, 255), (icon_x, icon_y), 12, 2)

        if item["kind"] == "rune":
            inner = str(item["level"])
        else:
            inner = item["label"][0].upper()
        inner_s = font_small.render(inner, True, (255, 255, 255))
        screen.blit(inner_s, inner_s.get_rect(center=(icon_x, icon_y)))

        label_s = font_small.render(item["label"], True, COLOR_TEXT)
        screen.blit(label_s, (rect.x + 40, rect.centery - 7))

    # Полоса прокрутки
    if max_scroll > 0:
        bar_x = panel_x + panel_w - 6
        bar_w = 3
        bar_h = int(visible_h * (visible_h / total_h))
        bar_y = list_y_start + int((scroll_offset / max_scroll) * (visible_h - bar_h))
        pygame.draw.rect(screen, (80, 80, 100),
                         (bar_x, list_y_start, bar_w, visible_h))
        pygame.draw.rect(screen, (150, 150, 180),
                         (bar_x, bar_y, bar_w, bar_h))

    return hovered, items
# ============================================================
#  ПАНЕЛЬ ИНФО (карточка объекта): шапка, статы+эффект,
#  «можно собрать» (иконка+название), кнопки внизу 48x48
# ============================================================
INFO_HEADER_H = 68      # высота шапки
INFO_BTN_SIZE = 48      # размер кнопок внизу
INFO_ROW_H = 24         # высота строки «можно собрать»
INFO_MAX_RECIPES = 6    # сколько строк сборки показываем максимум


def _wrap_small(text, width):
    """Перенос текста по словам под ширину width (font_small)."""
    lines, cur = [], ""
    for word in text.split():
        test = (cur + " " + word).strip()
        if font_small.size(test)[0] <= width:
            cur = test
        else:
            if cur:
                lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines

def _effect_text(obj_type, data, level_stats):
    """Возвращает ('Особый эффект: ...', 'Уточнение') из реестра EFFECT_REGISTRY."""
    if obj_type == "wall":
        return "Особый эффект: стена", "Блокирует путь врагам"
    if obj_type == "tower":
        st = level_stats[data["rune"]][data.get("level", 1)]
        return get_effect_ui_pair(st)
    return get_effect_ui_pair(RECIPES[data["recipe"]])

def draw_target_icon(screen, center, mode, color):
    """Своя картинка на каждый режим прицеливания."""
    cx, cy = center
    if mode == "Ближайший":
        # мишень из колец — «ближайший»
        pygame.draw.circle(screen, color, (cx, cy), 13, 3)
        pygame.draw.circle(screen, color, (cx, cy), 7, 2)
        pygame.draw.circle(screen, color, (cx, cy), 2)
    elif mode == "Сильнейший":
        # гантель — «сильнейший»
        pygame.draw.line(screen, color, (cx - 12, cy - 10), (cx - 12, cy + 10), 4)
        pygame.draw.line(screen, color, (cx + 12, cy - 10), (cx + 12, cy + 10), 4)
        pygame.draw.line(screen, color, (cx - 12, cy), (cx + 12, cy), 4)
    else:
        # прицел — «авто»
        pygame.draw.circle(screen, color, (cx, cy), 13, 3)
        pygame.draw.circle(screen, color, (cx, cy), 3)
        for d0, d1 in ((-20, -8), (8, 20)):
            pygame.draw.line(screen, color, (cx + d0, cy), (cx + d1, cy), 3)
            pygame.draw.line(screen, color, (cx, cy + d0), (cx, cy + d1), 3)


def get_info_buttons():
    """Кнопки внизу панели: удалить и цель."""
    px = STATS_X
    pb = HEIGHT - 10
    y = pb - INFO_BTN_SIZE - 12
    return [
        {"rect": pygame.Rect(px + 16, y, INFO_BTN_SIZE, INFO_BTN_SIZE),
         "text": "Удалить объект", "action": "delete"},
        {"rect": pygame.Rect(px + 16 + INFO_BTN_SIZE + 6, y,
                             INFO_BTN_SIZE, INFO_BTN_SIZE),
         "text": "Цель", "action": "target"},
    ]


def get_info_recipe_rects(num_recipes):
    """Строки «можно собрать»; зона рассчитана на INFO_MAX_RECIPES строк."""
    n = min(num_recipes, INFO_MAX_RECIPES)
    pb = HEIGHT - 10
    y0 = pb - INFO_BTN_SIZE - 12 - 8 - INFO_MAX_RECIPES * INFO_ROW_H - 24
    return [pygame.Rect(STATS_X + 12, y0 + 24 + i * INFO_ROW_H,
                        STATS_W - 24, INFO_ROW_H - 2)
            for i in range(n)]


def get_info_merge_rect():
    """Прямоугольник кнопки слияния 2 одинаковых рун в инфо-панели."""
    pb = HEIGHT - 10
    y0 = pb - INFO_BTN_SIZE - 12 - 8 - INFO_MAX_RECIPES * INFO_ROW_H - 58
    return pygame.Rect(STATS_X + 14, y0, STATS_W - 28, 28)


def draw_info_panel(screen, placed_runes, info_cell, level_stats,
                    available_recipes=None, rune_summary="",
                    aura_bonus=0.0, recipe_stats=None, can_merge=False):
    """Карточка объекта. available_recipes — список ключей рецептов."""
    px = STATS_X
    py = STATS_Y + STATS_H + 8    # зазор: панели не сливаются в одно поле
    pw = STATS_W
    pb = HEIGHT - 10
    mx, my = pygame.mouse.get_pos()

    pygame.draw.rect(screen, COLOR_STATS_BG, (px, py, pw, pb - py))
    pygame.draw.line(screen, COLOR_BTN_BORDER, (px, py), (px, pb))

    if info_cell is None or not placed_runes.get(info_cell):
        h1 = font_small.render("Клик по руне или стене —", True, COLOR_TEXT_DIM)
        h2 = font_small.render("карточка объекта здесь", True, COLOR_TEXT_DIM)
        screen.blit(h1, (px + 16, py + 20))
        screen.blit(h2, (px + 16, py + 40))
        return

    data = placed_runes[info_cell]
    obj_type = data["type"]

    # ---------- Шапка: иконка слева, имя справа ----------
    icon_rect = pygame.Rect(px + 14, py + 12, 44, 44)
    name_main, name_sub, color = "", "", COLOR_TEXT
    spr = None
    if obj_type == "wall":
        spr = get_sprite("wall-moss-v2.png", (40, 40))
        if spr is None:
            spr = get_sprite("wall.png", (40, 40))
        name_main, color = "Стена", COLOR_TEXT
    elif obj_type == "tower":
        spr = get_tower_sprite(data["rune"], (40, 40), data.get("level", 1))
        name_main = data["rune"]
        name_sub = f"ур.{data.get('level', 1)}"
        color = RUNE_COLORS[data["rune"]]
    else:  # recipe_tower
        recipe = RECIPES[data["recipe"]]
        spr = get_tower_sprite(data["recipe"], (40, 40))
        name_main, color = recipe["name"], recipe["color"]

    if spr:
        screen.blit(spr, spr.get_rect(center=icon_rect.center))
    else:
        pygame.draw.circle(screen, color, icon_rect.center, 21)
        pygame.draw.circle(screen, (255, 255, 255), icon_rect.center, 21, 2)

    screen.blit(font_card.render(name_main, True, color),
                (icon_rect.right + 10, py + 14))
    if name_sub:
        screen.blit(font_small.render(name_sub, True, COLOR_TEXT_DIM),
                    (icon_rect.right + 10, py + 38))

    # ---------- Характеристики + эффект ----------
    sy = py + INFO_HEADER_H
    pygame.draw.line(screen, (60, 60, 80), (px, py), (px + pw, py))

    ry = sy + 10
    BUFF_COLOR = (255, 220, 100)
    stats = []
    extra_rows = []

    if obj_type == "tower":
        rune = data["rune"]
        st = level_stats[rune][data.get("level", 1)]
        base = RUNE_STATS[rune][data.get("level", 1)]
        props = RUNE_COMBAT_PROPS.get(rune, {})
        mode = props.get("attack_mode", "projectile")
        school = props.get("damage_school", "physical")

        if "damage" in st and st["damage"] > 0:
            dmg_lbl = "Урон/сек" if mode == "aura" else "Урон"
            stats.append((dmg_lbl, st["damage"], base.get("damage", 0), "add"))

        if mode == "aura":
            extra_rows.append(("Частота", "Постоянно (аура)"))
        else:
            cur_spd = round(st.get("attack_speed", 0) * (1 + aura_bonus), 2)
            base_spd = base.get("attack_speed", 0)
            stats.append(("Скорострельность", cur_spd, base_spd, "pct"))


        if rune != "Альгиз":
            extra_rows.append(("Вид урона", SCHOOL_LABELS.get(school, school)))
        extra_rows.append(("Вид атаки", MODE_LABELS.get(mode, mode)))

    elif obj_type == "recipe_tower":
        rs = (recipe_stats or {}).get(data["recipe"], RECIPES[data["recipe"]])
        base_r = RECIPES[data["recipe"]]
        mode = rs.get("attack_mode", "projectile")
        school = rs.get("damage_school", "physical")

        if rs.get("damage", 0) > 0:
            dmg_lbl = "Урон/сек" if mode == "aura" else "Урон"
            stats.append((dmg_lbl, rs["damage"], base_r["damage"], "add"))

        if mode == "aura":
            extra_rows.append(("Частота", "Постоянно (аура)"))
        else:
            cur_spd = round(rs.get("attack_speed", 0) * (1 + aura_bonus), 2)
            base_spd = base_r.get("attack_speed", 0)
            stats.append(("Скорострельность", cur_spd, base_spd, "pct"))


        extra_rows.append(("Вид урона", SCHOOL_LABELS.get(school, school)))
        extra_rows.append(("Вид атаки", MODE_LABELS.get(mode, mode)))

    for label, val, base_val, kind in stats:
        screen.blit(font_small.render(label, True, COLOR_TEXT_DIM), (px + 16, ry))
        value_text = f"{val:g}" if isinstance(val, (int, float)) else str(val)
        sv = font_small.render(value_text, True, COLOR_TEXT)
        screen.blit(sv, (px + pw - 16 - sv.get_width(), ry))
        if isinstance(val, (int, float)) and abs(val - base_val) > 1e-9:
            if kind == "pct" and base_val:
                delta_txt = f"{(val / base_val - 1) * 100:+.0f}%"
            else:
                delta_txt = f"{val - base_val:+g}"
            bs = font_small.render(delta_txt, True, BUFF_COLOR)
            screen.blit(bs, (px + pw - 22 - sv.get_width() - bs.get_width(), ry))
        ry += 21

    for label, text_val in extra_rows:
        screen.blit(font_small.render(label, True, COLOR_TEXT_DIM), (px + 16, ry))
        sv = font_small.render(str(text_val), True, COLOR_TEXT)
        screen.blit(sv, (px + pw - 16 - sv.get_width(), ry))
        ry += 21

    ry += 8
    pygame.draw.line(screen, (60, 60, 80), (px + 14, ry), (px + pw - 14, ry))
    ry += 10
    eff_title, eff_desc = _effect_text(obj_type, data, level_stats)
    screen.blit(font_small.render(eff_title, True, color), (px + 16, ry))
    ry += 22
    for line in _wrap_small(eff_desc, pw - 32):
        screen.blit(font_small.render(line, True, COLOR_TEXT), (px + 16, ry))
        ry += 18

    # ---------- Кнопка слияния 2 одинаковых рун в следующий уровень ----------
    if can_merge and obj_type == "tower":
        mrect = get_info_merge_rect()
        mhover = mrect.collidepoint((mx, my))
        pygame.draw.rect(screen, (65, 95, 70) if mhover else (45, 70, 52), mrect, border_radius=6)
        pygame.draw.rect(screen, (140, 230, 150), mrect, 1, border_radius=6)
        next_lvl = data.get("level", 1) + 1
        mtxt = font_small.render(f"▲ Слить 2 руны → ур.{next_lvl}", True, (220, 255, 220))
        screen.blit(mtxt, mtxt.get_rect(center=mrect.center))

    # ---------- «Можно собрать»: линия-разделитель, зона на INFO_MAX_RECIPES строк ----------
    recipes = list(available_recipes or [])[:INFO_MAX_RECIPES]
    rect_list = get_info_recipe_rects(len(recipes))
    zone_top = rect_list[0].top - 24 if rect_list else \
        (pb - INFO_BTN_SIZE - 12 - 8 - INFO_MAX_RECIPES * INFO_ROW_H - 24)

    pygame.draw.line(screen, (60, 60, 80), (px + 14, zone_top),
                     (px + pw - 14, zone_top))
    screen.blit(font_small.render("Можно собрать:", True, COLOR_TEXT_DIM),
                (px + 16, zone_top + 5))

    if not recipes:
        screen.blit(font_small.render("— пока ничего", True, COLOR_TEXT_DIM),
                    (px + 16, zone_top + 32))

    for i, rkey in enumerate(recipes):
        r = RECIPES[rkey]
        rect = rect_list[i]
        hover = rect.collidepoint((mx, my))
        if hover:
            pygame.draw.rect(screen, (55, 55, 75), rect, border_radius=5)
        cy = rect.centery
        spr = get_tower_sprite(rkey, (22, 22))
        screen.blit(spr, spr.get_rect(center=(px + 26, cy)))
        nm = font_small.render(r["name"], True, COLOR_TEXT)
        screen.blit(nm, (px + 44, cy - nm.get_height() // 2))
        if hover:
            tip_lines = [r["name"],
                         f"Урон: {r['damage']}   Радиус: {r['range']}",
                         f"Эффект: {_effect_text('recipe_tower', {'recipe': rkey}, level_stats)[0]}"]
            th = len(tip_lines) * 18 + 12
            tw = max(font_small.size(t)[0] for t in tip_lines) + 14
            tx = min(px + pw - tw - 4, mx + 12)
            ty = my - th - 8 if my - th - 8 > py else my + 12
            tbg = pygame.Surface((tw, th), pygame.SRCALPHA)
            tbg.fill((15, 15, 25, 235))
            screen.blit(tbg, (tx, ty))
            pygame.draw.rect(screen, r["color"], (tx, ty, tw, th), 1, border_radius=5)
            for k, t in enumerate(tip_lines):
                ts = font_small.render(t, True,
                                       r["color"] if k == 0 else COLOR_TEXT)
                screen.blit(ts, (tx + 7, ty + 6 + k * 18))

    # ---------- Кнопки внизу: удалить, цель, слоты на будущее ----------
    for btn in get_info_buttons():
        rect = btn["rect"]
        enabled = True
        if btn["action"] == "target":
            enabled = obj_type in ("tower", "recipe_tower")
        hover = enabled and rect.collidepoint((mx, my))
        pygame.draw.rect(screen, COLOR_BTN_HOVER if hover else COLOR_BTN_BG,
                         rect, border_radius=8)
        pygame.draw.rect(screen, COLOR_BTN_BORDER if enabled else (80, 80, 90),
                         rect, 1, border_radius=8)
        cx, cy = rect.center
        if not enabled:
            icol = (110, 110, 120)
        elif btn["action"] == "delete":
            icol = (230, 90, 90)
        else:
            icol = (120, 200, 255)
        if btn["action"] == "delete":
            pygame.draw.line(screen, icol, (cx - 12, cy - 12), (cx + 12, cy + 12), 4)
            pygame.draw.line(screen, icol, (cx - 12, cy + 12), (cx + 12, cy - 12), 4)
        else:
            draw_target_icon(screen, (cx, cy), data.get("target_mode", "Авто"), icol)
        if hover:
            tip = btn["text"]
            if btn["action"] == "target" and enabled:
                tip = f"Цель: {data.get('target_mode', 'Авто')} (клик — сменить)"
            ts = font_small.render(tip, True, COLOR_TEXT)
            tw = ts.get_width() + 12
            tx = min(px + pw - tw - 4, rect.left)
            ty = rect.top - 28
            tbg = pygame.Surface((tw, 24), pygame.SRCALPHA)
            tbg.fill((15, 15, 25, 235))
            screen.blit(tbg, (tx, ty))
            screen.blit(ts, (tx + 6, ty + 4))

    # три пунктирных слота под будущие кнопки (поменьше, чтобы влезали)
    slot_x = px + 16 + 2 * (INFO_BTN_SIZE + 6)
    slot_y = pb - INFO_BTN_SIZE - 12 + 4
    for i in range(3):
        r = pygame.Rect(slot_x + i * 46, slot_y, 40, INFO_BTN_SIZE - 8)
        step = 8
        for x in range(r.left, r.right - 4, step):
            pygame.draw.line(screen, (70, 70, 90), (x, r.top),
                             (min(x + 4, r.right), r.top), 2)
            pygame.draw.line(screen, (70, 70, 90), (x, r.bottom),
                             (min(x + 4, r.right), r.bottom), 2)
        for y2 in range(r.top, r.bottom - 4, step):
            pygame.draw.line(screen, (70, 70, 90), (r.left, y2),
                             (r.left, min(y2 + 4, r.bottom)), 2)
            pygame.draw.line(screen, (70, 70, 90), (r.right, y2),
                             (r.right, min(y2 + 4, r.bottom)), 2)
