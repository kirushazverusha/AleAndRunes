# ============================================================
#  UI.PY — интерфейс игры Ale & Runes
#  Версия 0.18.0 — раскладка по шаблону
# ============================================================

import pygame

from game.config import (
    WIDTH, HEIGHT,
    FIELD_SIZE, FIELD_X, FIELD_Y,
    FIELD_AREA_W, FIELD_AREA_H,
    HUD_TOP,
    SIDEBAR_X,
    UI_X, UI_Y, UI_W, UI_HEIGHT,
    STATS_X, STATS_Y, STATS_W, STATS_H,
    MINIMAP_X, MINIMAP_Y, MINIMAP_W, MINIMAP_H, MINIMAP_SIZE, MINIMAP_CELL,
    DEBUG_X, DEBUG_Y, DEBUG_W, DEBUG_H,
    GRID_SIZE, CELL,
    COLOR_BG,
    COLOR_HUD_BG, COLOR_UI_BG, COLOR_STATS_BG, COLOR_TEXT, COLOR_TEXT_DIM,
    COLOR_BTN_BG, COLOR_BTN_HOVER, COLOR_BTN_BORDER, COLOR_BTN_TEXT,
    COLOR_BTN_START, COLOR_BTN_START_HOVER, COLOR_BTN_DISABLED,
    COLOR_CARD_BG, COLOR_CARD_BORDER, COLOR_CARD_HOVER, COLOR_OVERLAY,
    COLOR_HIGHLIGHT, COLOR_SPEED, COLOR_ERROR, COLOR_GRID,
    RUNE_COLORS, RECIPES, RUNE_STATS, RUNE_EFFECTS,
    CHECKPOINTS,
    TAVERN_X, TAVERN_Y, SPAWN_X, SPAWN_Y,
    EFFECT_NAMES, EFFECT_DESCRIPTIONS,      # ← ДОБАВИТЬ
    get_effect_description, get_effect_short_name,  # ← ДОБАВИТЬ
    get_font,                                          # шрифты с фолбэком
)
from game.sprites_loader import get_rune_sprite, get_sprite

