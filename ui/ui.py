# ============================================================
#  UI.PY — интерфейс игры Ale & Runes
#  Версия 0.18.0 — раскладка по шаблону
# ============================================================

import math
import random
import pygame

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
        {"rect": pygame.Rect(start_x, btn_y, 90, btn_h), "text": "Старт", "action": "start"},
        {"rect": pygame.Rect(start_x + 100, btn_y, 60, btn_h), "text": "x1", "action": "speed"},
        {"rect": pygame.Rect(start_x + 170, btn_y, 60, btn_h), "text": "⚙", "action": "settings"},
    ]


def draw_hud_top(screen, game_state):
    """Верхний HUD."""
    pygame.draw.rect(screen, COLOR_HUD_BG, (0, 0, WIDTH, HUD_TOP))
    pygame.draw.line(screen, (48, 57, 69), (0, 0), (WIDTH, 0))
    pygame.draw.line(screen, (16, 21, 29), (0, HUD_TOP - 3), (WIDTH, HUD_TOP - 3), 2)
    pygame.draw.line(screen, COLOR_BTN_BORDER, (0, HUD_TOP - 1), (WIDTH, HUD_TOP - 1))

    mx, my = pygame.mouse.get_pos()
    hovered = -1

    for i, btn in enumerate(get_hud_buttons()):
        rect = btn["rect"]
        is_hover = rect.collidepoint(mx, my)
        if is_hover:
            hovered = i

        shadow = rect.move(0, 2)
        pygame.draw.rect(screen, (13, 17, 24), shadow, border_radius=5)

        if btn["action"] == "start":
            if game_state.get("can_start", False):
                color = COLOR_BTN_START_HOVER if is_hover else COLOR_BTN_START
                text_color = (20, 40, 20)
            else:
                color = COLOR_BTN_DISABLED
                text_color = (120, 120, 130)
            pygame.draw.rect(screen, color, rect, border_radius=5)
            pygame.draw.rect(screen, COLOR_BTN_BORDER, rect, 2, border_radius=5)
            pygame.draw.line(screen, (145, 153, 135), (rect.left + 5, rect.top + 2), (rect.right - 5, rect.top + 2))
            txt = font_btn.render("Старт", True, text_color)
            screen.blit(txt, txt.get_rect(center=rect.center))
            continue

        if is_hover:
            pygame.draw.rect(screen, COLOR_BTN_HOVER, rect, border_radius=5)
        else:
            pygame.draw.rect(screen, COLOR_BTN_BG, rect, border_radius=5)
        pygame.draw.rect(screen, COLOR_BTN_BORDER, rect, 2, border_radius=5)
        pygame.draw.line(screen, (94, 103, 113), (rect.left + 5, rect.top + 2), (rect.right - 5, rect.top + 2))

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
        txt = font_btn.render(txt_str, True, COLOR_BTN_TEXT)
        screen.blit(txt, txt.get_rect(center=rect.center))

    wave_text = font_big.render(
        f"Волна: {game_state.get('wave_number', 0)} / {game_state.get('max_waves', 10)}",
        True, COLOR_TEXT
    )
    screen.blit(wave_text, wave_text.get_rect(center=(FIELD_AREA_W // 2, HUD_TOP // 2)))
    return hovered


# ============================================================
#  СТАТИСТИКА (справа сверху)
# ============================================================
def draw_stats_panel(screen, damage_stats, recipe_damage_stats, total_damage):
    """Статистика урона — правая колонка сверху."""
    panel_x = STATS_X
    panel_y = STATS_Y

    pygame.draw.rect(screen, COLOR_STATS_BG, (panel_x, panel_y, STATS_W, STATS_H))
    pygame.draw.line(screen, COLOR_BTN_BORDER,
                     (panel_x, panel_y), (panel_x, panel_y + STATS_H))

    title = font_big.render("Статистика урона", True, COLOR_TEXT)
    screen.blit(title, title.get_rect(center=(panel_x + STATS_W // 2, panel_y + 20)))
    pygame.draw.line(screen, (60, 60, 80),
                     (panel_x + 10, panel_y + 40),
                     (panel_x + STATS_W - 10, panel_y + 40))

    sources = []
    for rune, dmg in damage_stats.items():
        if dmg > 0:
            sources.append((rune, dmg, RUNE_COLORS[rune]))
    for rkey, dmg in recipe_damage_stats.items():
        if dmg > 0:
            r = RECIPES[rkey]
            sources.append((r["name"], dmg, r["color"]))

    sources.sort(key=lambda x: x[1], reverse=True)
    max_dmg = max((s[1] for s in sources), default=1)

    y = panel_y + 55
    row_h = 40
    for name, dmg, color in sources[:8]:
        screen.blit(font_small.render(name, True, color), (panel_x + 15, y))
        dmg_txt = f"{int(dmg):,}".replace(",", " ")
        dsurf = font_small.render(dmg_txt, True, COLOR_TEXT)
        screen.blit(dsurf, dsurf.get_rect(topright=(panel_x + STATS_W - 15, y)))

        bar_x = panel_x + 15
        bar_y = y + 18
        bar_w = STATS_W - 30
        bar_h = 10
        pygame.draw.rect(screen, (50, 50, 65), (bar_x, bar_y, bar_w, bar_h), border_radius=3)
        ratio = dmg / max_dmg
        pygame.draw.rect(screen, color, (bar_x, bar_y, int(bar_w * ratio), bar_h), border_radius=3)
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
def get_hand_rect(index):
    return pygame.Rect(HAND_X + 11, HAND_Y + 50 + index * 105, 100, 91)


def draw_hand(screen, hand_runes, selected_index, walls_placed, MAX_WALLS,
              tower_placed, wave_in_progress, wave_number=0, tower_count=0):
    """Вертикальная панель руки слева."""
    pygame.draw.rect(screen, COLOR_UI_BG, (HAND_X, HAND_Y, HAND_W, HAND_H))
    pygame.draw.line(screen, COLOR_GRID, (HAND_W - 1, HAND_Y),
                     (HAND_W - 1, HAND_Y + HAND_H), 2)

    screen.blit(font_small.render("Рука", True, COLOR_TEXT), (HAND_X + 10, HAND_Y + 6))
    screen.blit(font_small.render("ЛКМ — выбрать", True, COLOR_TEXT_DIM),
                (HAND_X + 10, HAND_Y + 24))

    for i, rune in enumerate(hand_runes):
        x = HAND_X + 45                    # центр слота по X
        y = HAND_Y + 50 + i * 105          # верх слота
        color = RUNE_COLORS[rune["type"]]

        slot = get_hand_rect(i)
        pygame.draw.rect(screen, COLOR_CARD_HOVER if i == selected_index else COLOR_CARD_BG,
                         slot, border_radius=8)
        pygame.draw.rect(screen, COLOR_HIGHLIGHT if i == selected_index else COLOR_BTN_BORDER,
                         slot, 2, border_radius=8)

        spr = get_tower_sprite(rune["type"], (56, 56), rune["level"])
        if spr:
            screen.blit(spr, spr.get_rect(center=(x, y + 38)))
        else:
            pygame.draw.circle(screen, color, (x, y + 38), 28)
            pygame.draw.circle(screen, (255, 255, 255), (x, y + 38), 28, 2)

        name = font_small.render(f"{rune['type']} {rune['level']}", True, COLOR_TEXT)
        screen.blit(name, name.get_rect(center=(x + 16, y + 78)))

    # Статус башни и стен — в самом низу панели
    status_y = HAND_Y + HAND_H - 80
    tower_status = "1/1" if tower_placed else "0/1"
    tower_label = "Башня до старта:" if wave_number == 0 else "Новая башня:"
    screen.blit(font_small.render(f"{tower_label} {tower_status}", True, COLOR_TEXT),
                (HAND_X + 10, status_y))
    screen.blit(font_small.render(f"Стены: {walls_placed}/{MAX_WALLS}", True, COLOR_TEXT),
                (HAND_X + 10, status_y + 20))

    if wave_in_progress:
        hint = font_small.render("Волна идёт...", True, (255, 200, 100))
    elif tower_placed:
        hint = font_small.render("Жми «Старт»!", True, (150, 255, 150))
    elif tower_placed:
        hint = font_small.render("Жми «Старт»!", True, (150, 255, 150))
    else:
        hint = font_small.render("ПКМ — стена", True, COLOR_TEXT)
    screen.blit(hint, (HAND_X + 10, status_y + 40))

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
        name, desc, func, ctype, amount = card
        rect = get_card_rect(i)
        x, y, card_w = rect.x, rect.y, rect.w

        if rect.collidepoint(mx, my):
            hovered = i
            pygame.draw.rect(screen, COLOR_CARD_HOVER, rect, border_radius=10)
        else:
            pygame.draw.rect(screen, COLOR_CARD_BG, rect, border_radius=10)
        pygame.draw.rect(screen, COLOR_HIGHLIGHT if rect.collidepoint(mx, my)
                         else COLOR_CARD_BORDER, rect, 3, border_radius=10)
        pygame.draw.rect(screen, COLOR_BTN_BORDER, rect.inflate(-12, -12), 1, border_radius=6)
        pygame.draw.line(screen, COLOR_BTN_BORDER, (x + 20, y + 78),
                         (x + card_w - 20, y + 78), 1)

        ns = font_card.render(name, True, COLOR_HIGHLIGHT)
        screen.blit(ns, ns.get_rect(center=(x + card_w // 2, y + 30)))

        type_text = "Навсегда" if ctype == "permanent" else "Сейчас"
        ts = font_small.render(type_text, True, COLOR_TEXT_DIM)
        screen.blit(ts, ts.get_rect(center=(x + card_w // 2, y + 60)))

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
def get_available_runes_in_game(hand_runes, placed_runes):
    result = set()
    for r in hand_runes:
        result.add(r["type"])
    for data in placed_runes.values():
        if data["type"] == "tower":
            result.add(data["rune"])
    return result


def get_recipes_back_button():
    btn_w, btn_h = 120, 40
    x = WIDTH - btn_w - 20
    y = 20
    return {"rect": pygame.Rect(x, y, btn_w, btn_h), "text": "Назад", "action": "back"}


def draw_recipes_overlay(screen, hand_runes, placed_runes, get_recipe_cells_func):
    overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
    overlay.fill((0, 0, 0, 200))
    screen.blit(overlay, (0, 0))

    title = font_huge.render("КНИГА РЕЦЕПТОВ", True, COLOR_HIGHLIGHT)
    screen.blit(title, title.get_rect(center=(WIDTH // 2, 40)))

    hint = font_small.render("ESC — закрыть. Игра не останавливается.", True, COLOR_TEXT_DIM)
    screen.blit(hint, hint.get_rect(center=(WIDTH // 2, 75)))

    available_runes = get_available_runes_in_game(hand_runes, placed_runes)
    mx, my = pygame.mouse.get_pos()
    hovered_recipe = None

    y = 110
    row_h = 50
    for rkey, recipe in RECIPES.items():
        cells = get_recipe_cells_func(rkey, placed_runes)
        can_build = len(cells) == len(recipe["rune_types"])

        row_rect = pygame.Rect(45, y - 5, 800, row_h - 4)
        pygame.draw.rect(screen, COLOR_CARD_HOVER if row_rect.collidepoint(mx, my)
                         else COLOR_CARD_BG, row_rect, border_radius=5)
        pygame.draw.rect(screen, COLOR_HIGHLIGHT if can_build else COLOR_BTN_BORDER,
                         row_rect, 1, border_radius=5)

        spr = get_tower_sprite(rkey, (38, 38))
        screen.blit(spr, spr.get_rect(center=(70, y + 18)))
        name_surf = font_card.render(recipe["name"], True, recipe["color"])
        name_rect = name_surf.get_rect(topleft=(98, y - 1))
        screen.blit(name_surf, name_rect)
        availability = "Можно собрать" if can_build else "Пока недоступно"
        screen.blit(font_small.render(availability, True,
                                      COLOR_HIGHLIGHT if can_build else COLOR_TEXT_DIM),
                    (98, y + 22))

        rune_counts = {}
        for rt in recipe["rune_types"]:
            rune_counts[rt] = rune_counts.get(rt, 0) + 1
        rune_text = "  ".join(f"{rt} ×{cnt}" for rt, cnt in rune_counts.items())
        lvl = recipe.get("rune_level", 1)
        full_text = f"{rune_text}  (ур.{lvl})"

        text_surf = font_mid.render(full_text, True, COLOR_TEXT)
        screen.blit(text_surf, (300, y + 3))

        icon_x = 700
        for rt in recipe["rune_types"]:
            spr = get_tower_sprite(rt, (22, 22), lvl)
            if spr:
                screen.blit(spr, spr.get_rect(center=(icon_x, y + 12)))
            else:
                pygame.draw.circle(screen, RUNE_COLORS[rt], (icon_x, y + 12), 10)
            if rt in available_runes:
                pygame.draw.circle(screen, COLOR_HIGHLIGHT, (icon_x, y + 12), 13, 2)
            icon_x += 30


        if row_rect.collidepoint(mx, my):
            hovered_recipe = rkey

        y += row_h

    pygame.draw.line(screen, COLOR_BTN_BORDER, (50, y), (WIDTH - 50, y))

    back_btn = get_recipes_back_button()
    back_rect = back_btn["rect"]
    is_hover_back = back_rect.collidepoint(mx, my)

    if is_hover_back:
        pygame.draw.rect(screen, COLOR_BTN_HOVER, back_rect, border_radius=6)
    else:
        pygame.draw.rect(screen, COLOR_BTN_BG, back_rect, border_radius=6)
    pygame.draw.rect(screen, COLOR_BTN_BORDER, back_rect, 2, border_radius=6)
    back_txt = font_mid.render(back_btn["text"], True, COLOR_BTN_TEXT)
    screen.blit(back_txt, back_txt.get_rect(center=back_rect.center))

    if hovered_recipe is not None:
        draw_recipe_tooltip(screen, hovered_recipe, mx, my)

    return hovered_recipe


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


def draw_end_screen(screen, win, wave_number, max_waves, tavern_hp, max_tavern_hp,
                    damage_stats, recipe_damage_stats, total_damage):
    overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
    overlay.fill((0, 0, 0, 220))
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
       # --- Разбор забега: волна прорыва + топ-3 башни по урону ---
    if not win:
        breach = font_mid.render(f"Таверна пала на волне: {wave_number}",
                                 True, (230, 120, 120))
        screen.blit(breach, breach.get_rect(center=(WIDTH // 2, 245)))
    sources = []

    for rune, dmg in damage_stats.items():
        if dmg > 0:
            sources.append((rune, int(dmg), RUNE_COLORS[rune]))
    for rkey, dmg in recipe_damage_stats.items():
        if dmg > 0:
            r = RECIPES[rkey]
            sources.append((r["name"], int(dmg), r["color"]))
    sources.sort(key=lambda x: x[1], reverse=True)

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
def draw_field_background(screen):
    """Детализированный фон северного каменного поля."""
    global _field_texture, _field_texture_size, _field_grid, _field_grid_size
    texture_size = (FIELD_W, FIELD_H, CELL, GRID_COLS, GRID_ROWS)
    if _field_texture is None or _field_texture_size != texture_size:
        _field_texture = get_sprite("map-background.png", (FIELD_W, FIELD_H))
        if _field_texture is None:
            _field_texture = _build_field_texture()
        _field_texture_size = texture_size
    screen.blit(_field_texture, (FIELD_X, FIELD_Y))

    # Сетка живёт отдельным слоем, потому что внешний фон может быть заменён.
    if _field_grid is None or _field_grid_size != texture_size:
        _field_grid = pygame.Surface((FIELD_W, FIELD_H), pygame.SRCALPHA)
        for i in range(GRID_COLS + 1):
            x = i * CELL
            pygame.draw.line(_field_grid, (6, 12, 21, 145), (x, 0), (x, FIELD_H), 2)
            if i < GRID_COLS:
                pygame.draw.line(_field_grid, (139, 165, 181, 72), (x + 1, 0),
                                 (x + 1, FIELD_H), 1)
        for i in range(GRID_ROWS + 1):
            y = i * CELL
            pygame.draw.line(_field_grid, (6, 12, 21, 145), (0, y), (FIELD_W, y), 2)
            if i < GRID_ROWS:
                pygame.draw.line(_field_grid, (139, 165, 181, 72), (0, y + 1),
                                 (FIELD_W, y + 1), 1)
        _field_grid_size = texture_size
    screen.blit(_field_grid, (FIELD_X, FIELD_Y))

    # Живое северное сияние остаётся только атмосферным слоем и не забивает поле.
    t = pygame.time.get_ticks() / 1000.0
    aurora = pygame.Surface((FIELD_W, 185), pygame.SRCALPHA)
    for wave, color in enumerate(((92, 181, 151), (87, 142, 205), (143, 91, 183))):
        points = []
        for x in range(0, FIELD_W + 10, 10):
            y = 30 + wave * 28 + int(13 * math.sin(x / 115 + t + wave))
            points.append((x, y))
        pygame.draw.lines(aurora, (*color, 32), False, points, 18)
        pygame.draw.lines(aurora, (*color, 58), False, points, 2)
    screen.blit(aurora, (FIELD_X, FIELD_Y))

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



def draw_snow(screen):
    """Падающий снег на поле."""
    import random

    # Используем time для анимации
    t = pygame.time.get_ticks() / 1000.0

    # Фиксированные снежинки (seed)
    preview_rng = random.Random(123)   # локальный генератор — глобальный не трогаем
    for _ in range(50):
        sx = preview_rng.randint(FIELD_X, FIELD_X + FIELD_W)
        base_y = preview_rng.randint(0, FIELD_H)
        speed = preview_rng.uniform(20, 60)
        # Снежинка падает сверху вниз, зацикливается
        sy = FIELD_Y + int((base_y + t * speed) % FIELD_H)
        # Размер от 1 до 2
        size = preview_rng.choice([1, 1, 2])
        pygame.draw.circle(screen, (200, 200, 220), (sx, sy), size)


def draw_checkpoints(screen):
    """Контрольные точки."""
    font_cp = get_font(18, bold=True)
    marker = pygame.Surface((CELL, CELL), pygame.SRCALPHA)
    center = (CELL // 2, CELL // 2)
    pygame.draw.circle(marker, (12, 35, 44, 150), center, CELL // 3)
    pygame.draw.circle(marker, (102, 202, 202, 190), center, CELL // 3, 2)
    pygame.draw.circle(marker, (180, 226, 218, 100), center, CELL // 3 - 4, 1)

    for i, (cx, cy) in enumerate(CHECKPOINTS):
        if i == 0 or i == len(CHECKPOINTS) - 1:
            continue
        px = FIELD_X + cx * CELL
        py = FIELD_Y + cy * CELL
        screen.blit(marker, (px, py))
        center_x = px + CELL // 2
        center_y = py + CELL // 2
        num_surf = font_cp.render(str(i), True, (255, 255, 255))
        screen.blit(num_surf, num_surf.get_rect(center=(center_x, center_y)))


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


def draw_tower_tooltip(screen, data, level_stats, mx, my):
    """Тултип над башней/стеной на поле."""
    lines, color = [], COLOR_TEXT
    if data["type"] == "wall":
        lines = ["Стена", "Блокирует путь врагам"]
    elif data["type"] == "tower":
        stats = level_stats[data["rune"]][data.get("level", 1)]
        color = RUNE_COLORS[data["rune"]]
        lines = [f"{data['rune']} ур.{data.get('level', 1)}",
                 f"Урон: {stats.get('damage', 0)}",
                 f"Радиус: {stats.get('range', 0)}",
                 f"Скор. атаки: {stats.get('attack_speed', 0)}"]
    elif data["type"] == "recipe_tower":
        recipe = RECIPES[data["recipe"]]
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


def draw_range_preview(screen, cell, data, level_stats):
    """Пульсирующий круг радиуса при наведении на башню."""
    rng = 0
    if data["type"] == "tower":
        rng = level_stats[data["rune"]][data.get("level", 1)].get("range", 0)
    elif data["type"] == "recipe_tower":
        rng = RECIPES[data["recipe"]]["range"]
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


def draw_wave_log(screen, entries):
    """Итоги последних волн — слева сверху поля."""
    if not entries:
        return
    y = FIELD_Y + 8
    for line in entries[-4:]:
        s = font_small.render(line, True, (200, 210, 230))
        bg = pygame.Surface((s.get_width() + 10, 20), pygame.SRCALPHA)
        bg.fill((10, 12, 22, 140))
        screen.blit(bg, (FIELD_X + 6, y - 3))
        screen.blit(s, (FIELD_X + 11, y))
        y += 22


def draw_next_wave_banner(screen, text):
    """«Далее: 8 драугров, 4 волка» — под HUD, над рукой."""
    if not text:
        return
    s = font_small.render(f"Далее: {text}", True, (255, 220, 100))
    bg = pygame.Surface((s.get_width() + 16, 24), pygame.SRCALPHA)
    bg.fill((15, 18, 30, 180))
    bx = HAND_X + (HAND_W - bg.get_width()) // 2
    if bx < 2:
        bx = 2
    screen.blit(bg, (bx, HUD_TOP + 10))
    screen.blit(s, (bx + 8, HUD_TOP + 13))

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
#  ЭКРАН «ПОДГОТОВКА»
# ============================================================
def get_prepare_buttons():
    """Кнопки главного меню."""
    btn_w = 320
    btn_h = 65
    gap = 18
    start_y = HEIGHT // 2 - 130
    start_x = WIDTH // 2 - btn_w // 2
    return [
        {"rect": pygame.Rect(start_x, start_y, btn_w, btn_h), "text": "Начать забег", "action": "start_run"},
        {"rect": pygame.Rect(start_x, start_y + btn_h + gap, btn_w, btn_h), "text": "Лавка", "action": "shop"},
        {"rect": pygame.Rect(start_x, start_y + (btn_h + gap) * 2, btn_w, btn_h), "text": "Настройки", "action": "settings"},
        {"rect": pygame.Rect(start_x, start_y + (btn_h + gap) * 3, btn_w, btn_h), "text": "Выход", "action": "quit"},
    ]


def draw_prepare_screen(screen, silver):
    """Главное меню (Подготовка) — красивое, с программным фоном."""
    import math
    import random

    # --- Фон: градиент (ночное небо) ---
    for y in range(HEIGHT):
        # От тёмно-синего сверху до почти чёрного снизу
        r = int(15 + 10 * (y / HEIGHT))
        g = int(20 + 15 * (y / HEIGHT))
        b = int(40 + 30 * (y / HEIGHT))
        pygame.draw.line(screen, (r, g, b), (0, y), (WIDTH, y))

    # --- Звёзды (статичные, но с разной яркостью) ---
    # Используем time для мерцания
    t = pygame.time.get_ticks() / 1000.0
    random.seed(42)  # Фиксированный seed — звёзды всегда на тех же местах
    for _ in range(80):
        sx = random.randint(0, WIDTH)
        sy = random.randint(0, HEIGHT // 2)
        brightness = int(150 + 100 * math.sin(t * 2 + sx))
        brightness = max(80, min(255, brightness))
        pygame.draw.circle(screen, (brightness, brightness, brightness), (sx, sy), 1)

    # --- Луна (круг сверху справа) ---
    moon_x = WIDTH - 200
    moon_y = 150
    pygame.draw.circle(screen, (168, 181, 178), (moon_x, moon_y), 60)
    pygame.draw.circle(screen, (148, 164, 164), (moon_x - 15, moon_y - 10), 15)
    pygame.draw.circle(screen, (148, 164, 164), (moon_x + 20, moon_y + 15), 10)
    pygame.draw.circle(screen, (148, 164, 164), (moon_x - 5, moon_y + 25), 8)

    # --- Заголовок: ALE & RUNES ---
    # Тень
    title_shadow = font_huge.render("ALE & RUNES", True, (0, 0, 0))
    screen.blit(title_shadow, title_shadow.get_rect(center=(WIDTH // 2 + 3, 120 + 3)))
    # Основной текст
    title = font_huge.render("ALE & RUNES", True, COLOR_HIGHLIGHT)
    screen.blit(title, title.get_rect(center=(WIDTH // 2, 120)))

    # --- Подзаголовок ---
    sub = font_big.render("Защити таверну от тварей", True, (200, 200, 220))
    screen.blit(sub, sub.get_rect(center=(WIDTH // 2, 175)))

    # --- Декоративная линия ---
    line_w = 400
    pygame.draw.line(screen, COLOR_BTN_BORDER,
                     (WIDTH // 2 - line_w // 2, 205),
                     (WIDTH // 2 + line_w // 2, 205), 2)

    # --- Серебро ---
    silver_text = font_big.render(f"Серебро: {int(silver)}", True, COLOR_HIGHLIGHT)
    # Фон под серебро
    silver_rect = silver_text.get_rect(topleft=(30, 30))
    bg_rect = silver_rect.inflate(30, 20)
    pygame.draw.rect(screen, COLOR_UI_BG, bg_rect, border_radius=8)
    pygame.draw.rect(screen, COLOR_BTN_BORDER, bg_rect, 2, border_radius=8)
    screen.blit(silver_text, silver_rect)

    # --- Кнопки ---
    mx, my = pygame.mouse.get_pos()
    hovered = -1

    for i, btn in enumerate(get_prepare_buttons()):
        rect = btn["rect"]
        is_hover = rect.collidepoint(mx, my)

        if is_hover:
            hovered = i
            # Подсвеченная кнопка — яркая
            pygame.draw.rect(screen, COLOR_BTN_HOVER, rect, border_radius=10)
            pygame.draw.rect(screen, COLOR_HIGHLIGHT, rect, 3, border_radius=10)
        else:
            # Обычная кнопка — тёмная
            pygame.draw.rect(screen, COLOR_BTN_BG, rect, border_radius=10)
            pygame.draw.rect(screen, COLOR_BTN_BORDER, rect, 2, border_radius=10)

        # Тень текста
        txt_shadow = font_big.render(btn["text"], True, (0, 0, 0))
        screen.blit(txt_shadow, txt_shadow.get_rect(center=(rect.centerx + 2, rect.centery + 2)))

        # Текст кнопки
        txt = font_big.render(btn["text"], True, COLOR_BTN_TEXT)
        screen.blit(txt, txt.get_rect(center=rect.center))

    return hovered

# ============================================================
#  ЭКРАН «ЛАВКА»
# ============================================================
def get_shop_upgrade_rects(num_upgrades):
    card_w = 500
    card_h = 90
    gap = 15
    start_x = WIDTH // 2 - card_w // 2
    start_y = 150
    rects = []
    for i in range(num_upgrades):
        rects.append(pygame.Rect(start_x, start_y + i * (card_h + gap), card_w, card_h))
    return rects


def get_shop_back_button():
    btn_w, btn_h = 160, 50
    x = WIDTH // 2 - btn_w // 2
    y = HEIGHT - 80
    return {"rect": pygame.Rect(x, y, btn_w, btn_h), "text": "Назад", "action": "back"}


def draw_shop_screen(screen, save_data, upgrades_list, get_price_func):
    screen.fill(COLOR_BG)

    title = font_huge.render("ЛАВКА", True, COLOR_HIGHLIGHT)
    screen.blit(title, title.get_rect(center=(WIDTH // 2, 40)))

    hint = font_card.render("ESC — назад в подготовку", True, COLOR_TEXT_DIM)
    screen.blit(hint, hint.get_rect(center=(WIDTH // 2, 80)))

    silver_text = font_big.render(f"Серебро: {int(save_data['silver'])}", True, COLOR_HIGHLIGHT)
    screen.blit(silver_text, silver_text.get_rect(topright=(WIDTH - 20, 30)))

    rects = get_shop_upgrade_rects(len(upgrades_list))
    mx, my = pygame.mouse.get_pos()
    hovered = -1

    for i, (ukey, rect) in enumerate(zip(upgrades_list, rects)):
        from game.core.game_rules import UPGRADES
        upgrade = UPGRADES[ukey]
        current_level = save_data["upgrades"].get(ukey, 0)
        max_level = upgrade["max_level"]
        price = get_price_func(save_data, ukey)
        is_maxed = (price is None)
        can_afford = (not is_maxed) and (save_data["silver"] >= price)
        is_hover = rect.collidepoint(mx, my)
        if is_hover:
            hovered = i

        if is_maxed:
            bg_color = (42, 59, 52)
        elif can_afford:
            bg_color = COLOR_CARD_HOVER if is_hover else COLOR_CARD_BG
        else:
            bg_color = COLOR_UI_BG

        pygame.draw.rect(screen, bg_color, rect, border_radius=8)
        pygame.draw.rect(screen, COLOR_BTN_BORDER, rect, 2, border_radius=8)

        icon_center = (rect.x + 43, rect.centery)
        pygame.draw.circle(screen, (29, 42, 48), icon_center, 22)
        pygame.draw.circle(screen, COLOR_BTN_BORDER, icon_center, 22, 2)
        icon_surf = font_big.render(upgrade["name"][0], True, COLOR_HIGHLIGHT)
        screen.blit(icon_surf, icon_surf.get_rect(center=icon_center))

        name_surf = font_big.render(upgrade["name"], True, COLOR_TEXT)
        screen.blit(name_surf, (rect.x + 80, rect.y + 12))

        desc_surf = font_card.render(upgrade["desc"], True, COLOR_TEXT_DIM)
        screen.blit(desc_surf, (rect.x + 80, rect.y + 45))

        level_text = f"{current_level}/{max_level}"
        level_surf = font_mid.render(level_text, True, COLOR_TEXT)
        screen.blit(level_surf, level_surf.get_rect(midright=(rect.right - 160, rect.centery)))

        if is_maxed:
            price_text = "MAX"
            price_color = (120, 220, 120)
        else:
            price_text = f"{price}"
            price_color = (255, 220, 100) if can_afford else (180, 80, 80)

        price_surf = font_big.render(price_text, True, price_color)
        screen.blit(price_surf, price_surf.get_rect(midright=(rect.right - 20, rect.centery)))

    back_btn = get_shop_back_button()
    back_rect = back_btn["rect"]
    is_hover_back = back_rect.collidepoint(mx, my)

    if is_hover_back:
        pygame.draw.rect(screen, COLOR_BTN_HOVER, back_rect, border_radius=8)
    else:
        pygame.draw.rect(screen, COLOR_BTN_BG, back_rect, border_radius=8)
    pygame.draw.rect(screen, COLOR_BTN_BORDER, back_rect, 2, border_radius=8)
    back_txt = font_big.render(back_btn["text"], True, COLOR_BTN_TEXT)
    screen.blit(back_txt, back_txt.get_rect(center=back_rect.center))

    return hovered





# ============================================================
#  ПАНЕЛЬ ИНФО (карточка объекта): шапка, статы+эффект,
#  «можно собрать» (иконка+название), кнопки внизу 48x48
# ============================================================
INFO_HEADER_H = 68      # высота шапки
INFO_BTN_SIZE = 48      # размер кнопок внизу
INFO_ROW_H = 30         # высота строки «можно собрать»
INFO_MAX_RECIPES = 3    # сколько строк сборки показываем максимум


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


SCHOOL_LABELS = {
    "physical": "Физический",
    "magic":    "Магический",
    "hybrid":   "50% физ / 50% маг",
}

MODE_LABELS = {
    "projectile": "Снаряды",
    "aura":       "Аура",
}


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
    """Строки «можно собрать»; зона всегда рассчитана на 3 строки."""
    n = min(num_recipes, INFO_MAX_RECIPES)
    pb = HEIGHT - 10
    y0 = pb - INFO_BTN_SIZE - 12 - 8 - 3 * INFO_ROW_H - 26
    return [pygame.Rect(STATS_X + 12, y0 + 26 + i * INFO_ROW_H,
                        STATS_W - 24, INFO_ROW_H - 2)
            for i in range(n)]


def draw_info_panel(screen, placed_runes, info_cell, level_stats,
                    available_recipes=None, rune_summary="",
                    aura_bonus=0.0, recipe_stats=None):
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
        sv = font_small.render(str(val), True, COLOR_TEXT)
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

    # ---------- «Можно собрать»: линия-разделитель, зона на 3 строки ----------
    recipes = list(available_recipes or [])[:INFO_MAX_RECIPES]
    rect_list = get_info_recipe_rects(len(recipes))
    zone_top = rect_list[0].top - 26 if rect_list else \
        (pb - INFO_BTN_SIZE - 12 - 8 - 3 * INFO_ROW_H - 26)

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

# ============================================================
#  ЭКРАН НАСТРОЕК
# ============================================================
def get_settings_sliders():
    """Ползунки громкости. rect — дорожка, по ней считается значение."""
    slider_w = 400
    track_h = 12
    start_x = WIDTH // 2 - slider_w // 2
    y_music = HEIGHT // 2 - 190
    return [
        {"rect": pygame.Rect(start_x, y_music, slider_w, track_h), "action": "music"},
        {"rect": pygame.Rect(start_x, y_music + 70, slider_w, track_h), "action": "sfx"},
    ]


def get_settings_buttons(resolution_name="1920x1080"):
    """Кнопки настроек — одинаковые из главного меню и из паузы."""
    btn_w, btn_h, gap = 320, 60, 20
    start_y = HEIGHT // 2 - 30
    start_x = WIDTH // 2 - btn_w // 2
    return [
        {"rect": pygame.Rect(start_x, start_y, btn_w, btn_h),
         "text": f"Разрешение: {resolution_name}", "action": "resolution"},
        {"rect": pygame.Rect(start_x, start_y + (btn_h + gap), btn_w, btn_h),
         "text": "Полный экран: ВЫКЛ", "action": "fullscreen"},
        {"rect": pygame.Rect(start_x, start_y + (btn_h + gap) * 2, btn_w, btn_h),
         "text": "Назад", "action": "back"},
    ]


DROPDOWN_VISIBLE = 6   # сколько пунктов списка видно одновременно, дальше — скролл колесом


def get_resolution_items(labels, scroll=0):
    """Видимые пункты выпадающего списка разрешений с учётом прокрутки.
    scroll — индекс первого видимого пункта. За нижним краем пункты не рисуются
    и не кликаются."""
    res_btn = get_settings_buttons()[0]["rect"]
    item_h = 44
    step = 4
    visible_bottom = HEIGHT - 10
    items = []
    for i, lab in enumerate(labels):
        y = res_btn.bottom + 4 + (i - scroll) * (item_h + step)
        if y + item_h > visible_bottom:
            break               # дальше — за нижним краем экрана
        if y < res_btn.bottom:
            continue            # частично уехавший вверх пункт пропускаем
        items.append({"rect": pygame.Rect(res_btn.x, y, res_btn.w, item_h),
                      "label": lab, "idx": i})
    return items


def draw_slider(screen, slider, value):
    """Рисует один ползунок громкости (value 0..1)."""
    rect = slider["rect"]
    # дорожка
    pygame.draw.rect(screen, (40, 40, 55), rect, border_radius=6)
    # заполненная часть
    fill_w = int(rect.w * value)
    if fill_w > 0:
        pygame.draw.rect(screen, (120, 180, 120),
                         (rect.x, rect.y, fill_w, rect.h), border_radius=6)
    pygame.draw.rect(screen, COLOR_BTN_BORDER, rect, 2, border_radius=6)
    # ручка ползунка
    handle_x = rect.x + int(rect.w * value)
    pygame.draw.circle(screen, (255, 220, 100), (handle_x, rect.centery), 13)
    pygame.draw.circle(screen, (80, 80, 90), (handle_x, rect.centery), 13, 2)
    # подпись и проценты
    label = "Музыка" if slider["action"] == "music" else "Звуки"
    label_surf = font_mid.render(label, True, COLOR_TEXT)
    screen.blit(label_surf, label_surf.get_rect(midbottom=(rect.centerx, rect.y - 6)))
    pct_surf = font_mid.render(f"{int(value * 100)}%", True, COLOR_TEXT_DIM)
    screen.blit(pct_surf, pct_surf.get_rect(midleft=(rect.right + 15, rect.centery)))


def draw_settings_screen(screen, fullscreen, music_vol, sfx_vol,
                         dropdown_open=False, res_labels=None, res_idx=1,
                         resolution_name="1920x1080", dropdown_scroll=0):
    """Экран настроек. dropdown_open — открыт выпадающий список разрешений."""
    if res_labels is None:
        res_labels = ["1280x720", "1600x900", "1920x1080", "2560x1440"]
    screen.fill(COLOR_BG)

    title = font_huge.render("НАСТРОЙКИ", True, COLOR_HIGHLIGHT)
    screen.blit(title, title.get_rect(center=(WIDTH // 2, 80)))

    hint = font_small.render("Тяни ползунок мышью или кликай по дорожке", True, COLOR_TEXT_DIM)
    screen.blit(hint, hint.get_rect(center=(WIDTH // 2, 120)))

    # ползунки громкости
    for slider in get_settings_sliders():
        value = music_vol if slider["action"] == "music" else sfx_vol
        draw_slider(screen, slider, value)

    mx, my = pygame.mouse.get_pos()
    hovered = -1

    for i, btn in enumerate(get_settings_buttons(resolution_name)):
        rect = btn["rect"]
        is_hover = rect.collidepoint(mx, my)

        if btn["action"] == "fullscreen":
            txt = f"Полный экран: {'ВКЛ' if fullscreen else 'ВЫКЛ'}"
        else:
            txt = btn["text"]

        if is_hover:
            hovered = i
            pygame.draw.rect(screen, COLOR_BTN_HOVER, rect, border_radius=10)
        else:
            pygame.draw.rect(screen, COLOR_BTN_BG, rect, border_radius=10)
        pygame.draw.rect(screen, COLOR_BTN_BORDER, rect, 3, border_radius=10)

        txt_surf = font_big.render(txt, True, COLOR_BTN_TEXT)
        screen.blit(txt_surf, txt_surf.get_rect(center=rect.center))

    # Выпадающий список разрешений — поверх кнопок, со скроллом и полосой прокрутки
    if dropdown_open:
        items = get_resolution_items(res_labels, dropdown_scroll)
        for item in items:
            r = item["rect"]
            is_cur = item["idx"] == res_idx
            is_hover = r.collidepoint(mx, my)
            if is_hover:
                bg = COLOR_BTN_HOVER
            elif is_cur:
                bg = (60, 95, 70)          # подсветка текущего пункта
            else:
                bg = COLOR_BTN_BG
            pygame.draw.rect(screen, bg, r, border_radius=8)
            pygame.draw.rect(screen, COLOR_BTN_BORDER, r, 2, border_radius=8)
            mark = "✓ " if is_cur else ""
            surf = font_mid.render(f"{mark}{item['label']}", True, COLOR_BTN_TEXT)
            screen.blit(surf, surf.get_rect(midleft=(r.x + 20, r.centery)))

        # Полоса прокрутки — если пунктов больше, чем видно
        if len(res_labels) > DROPDOWN_VISIBLE and items:
            top = items[0]["rect"].y
            bottom = items[-1]["rect"].bottom
            track = pygame.Rect(items[0]["rect"].right + 6, top, 6, bottom - top)
            pygame.draw.rect(screen, (40, 40, 55), track, border_radius=3)
            max_scroll = max(1, len(res_labels) - DROPDOWN_VISIBLE)
            bar_h = max(24, int(track.h * DROPDOWN_VISIBLE / len(res_labels)))
            bar_y = track.y + int((dropdown_scroll / max_scroll) * (track.h - bar_h))
            pygame.draw.rect(screen, (150, 150, 180),
                             (track.x, bar_y, track.w, bar_h), border_radius=3)

    return hovered