# Шрифты
font_small = None
font_mid = None
font_big = None
font_huge = None
font_card = None
font_btn = None
font_lvl = None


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
    pygame.draw.line(screen, (60, 60, 80), (0, HUD_TOP - 1), (WIDTH, HUD_TOP - 1))

    mx, my = pygame.mouse.get_pos()
    hovered = -1

    for i, btn in enumerate(get_hud_buttons()):
        rect = btn["rect"]
        is_hover = rect.collidepoint(mx, my)
        if is_hover:
            hovered = i

        if btn["action"] == "start":
            if game_state.get("can_start", False):
                color = COLOR_BTN_START_HOVER if is_hover else COLOR_BTN_START
                text_color = (20, 40, 20)
            else:
                color = COLOR_BTN_DISABLED
                text_color = (120, 120, 130)
            pygame.draw.rect(screen, color, rect, border_radius=5)
            pygame.draw.rect(screen, COLOR_BTN_BORDER, rect, 2, border_radius=5)
            txt = font_btn.render("Старт", True, text_color)
            screen.blit(txt, txt.get_rect(center=rect.center))
            continue

        if is_hover:
            pygame.draw.rect(screen, COLOR_BTN_HOVER, rect, border_radius=5)
        else:
            pygame.draw.rect(screen, COLOR_BTN_BG, rect, border_radius=5)
        pygame.draw.rect(screen, COLOR_BTN_BORDER, rect, 2, border_radius=5)

        if btn["action"] == "speed":
            txt_str = f"x{game_state.get('game_speed', 1):.0f}"
        else:
            txt_str = btn["text"]
        txt = font_btn.render(txt_str, True, COLOR_BTN_TEXT)
        screen.blit(txt, txt.get_rect(center=rect.center))

    wave_text = font_mid.render(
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
    pygame.draw.line(screen, (60, 60, 80),
                     (panel_x, panel_y), (panel_x, panel_y + STATS_H))

    title = font_mid.render("Статистика урона", True, COLOR_TEXT)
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
def draw_hand(screen, hand_runes, selected_index, walls_placed, MAX_WALLS,
              tower_placed, wave_in_progress):
    """Нижняя панель с рукой."""
    panel_x = UI_X
    panel_y = UI_Y
    pygame.draw.rect(screen, COLOR_UI_BG, (panel_x, panel_y, UI_W, UI_HEIGHT))

    title = font_mid.render("Рука (ЛКМ — выбрать руну):", True, COLOR_TEXT)
    screen.blit(title, (panel_x + 10, panel_y + 8))

    for i, rune in enumerate(hand_runes):
        x = panel_x + 20 + i * 80
        y = panel_y + 35
        color = RUNE_COLORS[rune["type"]]

        if i == selected_index:
            import math
            pulse = int(3 + 3 * math.sin(pygame.time.get_ticks() / 200))
            pygame.draw.rect(screen, (255, 255, 100),
                             (x - 7 - pulse, y - 7 - pulse, 74 + pulse * 2, 74 + pulse * 2), 3)
            pygame.draw.rect(screen, (255, 255, 255), (x - 5, y - 5, 70, 70), 3)

        spr = get_rune_sprite(rune["type"], (56, 56))
        if spr:
            screen.blit(spr, spr.get_rect(center=(x + 30, y + 30)))
        else:
            pygame.draw.circle(screen, color, (x + 30, y + 30), 28)
            pygame.draw.circle(screen, (255, 255, 255), (x + 30, y + 30), 28, 2)


        lvl_s = font_lvl.render(str(rune["level"]), True, (255, 255, 255))
        screen.blit(lvl_s, lvl_s.get_rect(center=(x + 30, y + 30)))

        name = font_small.render(f"{rune['type']} {rune['level']}", True, COLOR_TEXT)
        screen.blit(name, name.get_rect(center=(x + 30, y + 75)))

    tower_status = "1/1" if tower_placed else "0/1"
    screen.blit(font_mid.render(f"Башня: {tower_status}", True, COLOR_TEXT),
                (panel_x + UI_W - 180, panel_y + 40))
    screen.blit(font_mid.render(f"Стены: {walls_placed}/{MAX_WALLS}", True, COLOR_TEXT),
                (panel_x + UI_W - 180, panel_y + 65))

    if wave_in_progress:
        hint = font_small.render("Волна идёт...", True, (255, 200, 100))
    elif tower_placed:
        hint = font_small.render("Жми «Старт»!", True, (150, 255, 150))
    else:
        hint = font_small.render("ПКМ — стена. ЛКМ по стене/пустой — башня.", True, COLOR_TEXT)
    screen.blit(hint, hint.get_rect(center=(panel_x + UI_W // 2, panel_y + UI_HEIGHT - 15)))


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
def draw_cards(screen, active_cards):
    """3 карточки бонусов."""
    overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
    overlay.fill(COLOR_OVERLAY)
    screen.blit(overlay, (0, 0))

    title = font_big.render("Выбери дар богов", True, (255, 220, 100))
    screen.blit(title, title.get_rect(center=(WIDTH // 2, HEIGHT // 2 - 180)))

    card_w, card_h, gap = 180, 260, 20
    total_w = card_w * 3 + gap * 2
    start_x = (WIDTH - total_w) // 2
    start_y = HEIGHT // 2 - 100

    mx, my = pygame.mouse.get_pos()
    hovered = -1

    for i, card in enumerate(active_cards):
        name, desc, func, ctype, amount = card
        x = start_x + i * (card_w + gap)
        y = start_y
        rect = pygame.Rect(x, y, card_w, card_h)

        if rect.collidepoint(mx, my):
            hovered = i
            pygame.draw.rect(screen, COLOR_CARD_HOVER, rect, border_radius=10)
        else:
            pygame.draw.rect(screen, COLOR_CARD_BG, rect, border_radius=10)
        pygame.draw.rect(screen, COLOR_CARD_BORDER, rect, 3, border_radius=10)

        ns = font_card.render(name, True, (255, 220, 100))
        screen.blit(ns, ns.get_rect(center=(x + card_w // 2, y + 30)))

        type_text = "Навсегда" if ctype == "permanent" else "Сейчас"
        ts = font_small.render(type_text, True, (180, 180, 200))
        screen.blit(ts, ts.get_rect(center=(x + card_w // 2, y + 60)))

        words = desc.split()
        lines, line = [], ""
        for w in words:
            test = line + " " + w if line else w
            if font_small.size(test)[0] < card_w - 20:
                line = test
            else:
                lines.append(line)
                line = w
        if line:
            lines.append(line)

        for j, ln in enumerate(lines):
            ls = font_small.render(ln, True, COLOR_TEXT)
            screen.blit(ls, ls.get_rect(center=(x + card_w // 2, y + 110 + j * 20)))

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

    title = font_huge.render("ПАУЗА", True, (255, 220, 100))
    screen.blit(title, title.get_rect(center=(WIDTH // 2, HEIGHT // 2 - 120)))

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

    title = font_huge.render("КНИГА РЕЦЕПТОВ", True, (255, 220, 100))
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

        name_surf = font_card.render(recipe["name"], True, recipe["color"])
        name_rect = name_surf.get_rect(topleft=(60, y))
        name_hover_rect = name_rect.inflate(12, 8)

        if can_build:
            pygame.draw.rect(screen, COLOR_HIGHLIGHT,
                             name_rect.inflate(10, 6), 2, border_radius=4)

        screen.blit(name_surf, name_rect)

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
            spr = get_rune_sprite(rt, (22, 22))
            if spr:
                screen.blit(spr, spr.get_rect(center=(icon_x, y + 12)))
            else:
                pygame.draw.circle(screen, RUNE_COLORS[rt], (icon_x, y + 12), 10)
            if rt in available_runes:
                pygame.draw.circle(screen, COLOR_HIGHLIGHT, (icon_x, y + 12), 13, 2)
            icon_x += 30


        if name_hover_rect.collidepoint(mx, my):
            hovered_recipe = rkey

        y += row_h

    pygame.draw.line(screen, (60, 60, 80), (50, y), (WIDTH - 50, y))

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
    if not win:
        breach = font_mid.render(f"Таверна пала на волне: {wave_number}",
                                 True, (230, 120, 120))
        screen.blit(breach, breach.get_rect(center=(WIDTH // 2, 245)))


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

    panel_w, panel_h = 460, 230
    panel_x = WIDTH // 2 - panel_w // 2
    panel_y = 300
    pygame.draw.rect(screen, (25, 25, 40),
                     (panel_x, panel_y, panel_w, panel_h), border_radius=10)
    pygame.draw.rect(screen, (90, 90, 120),
                     (panel_x, panel_y, panel_w, panel_h), 2, border_radius=10)

    head = font_mid.render("Топ-3 башни по урону", True, (255, 220, 100))
    screen.blit(head, head.get_rect(center=(WIDTH // 2, panel_y + 22)))

    if sources:
        max_dmg = sources[0][1]
        y = panel_y + 50
        for i, (name, dmg, color) in enumerate(sources[:3]):
            num_s = font_mid.render(f"{i + 1}.", True, COLOR_TEXT)
            screen.blit(num_s, (panel_x + 25, y))
            name_s = font_mid.render(name, True, color)
            screen.blit(name_s, (panel_x + 60, y))
            dmg_s = font_mid.render(f"{dmg:,}".replace(",", " "), True, (255, 220, 100))
            screen.blit(dmg_s, dmg_s.get_rect(topright=(panel_x + panel_w - 25, y)))
            bar_x = panel_x + 60
            bar_y = y + 25
            bar_w = panel_w - 130
            pygame.draw.rect(screen, (50, 50, 65), (bar_x, bar_y, bar_w, 8), border_radius=3)
            if max_dmg > 0:
                pygame.draw.rect(screen, color,
                                 (bar_x, bar_y, int(bar_w * dmg / max_dmg), 8),
                                 border_radius=3)
            y += 55
    else:
        empty = font_small.render("Урона не нанесено", True, COLOR_TEXT_DIM)
        screen.blit(empty, empty.get_rect(center=(WIDTH // 2, panel_y + panel_h // 2)))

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
    """Фон поля: градиент + северное сияние + снег."""
    import math
    import random

    # --- Градиент (ночное небо → снежная земля) ---
    for y in range(FIELD_SIZE):
        # От тёмного синего сверху до чуть светлее снизу
        ratio = y / FIELD_SIZE
        r = int(20 + 15 * ratio)
        g = int(30 + 20 * ratio)
        b = int(50 + 25 * ratio)
        pygame.draw.line(screen, (r, g, b),
                         (FIELD_X, FIELD_Y + y),
                         (FIELD_X + FIELD_SIZE, FIELD_Y + y))

    # --- Северное сияние (волнистые зелёно-фиолетовые линии) ---
    t = pygame.time.get_ticks() / 1000.0
    for wave in range(3):
        offset = wave * 20
        color = [
            (100, 200, 150),    # зелёный
            (100, 150, 200),    # голубой
            (150, 100, 200),    # фиолетовый
        ][wave]
        alpha = 40 + 20 * wave
        # Рисуем волну
        points = []
        for x in range(0, FIELD_SIZE + 10, 10):
            wx = FIELD_X + x
            wy = FIELD_Y + 30 + offset + 15 * math.sin(x / 100 + t + wave)
            points.append((wx, wy))
        if len(points) > 1:
            temp = pygame.Surface((FIELD_SIZE, FIELD_SIZE), pygame.SRCALPHA)
            for i in range(len(points) - 1):
                p1 = (points[i][0] - FIELD_X, points[i][1] - FIELD_Y)
                p2 = (points[i + 1][0] - FIELD_X, points[i + 1][1] - FIELD_Y)
                pygame.draw.line(temp, (*color, alpha), p1, p2, 8)
            screen.blit(temp, (FIELD_X, FIELD_Y))

    # --- Сетка (контрастная) ---
    for i in range(GRID_SIZE + 1):
        x = FIELD_X + i * CELL
        y = FIELD_Y + i * CELL
        pygame.draw.line(screen, (90, 100, 130),
                         (x, FIELD_Y), (x, FIELD_Y + FIELD_SIZE), 1)
        pygame.draw.line(screen, (90, 100, 130),
                         (FIELD_X, y), (FIELD_X + FIELD_SIZE, y), 1)


def draw_snow(screen):
    """Падающий снег на поле."""
    import random

    # Используем time для анимации
    t = pygame.time.get_ticks() / 1000.0

    # Фиксированные снежинки (seed)
    preview_rng = random.Random(123)   # локальный генератор — глобальный не трогаем
    for _ in range(50):
        sx = random.randint(FIELD_X, FIELD_X + FIELD_SIZE)
        base_y = random.randint(0, FIELD_SIZE)
        speed = random.uniform(20, 60)
        # Снежинка падает сверху вниз, зацикливается
        sy = FIELD_Y + int((base_y + t * speed) % FIELD_SIZE)
        # Размер от 1 до 2
        size = random.choice([1, 1, 2])
        pygame.draw.circle(screen, (200, 200, 220), (sx, sy), size)


def draw_checkpoints(screen):
    """Контрольные точки."""
    font_cp = get_font(18, bold=True)
    box_color = (40, 90, 90)
    border_color = (255, 255, 255)

    for i, (cx, cy) in enumerate(CHECKPOINTS):
        if i == 0 or i == len(CHECKPOINTS) - 1:
            continue
        px = FIELD_X + cx * CELL
        py = FIELD_Y + cy * CELL
        size = CELL - 10
        offset = 5
        pygame.draw.rect(screen, box_color, (px + offset, py + offset, size, size))
        pygame.draw.rect(screen, border_color, (px + offset, py + offset, size, size), 2)
        center_x = px + CELL // 2
        center_y = py + CELL // 2
        num_surf = font_cp.render(str(i), True, (255, 255, 255))
        screen.blit(num_surf, num_surf.get_rect(center=(center_x, center_y)))


def draw_messages(screen, wave_message, wave_message_timer, error_message, error_message_timer):
    """Сообщения."""
    if wave_message_timer > 0:
        msg = font_big.render(wave_message, True, (255, 220, 100))
        screen.blit(msg, msg.get_rect(center=(FIELD_X + FIELD_SIZE // 2, FIELD_Y + 50)))
    if error_message_timer > 0:
        err = font_big.render(error_message, True, COLOR_ERROR)
        screen.blit(err, err.get_rect(center=(FIELD_X + FIELD_SIZE // 2, FIELD_Y + FIELD_SIZE // 2)))


# ============================================================
#  МИНИ-КАРТА (справа снизу, 250×180)
# ============================================================
def draw_minimap(screen, placed_runes, enemies, checkpoints):
    """Мини-карта в правой нижней колонке."""
    # Отрисовываем в квадрате 180×180, центрированном в 250×180
    mm_size = MINIMAP_SIZE                                  # 180
    mm_x = MINIMAP_X + (MINIMAP_W - mm_size) // 2           # центр по X
    mm_y = MINIMAP_Y + (MINIMAP_H - mm_size) // 2           # центр по Y
    mm_cell = mm_size / GRID_SIZE

    bg_rect = pygame.Rect(mm_x, mm_y, mm_size, mm_size)
    pygame.draw.rect(screen, (20, 20, 30), bg_rect)
    pygame.draw.rect(screen, (80, 80, 100), bg_rect, 2)

    # Сетка
    for i in range(GRID_SIZE + 1):
        x = mm_x + i * mm_cell
        pygame.draw.line(screen, (50, 50, 70),
                         (x, mm_y), (x, mm_y + mm_size))
        y = mm_y + i * mm_cell
        pygame.draw.line(screen, (50, 50, 70),
                         (mm_x, y), (mm_x + mm_size, y))

  
    # --- Портал (вихрь) ---
    sx = FIELD_X + SPAWN_X * CELL + CELL // 2
    sy = FIELD_Y + SPAWN_Y * CELL + CELL // 2
    import math as _m
    t_portal = pygame.time.get_ticks() / 200.0
    # Пульсирующий портал
    for k in range(3):
        radius = CELL // 3 + int(2 * _m.sin(t_portal + k * 1.5))
        alpha = 100 - k * 30
        color = (200 - k * 30, 50 + k * 20, 50 + k * 10)
        temp = pygame.Surface((CELL, CELL), pygame.SRCALPHA)
        pygame.draw.circle(temp, (*color, alpha), (CELL // 2, CELL // 2), radius)
        screen.blit(temp, (sx - CELL // 2, sy - CELL // 2))
    # Ядро
    pygame.draw.circle(screen, (255, 200, 100), (sx, sy), CELL // 10)

    # Чекпоинты
    for i, (cx, cy) in enumerate(checkpoints):
        if i == 0 or i == len(checkpoints) - 1:
            continue
        px = mm_x + cx * mm_cell + mm_cell / 2
        py = mm_y + cy * mm_cell + mm_cell / 2
        pygame.draw.rect(screen, (40, 90, 90), (px - 3, py - 3, 6, 6))

    # Руны и стены
    for (gx, gy), data in placed_runes.items():
        px = mm_x + gx * mm_cell + mm_cell / 2
        py = mm_y + gy * mm_cell + mm_cell / 2
        if data["type"] == "tower":
            color = RUNE_COLORS[data["rune"]]
            pygame.draw.circle(screen, color, (int(px), int(py)), 2)
        elif data["type"] == "recipe_tower":
            color = RECIPES[data["recipe"]]["color"]
            pygame.draw.circle(screen, color, (int(px), int(py)), 3)
        else:
            pygame.draw.circle(screen, (110, 110, 120), (int(px), int(py)), 2)

    # Враги
    for e in enemies:
        gx = (e.x - FIELD_X) / CELL
        gy = (e.y - FIELD_Y) / CELL
        px = mm_x + gx * mm_cell
        py = mm_y + gy * mm_cell
        pygame.draw.circle(screen, (230, 90, 90), (int(px), int(py)), 2)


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
    pygame.draw.circle(screen, (240, 240, 220), (moon_x, moon_y), 60)
    pygame.draw.circle(screen, (230, 230, 210), (moon_x - 15, moon_y - 10), 15)
    pygame.draw.circle(screen, (230, 230, 210), (moon_x + 20, moon_y + 15), 10)
    pygame.draw.circle(screen, (230, 230, 210), (moon_x - 5, moon_y + 25), 8)

    # --- Заголовок: ALE & RUNES ---
    # Тень
    title_shadow = font_huge.render("ALE & RUNES", True, (0, 0, 0))
    screen.blit(title_shadow, title_shadow.get_rect(center=(WIDTH // 2 + 3, 120 + 3)))
    # Основной текст
    title = font_huge.render("ALE & RUNES", True, (255, 220, 100))
    screen.blit(title, title.get_rect(center=(WIDTH // 2, 120)))

    # --- Подзаголовок ---
    sub = font_big.render("Защити таверну от тварей", True, (200, 200, 220))
    screen.blit(sub, sub.get_rect(center=(WIDTH // 2, 175)))

    # --- Декоративная линия ---
    line_w = 400
    pygame.draw.line(screen, (100, 100, 130),
                     (WIDTH // 2 - line_w // 2, 205),
                     (WIDTH // 2 + line_w // 2, 205), 2)

    # --- Серебро ---
    silver_text = font_big.render(f"Серебро: {int(silver)}", True, (255, 220, 100))
    # Фон под серебро
    silver_rect = silver_text.get_rect(topleft=(30, 30))
    bg_rect = silver_rect.inflate(30, 20)
    pygame.draw.rect(screen, (30, 30, 50), bg_rect, border_radius=8)
    pygame.draw.rect(screen, (100, 100, 130), bg_rect, 2, border_radius=8)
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
            pygame.draw.rect(screen, (90, 110, 150), rect, border_radius=10)
            pygame.draw.rect(screen, (255, 220, 100), rect, 3, border_radius=10)
        else:
            # Обычная кнопка — тёмная
            pygame.draw.rect(screen, (45, 55, 80), rect, border_radius=10)
            pygame.draw.rect(screen, (120, 130, 160), rect, 2, border_radius=10)

        # Тень текста
        txt_shadow = font_big.render(btn["text"], True, (0, 0, 0))
        screen.blit(txt_shadow, txt_shadow.get_rect(center=(rect.centerx + 2, rect.centery + 2)))

        # Текст кнопки
        txt = font_big.render(btn["text"], True, (230, 230, 240))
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

    title = font_huge.render("ЛАВКА", True, (255, 220, 100))
    screen.blit(title, title.get_rect(center=(WIDTH // 2, 40)))

    hint = font_small.render("ESC — назад в подготовку", True, COLOR_TEXT_DIM)
    screen.blit(hint, hint.get_rect(center=(WIDTH // 2, 80)))

    silver_text = font_big.render(f"Серебро: {int(save_data['silver'])}", True, (255, 220, 100))
    screen.blit(silver_text, silver_text.get_rect(topright=(WIDTH - 20, 30)))

    rects = get_shop_upgrade_rects(len(upgrades_list))
    mx, my = pygame.mouse.get_pos()
    hovered = -1

    for i, (ukey, rect) in enumerate(zip(upgrades_list, rects)):
        from game.config import UPGRADES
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
            bg_color = (40, 60, 40)
        elif can_afford:
            bg_color = (80, 100, 130) if is_hover else (55, 75, 95)
        else:
            bg_color = (50, 50, 60)

        pygame.draw.rect(screen, bg_color, rect, border_radius=8)
        pygame.draw.rect(screen, COLOR_BTN_BORDER, rect, 2, border_radius=8)

        icon_surf = font_big.render(upgrade["icon"], True, COLOR_TEXT)
        screen.blit(icon_surf, icon_surf.get_rect(midleft=(rect.x + 20, rect.centery)))

        name_surf = font_big.render(upgrade["name"], True, COLOR_TEXT)
        screen.blit(name_surf, (rect.x + 80, rect.y + 12))

        desc_surf = font_small.render(upgrade["desc"], True, COLOR_TEXT_DIM)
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
#  ПАНЕЛЬ ИНФО
# ============================================================
def get_info_recipe_rects(num_recipes):
    divider_x = UI_X + UI_W // 2
    card_w = 120
    card_h = 90
    gap = 15
    start_x = divider_x + 20
    start_y = UI_Y + 40
    rects = []
    for i in range(num_recipes):
        cx = start_x + i * (card_w + gap)
        cy = start_y
        rects.append(pygame.Rect(cx, cy, card_w, card_h))
    return rects


def draw_info_panel(screen, placed_runes, info_cell, level_stats,
                    available_recipes=None, rune_summary=""):
    panel_y = UI_Y
    pygame.draw.rect(screen, COLOR_UI_BG, (UI_X, panel_y, UI_W, UI_HEIGHT))

    divider_x = UI_X + UI_W // 2
    pygame.draw.line(screen, (60, 60, 80),
                     (divider_x, panel_y + 5),
                     (divider_x, panel_y + UI_HEIGHT - 5), 2)

    if info_cell is None:
        return
    data = placed_runes.get(info_cell)
    if not data:
        return

    obj_type = data["type"]

    if obj_type == "wall":
        icon_x = UI_X + 60
        icon_y = panel_y + UI_HEIGHT // 2
        wall_spr = get_sprite("wall.png", (64, 64))
        if wall_spr:
            screen.blit(wall_spr, wall_spr.get_rect(center=(icon_x, icon_y)))
        else:
            pygame.draw.circle(screen, (110, 110, 120), (icon_x, icon_y), 35)
            pygame.draw.circle(screen, (255, 255, 255), (icon_x, icon_y), 35, 2)
        title = font_mid.render("Стена", True, COLOR_TEXT)
        screen.blit(title, (UI_X + 130, panel_y + 30))
        desc = font_small.render("Блокирует путь врагам", True, COLOR_TEXT_DIM)
        screen.blit(desc, (UI_X + 130, panel_y + 55))
        return

    if obj_type == "tower":
        rune = data["rune"]
        level = data.get("level", 1)
        stats = level_stats[rune][level]
        dmg = stats.get("damage", 0)
        rng = stats.get("range", 0)
        attack_speed = stats.get("attack_speed", 0)
        color = RUNE_COLORS[rune]
        name_text = f"{rune} (ур. {level})"
        effect_text = RUNE_EFFECTS.get(rune, "—")
        inner_text = str(level)
        dmg_label = "Урон"
    elif obj_type == "recipe_tower":
        recipe_key = data["recipe"]
        recipe = RECIPES[recipe_key]
        dmg = recipe["damage"]
        rng = recipe["range"]
        attack_speed = recipe["attack_speed"]
        color = recipe["color"]
        name_text = recipe["name"]
        # Описание эффекта — генерируется из данных рецепта
        effect_text = get_effect_description(recipe)
        inner_text = name_text[0].upper()

        # Для аура-башен урон = damage (он же урон/сек)
        if recipe.get("effect") == "aura_damage":
            dmg_label = "Урон/сек"
        else:
            dmg_label = "Урон"
    else:
        return

    icon_x = UI_X + 60
    icon_y = panel_y + UI_HEIGHT // 2
    spr = get_rune_sprite(data["rune"], (70, 70)) if data.get("rune") else None
    if spr:
        screen.blit(spr, spr.get_rect(center=(icon_x, icon_y)))
    else:
        pygame.draw.circle(screen, color, (icon_x, icon_y), 35)
        pygame.draw.circle(screen, (255, 255, 255), (icon_x, icon_y), 35, 3)

    inner_surf = font_big.render(inner_text, True, (255, 255, 255))
    screen.blit(inner_surf, inner_surf.get_rect(center=(icon_x, icon_y)))


    stats_x = UI_X + 120
    stats_y = panel_y + 10
    line_h = 20

    name_surf = font_mid.render(name_text, True, color)
    screen.blit(name_surf, (stats_x, stats_y))

    screen.blit(font_small.render(f"Урон: {int(dmg)}", True, COLOR_TEXT),
                (stats_x, stats_y + line_h))
    screen.blit(font_small.render(f"Радиус: {rng}", True, COLOR_TEXT),
                (stats_x, stats_y + line_h * 2))

    attack_time = 1.0 / attack_speed if attack_speed > 0 else 0

    aura_by_level = {}
    for (ogx, ogy), odata in placed_runes.items():
        if odata["type"] == "tower" and odata["rune"] == "Альгиз":
            olvl = odata.get("level", 1)
            if olvl in aura_by_level:
                continue
            oaura = level_stats["Альгиз"][olvl].get("aura_attack_speed", 0)
            dist = ((info_cell[0] - ogx) ** 2 + (info_cell[1] - ogy) ** 2) ** 0.5
            if dist <= rng:
                aura_by_level[olvl] = oaura
    aura_bonus = sum(aura_by_level.values())

    if aura_bonus > 0:
        spd_text = f"Скорость: {attack_time:.2f} + {aura_bonus:.2f}"
    else:
        spd_text = f"Скорость: {attack_time:.2f}"

    screen.blit(font_small.render(spd_text, True, COLOR_TEXT),
                (stats_x, stats_y + line_h * 3))
    screen.blit(font_small.render(effect_text, True, (255, 220, 100)),
                (stats_x, stats_y + line_h * 4))

    if not available_recipes:
        return
 
    title_surf = font_mid.render("Доступные башни:", True, (255, 220, 100))
    screen.blit(title_surf, (divider_x + 20, panel_y + 5))

    card_w = 120
    card_h = 90
    gap = 15
    start_x = divider_x + 20
    start_y = panel_y + 35

    for i, rkey in enumerate(available_recipes):
        recipe = RECIPES[rkey]
        cx = start_x + i * (card_w + gap)
        cy = start_y
        rect = pygame.Rect(cx, cy, card_w, card_h)
        pygame.draw.rect(screen, COLOR_CARD_BG, rect, border_radius=8)
        pygame.draw.rect(screen, recipe["color"], rect, 3, border_radius=8)

        name = font_small.render(recipe["name"], True, (255, 220, 100))
        screen.blit(name, name.get_rect(center=(cx + card_w // 2, cy + 20)))

        dmg_text = font_small.render(f"Урон: {recipe['damage']}", True, COLOR_TEXT)
        screen.blit(dmg_text, dmg_text.get_rect(center=(cx + card_w // 2, cy + 45)))

        runes = recipe["rune_types"]
        icon_x_start = cx + card_w // 2 - (len(runes) * 15) // 2
        for j, rtype in enumerate(runes):
            ix = icon_x_start + j * 15 + 7
            iy = cy + 70
            spr = get_rune_sprite(rtype, (14, 14))
            if spr:
                screen.blit(spr, spr.get_rect(center=(ix, iy)))
            else:
                pygame.draw.circle(screen, RUNE_COLORS[rtype], (ix, iy), 6)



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

    title = font_huge.render("НАСТРОЙКИ", True, (255, 220, 100))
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