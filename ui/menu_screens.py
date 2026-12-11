# ============================================================
#  MENU_SCREENS.PY — экраны вне боя: Главное меню, Бестиарий, Лавка, Настройки
#  Расположение: ui/menu_screens.py
# ============================================================

import math
import random
import pygame

from game.core.config import (
    WIDTH, HEIGHT,
    COLOR_BG, COLOR_UI_BG, COLOR_TEXT, COLOR_TEXT_DIM,
    COLOR_BTN_BG, COLOR_BTN_HOVER, COLOR_BTN_BORDER, COLOR_BTN_TEXT,
    COLOR_CARD_BG, COLOR_CARD_BORDER, COLOR_CARD_HOVER,
    COLOR_HIGHLIGHT, ENEMY_TYPES, get_font,
)
from game.core.game_rules import UPGRADES, DIFFICULTY_MODES
from game.progression.pantheon import PATRON_GODS, WEATHER_EVENTS, WEATHER_CHANCE
from game.waves.waves_setup import BOSS_TYPES
from game.enemies.enemy_abilities import get_ability_description
from game.towers.towers_setup import (
    RUNE_COLORS, RUNE_STATS, RUNE_EFFECTS, RUNE_COMBAT_PROPS,
    RECIPES, SCHOOL_LABELS, MODE_LABELS, get_effect_description,
)
from game.media.sprites_loader import get_enemy_sprite, get_tower_sprite
_prepare_bg_cache = None
_prepare_stars = None


def _get_prepare_bg():
    """Кэширует статичный градиент неба и луну для главного меню."""
    global _prepare_bg_cache, _prepare_stars
    if _prepare_bg_cache is None:
        surf = pygame.Surface((WIDTH, HEIGHT))
        for y in range(HEIGHT):
            r = int(15 + 10 * (y / HEIGHT))
            g = int(20 + 15 * (y / HEIGHT))
            b = int(40 + 30 * (y / HEIGHT))
            pygame.draw.line(surf, (r, g, b), (0, y), (WIDTH, y))

        moon_x, moon_y = WIDTH - 200, 150
        pygame.draw.circle(surf, (168, 181, 178), (moon_x, moon_y), 60)
        pygame.draw.circle(surf, (148, 164, 164), (moon_x - 15, moon_y - 10), 15)
        pygame.draw.circle(surf, (148, 164, 164), (moon_x + 20, moon_y + 15), 10)
        pygame.draw.circle(surf, (148, 164, 164), (moon_x - 5, moon_y + 25), 8)
        _prepare_bg_cache = surf

        rng = random.Random(42)
        _prepare_stars = [
            (rng.randint(0, WIDTH), rng.randint(0, HEIGHT // 2))
            for _ in range(80)
        ]
    return _prepare_bg_cache, _prepare_stars
# ============================================================
#  1. ГЛАВНОЕ МЕНЮ (ПОДГОТОВКА)
# ============================================================
def get_prepare_buttons():
    btn_w, btn_h, gap = 380, 44, 7
    start_y = HEIGHT // 2 - 220
    start_x = WIDTH // 2 - btn_w // 2
    return [
        {"rect": pygame.Rect(start_x, start_y, btn_w, btn_h), "text": "Начать забег", "action": "start_run"},
        {"rect": pygame.Rect(start_x, start_y + (btn_h + gap), btn_w, btn_h), "text": "Мультиплеер", "action": "multiplayer"},
        {"rect": pygame.Rect(start_x, start_y + (btn_h + gap) * 2, btn_w, btn_h), "text": "Достижения", "action": "achievements"},
        {"rect": pygame.Rect(start_x, start_y + (btn_h + gap) * 3, btn_w, btn_h), "text": "Сложность", "action": "difficulty"},
        {"rect": pygame.Rect(start_x, start_y + (btn_h + gap) * 4, btn_w, btn_h), "text": "Покровитель", "action": "patron"},
        {"rect": pygame.Rect(start_x, start_y + (btn_h + gap) * 5, btn_w, btn_h), "text": "Лавка", "action": "shop"},
        {"rect": pygame.Rect(start_x, start_y + (btn_h + gap) * 6, btn_w, btn_h), "text": "Бестиарий", "action": "bestiary"},
        {"rect": pygame.Rect(start_x, start_y + (btn_h + gap) * 7, btn_w, btn_h), "text": "Настройки", "action": "settings"},
        {"rect": pygame.Rect(start_x, start_y + (btn_h + gap) * 8, btn_w, btn_h), "text": "Выход", "action": "quit"},
    ]

def draw_prepare_screen(screen, silver, difficulty="normal", best_endless=0, patron_god="none"):
    bg, stars = _get_prepare_bg()
    screen.blit(bg, (0, 0))

    t = pygame.time.get_ticks() / 1000.0
    for sx, sy in stars:
        brightness = max(80, min(255, int(150 + 100 * math.sin(t * 2 + sx))))
        pygame.draw.circle(screen, (brightness, brightness, brightness), (sx, sy), 1)

    font_huge = get_font(36, bold=True)
    font_big = get_font(24)

    title_shadow = font_huge.render("ALE & RUNES", True, (0, 0, 0))
    screen.blit(title_shadow, title_shadow.get_rect(center=(WIDTH // 2 + 3, 110 + 3)))
    title = font_huge.render("ALE & RUNES", True, COLOR_HIGHLIGHT)
    screen.blit(title, title.get_rect(center=(WIDTH // 2, 110)))

    sub = font_big.render("Защити таверну от тварей", True, (200, 200, 220))
    screen.blit(sub, sub.get_rect(center=(WIDTH // 2, 165)))

    line_w = 400
    pygame.draw.line(screen, COLOR_BTN_BORDER,
                     (WIDTH // 2 - line_w // 2, 195),
                     (WIDTH // 2 + line_w // 2, 195), 2)

    silver_text = font_big.render(f"Серебро: {int(silver)}", True, COLOR_HIGHLIGHT)
    silver_rect = silver_text.get_rect(topleft=(30, 30))
    bg_rect = silver_rect.inflate(30, 20)
    pygame.draw.rect(screen, COLOR_UI_BG, bg_rect, border_radius=8)
    pygame.draw.rect(screen, COLOR_BTN_BORDER, bg_rect, 2, border_radius=8)
    screen.blit(silver_text, silver_rect)

    if best_endless > 0 or difficulty == "endless_ragnarok":
        rec_text = get_font(18, bold=True).render(f"Рекорд Рагнарёка: {best_endless} волн", True, (220, 170, 255))
        rec_rect = rec_text.get_rect(topleft=(30, bg_rect.bottom + 14))
        rec_bg = rec_rect.inflate(30, 16)
        pygame.draw.rect(screen, COLOR_UI_BG, rec_bg, border_radius=8)
        pygame.draw.rect(screen, (140, 100, 180), rec_bg, 2, border_radius=8)
        screen.blit(rec_text, rec_rect)

    mx, my = pygame.mouse.get_pos()
    hovered = -1
    for i, btn in enumerate(get_prepare_buttons()):
        rect = btn["rect"]
        is_hover = rect.collidepoint(mx, my)
        if is_hover:
            hovered = i
            pygame.draw.rect(screen, COLOR_BTN_HOVER, rect, border_radius=10)
            pygame.draw.rect(screen, COLOR_HIGHLIGHT, rect, 3, border_radius=10)
        else:
            pygame.draw.rect(screen, COLOR_BTN_BG, rect, border_radius=10)
            pygame.draw.rect(screen, COLOR_BTN_BORDER, rect, 2, border_radius=10)
        label = btn["text"]
        text_col = COLOR_BTN_TEXT
        if btn["action"] == "difficulty":
            diff_name = DIFFICULTY_MODES.get(difficulty, {}).get("name", "Обычный")
            label = f"Режим: {diff_name}"
            text_col = COLOR_HIGHLIGHT
        elif btn["action"] == "patron":
            god_cfg = PATRON_GODS.get(patron_god, {})
            label = f"Бог: {god_cfg.get('name', 'Без покровителя')}"
            text_col = god_cfg.get("color", COLOR_HIGHLIGHT)

        btn_font = font_big if font_big.size(label)[0] <= rect.w - 24 else get_font(19, bold=True)
        txt_shadow = btn_font.render(label, True, (0, 0, 0))
        screen.blit(txt_shadow, txt_shadow.get_rect(center=(rect.centerx + 2, rect.centery + 2)))
        txt = btn_font.render(label, True, text_col)
        screen.blit(txt, txt.get_rect(center=rect.center))

    diff_desc = DIFFICULTY_MODES.get(difficulty, {}).get("desc", "")
    if diff_desc:
        desc_surf = get_font(15).render(diff_desc, True, (190, 200, 215))
        screen.blit(desc_surf, desc_surf.get_rect(center=(WIDTH // 2, HEIGHT - 68)))

    god_cfg = PATRON_GODS.get(patron_god, {})
    if patron_god != "none" and god_cfg:
        god_line = f"{god_cfg['name']}:  +{god_cfg['bonus_text']}   |   -{god_cfg['malus_text']}"
        gsurf = get_font(15, bold=True).render(god_line, True, god_cfg.get("color", COLOR_HIGHLIGHT))
        screen.blit(gsurf, gsurf.get_rect(center=(WIDTH // 2, HEIGHT - 42)))

    return hovered

# ============================================================
#  2. БЕСТИАРИЙ (СЕТКА И ПОДГОТОВКА ДАННЫХ)
# ============================================================
BESTIARY_COLS = 6
BESTIARY_CELL_W = 240
BESTIARY_CELL_H = 112
BESTIARY_GAP_X = 16
BESTIARY_GAP_Y = 14
BESTIARY_START_Y = 165


def get_bestiary_tab_buttons():
    tabs = [
        ("Монстры", "monsters"),
        ("Башни", "towers"),
        ("Боги и Погода", "pantheon"),
    ]
    btn_w, btn_h, gap = 200, 42, 16
    total_w = btn_w * len(tabs) + gap * (len(tabs) - 1)
    start_x = WIDTH // 2 - total_w // 2
    y = 95
    return [
        {"rect": pygame.Rect(start_x + i * (btn_w + gap), y, btn_w, btn_h), "text": text, "tab": tab_key}
        for i, (text, tab_key) in enumerate(tabs)
    ]


def get_bestiary_back_button():
    btn_w, btn_h = 160, 46
    return {
        "rect": pygame.Rect(WIDTH // 2 - btn_w // 2, HEIGHT - 68, btn_w, btn_h),
        "text": "Назад",
        "action": "back",
    }

def get_wave_builder_buttons():
    """Кнопки управления конструктором волны в режиме Бестиария."""
    btn_w, btn_h, gap = 170, 42, 16
    total_w = btn_w * 3 + gap * 2
    start_x = WIDTH // 2 - total_w // 2
    y = HEIGHT - 66
    return [
        {"rect": pygame.Rect(start_x, y, btn_w, btn_h), "text": "Применить", "action": "apply"},
        {"rect": pygame.Rect(start_x + (btn_w + gap), y, btn_w, btn_h), "text": "Очистить", "action": "clear"},
        {"rect": pygame.Rect(start_x + (btn_w + gap) * 2, y, btn_w, btn_h), "text": "Отмена", "action": "cancel"},
    ]

BESTIARY_SECTION_HEADER_H = 38
def _build_bestiary_sections(tab):
    """Собирает секции для Бестиария:
    - Монстры: 'Обычные монстры' и 'Боссы' (отсортированы по возрастанию HP).
    - Башни: 'Руны' и 'Рецепты'."""
    if tab == "monsters":
        regular = []
        bosses = []
        for key, data in ENEMY_TYPES.items():
            entry = {
                "kind": "monster",
                "key": key,
                "name": data.get("name", key),
                "color": tuple(data.get("color", (200, 120, 120))),
                "data": data,
            }
            if data.get("is_boss") or key in BOSS_TYPES:
                bosses.append(entry)
            else:
                regular.append(entry)

        regular.sort(key=lambda e: e["data"].get("hp", 0))
        bosses.sort(key=lambda e: e["data"].get("hp", 0))

        sections = []
        if regular:
            sections.append(("Обычные монстры", regular))
        if bosses:
            sections.append(("Боссы", bosses))
        return sections

    runes = [
        {
            "kind": "rune",
            "key": rune_name,
            "name": f"Руна: {rune_name}",
            "color": RUNE_COLORS.get(rune_name, (200, 200, 200)),
            "data": levels,
        }
        for rune_name, levels in RUNE_STATS.items()
    ]
    recipes = [
        {
            "kind": "recipe",
            "key": rkey,
            "name": recipe.get("name", rkey),
            "color": recipe.get("color", (255, 220, 100)),
            "data": recipe,
        }
        for rkey, recipe in RECIPES.items()
    ]
    if tab == "towers":
        sections = []
        if runes:
            sections.append(("Руны", runes))
        if recipes:
            sections.append(("Рецепты", recipes))
        return sections

    gods = [
        {
            "kind": "god",
            "key": f"god_{gkey}",
            "name": gdata.get("name", gkey),
            "color": tuple(gdata.get("color", (220, 200, 120))),
            "data": gdata,
        }
        for gkey, gdata in PATRON_GODS.items()
        if gkey != "none"
    ]
    weathers = [
        {
            "kind": "weather",
            "key": f"weather_{wkey}",
            "name": wdata.get("name", wkey),
            "color": tuple(wdata.get("color", (160, 210, 255))),
            "data": wdata,
        }
        for wkey, wdata in WEATHER_EVENTS.items()
    ]
    sections = []
    if gods:
        sections.append(("Боги-покровители (выбор перед забегом)", gods))
    if weathers:
        chance_pct = int(round(WEATHER_CHANCE * 100))
        sections.append((f"Погодные явления ({chance_pct}% шанс на волну)", weathers))
    return sections


def _layout_bestiary(tab, scroll=0):
    """Раскладывает секции и карточки по сетке.
    Возвращает (visible_headers, visible_items, total_content_h)."""
    sections = _build_bestiary_sections(tab)
    total_w = BESTIARY_COLS * BESTIARY_CELL_W + (BESTIARY_COLS - 1) * BESTIARY_GAP_X
    start_x = (WIDTH - total_w) // 2
    visible_bottom = HEIGHT - 85

    visible_headers = []
    visible_items = []
    cur_y = 0

    for sec_title, items in sections:
        header_y = BESTIARY_START_Y + cur_y - scroll
        header_rect = pygame.Rect(start_x, header_y, total_w, BESTIARY_SECTION_HEADER_H)
        if header_rect.bottom >= BESTIARY_START_Y and header_rect.top <= visible_bottom:
            visible_headers.append((sec_title, header_rect))
        cur_y += BESTIARY_SECTION_HEADER_H

        rows = math.ceil(len(items) / BESTIARY_COLS)
        for idx, item in enumerate(items):
            row = idx // BESTIARY_COLS
            col = idx % BESTIARY_COLS
            x = start_x + col * (BESTIARY_CELL_W + BESTIARY_GAP_X)
            y = BESTIARY_START_Y + cur_y + row * (BESTIARY_CELL_H + BESTIARY_GAP_Y) - scroll
            rect = pygame.Rect(x, y, BESTIARY_CELL_W, BESTIARY_CELL_H)
            if rect.bottom >= BESTIARY_START_Y and rect.top <= visible_bottom:
                item_copy = dict(item)
                item_copy["rect"] = rect
                visible_items.append(item_copy)

        cur_y += rows * (BESTIARY_CELL_H + BESTIARY_GAP_Y) + 12

    return visible_headers, visible_items, cur_y


def get_bestiary_grid_items(tab, scroll=0):
    """Возвращает видимые карточки таблицы с их прямоугольниками."""
    _, visible_items, _ = _layout_bestiary(tab, scroll)
    return visible_items, len(visible_items)


def get_bestiary_max_scroll(tab):
    """Максимальный сдвиг прокрутки для вкладки Бестиария."""
    _, _, total_h = _layout_bestiary(tab, 0)
    visible_h = (HEIGHT - 85) - BESTIARY_START_Y
    return max(0, total_h - visible_h)

def _wrap_text(text, font, max_w):
    lines, cur = [], ""
    for word in text.split():
        test = (cur + " " + word).strip()
        if font.size(test)[0] <= max_w:
            cur = test
        else:
            if cur:
                lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


def _format_bestiary_details(item):
    """Формирует строки подробных характеристик для выбранного объекта."""
    kind = item["kind"]
    data = item["data"]
    lines = []

    if kind == "monster":
        hp = data.get("hp", "?")
        spd = data.get("speed", "?")
        rew = data.get("reward", 0)
        boss_tag = "  [БОСС]" if data.get("is_boss") else ""
        lines.append(f"Базовое HP: {hp}   |   Скорость: {spd}   |   Награда: {rew}{boss_tag}")
        desc = data.get("description")
        if desc:
            lines.append(f"Описание: {desc}")
        abilities = data.get("abilities", [])
        if abilities:
            ab_texts = [get_ability_description(ab, data) for ab in abilities]
            lines.append("Способности: " + "; ".join(ab_texts))
        else:
            lines.append("Способности: нет (обычный противник)")
    elif kind == "rune":
        rune_key = item["key"]
        props = RUNE_COMBAT_PROPS.get(rune_key, {})
        school = SCHOOL_LABELS.get(props.get("damage_school", "physical"), "Физический")
        mode = MODE_LABELS.get(props.get("attack_mode", "projectile"), "Снаряды")
        lines.append(f"Тип атаки: {mode}   |   Вид урона: {school}")
        lines.append(f"Эффект: {RUNE_EFFECTS.get(rune_key, 'Обычная атака')}")
        lvl_parts = []
        for lvl in sorted(data.keys()):
            st = data[lvl]
            dmg = st.get("damage")
            rng = st.get("range", 0)
            spd = st.get("attack_speed", 0)
            part = f"Ур.{lvl}: "
            if dmg is not None:
                part += f"урон {dmg}, "
            part += f"рад. {rng}"
            if spd > 0:
                part += f", ск. {spd}"
            lvl_parts.append(part)
        lines.append("По уровням: " + " | ".join(lvl_parts))
    elif kind == "recipe":
        school = SCHOOL_LABELS.get(data.get("damage_school", "physical"), "Физический")
        mode = MODE_LABELS.get(data.get("attack_mode", "projectile"), "Снаряды")
        dmg_lbl = "Урон/сек" if data.get("attack_mode") == "aura" else "Урон"
        spd_txt = "аура" if data.get("attack_speed", 0) <= 0 else f"{data['attack_speed']}"
        lines.append(
            f"{dmg_lbl}: {data.get('damage', 0)}   |   Радиус: {data.get('range', 0)}   |   "
            f"Скор. атаки: {spd_txt}   |   {mode} ({school})"
        )
        lines.append(f"Особый эффект: {get_effect_description(data)}")
        if "ingredients" in data:
            ing_parts = [
                (RECIPES.get(it[1], {}).get("name", it[1]) if it[0] == "recipe" else f"{it[1]} (ур.{it[2]})")
                for it in data["ingredients"]
            ]
            lines.append(f"Рецепт: {', '.join(ing_parts)}")
        else:
            lvl = data.get("rune_level", 1)
            lines.append(f"Рецепт (ур.{lvl}): {', '.join(data.get('rune_types', []))}")
    elif kind == "god":
        lines.append("Роль: Бог-покровитель (выбирается в главном меню перед забегом)")
        lines.append(f"Благословение (+): {data.get('bonus_text', '—')}")
        lines.append(f"Испытание (-): {data.get('malus_text', '—')}")
    elif kind == "weather":
        chance_pct = int(round(WEATHER_CHANCE * 100))
        lines.append(f"Шанс появления в начале волны: {chance_pct}% (длится 1 волну)")
        lines.append(f"Эффект: {data.get('desc', '—')}")

    return lines



def _draw_bestiary_popup(screen, item):
    """Рисует выплывающее окно с характеристиками прямо под выбранной карточкой."""
    font_title = get_font(20, bold=True)
    font_body = get_font(15)
    font_hint = get_font(13)

    card_rect = item["rect"]
    lines_raw = _format_bestiary_details(item)
    popup_w = 560
    pad = 14
    wrapped = []
    for raw in lines_raw:
        wrapped.extend(_wrap_text(raw, font_body, popup_w - pad * 2))

    line_h = 22
    popup_h = 46 + len(wrapped) * line_h + pad

    px = card_rect.centerx - popup_w // 2
    px = max(20, min(WIDTH - popup_w - 20, px))
    py = card_rect.bottom + 8
    if py + popup_h > HEIGHT - 75:
        py = max(BESTIARY_START_Y, card_rect.top - popup_h - 8)

    popup_rect = pygame.Rect(px, py, popup_w, popup_h)
    shadow = popup_rect.move(4, 4)
    pygame.draw.rect(screen, (8, 10, 16), shadow, border_radius=10)
    pygame.draw.rect(screen, (22, 30, 42), popup_rect, border_radius=10)
    pygame.draw.rect(screen, item["color"], popup_rect, 2, border_radius=10)

    title_surf = font_title.render(item["name"], True, item["color"])
    screen.blit(title_surf, (px + pad, py + 10))
    close_surf = font_hint.render("[клик — закрыть]", True, COLOR_TEXT_DIM)
    screen.blit(close_surf, (px + popup_w - close_surf.get_width() - pad, py + 14))

    pygame.draw.line(screen, (60, 75, 95), (px + pad, py + 38), (px + popup_w - pad, py + 38))

    ty = py + 44
    for line in wrapped:
        ls = font_body.render(line, True, COLOR_TEXT)
        screen.blit(ls, (px + pad, ty))
        ty += line_h

    return popup_rect

def _get_bestiary_lock_info(tab, key, save_data):
    """Возвращает (is_locked, reason_text) для элемента в Бестиарии."""
    if not save_data:
        return False, ""
    from game.progression.unlocks import (
        UNLOCKABLE_MONSTERS, UNLOCKABLE_RUNES, UNLOCKABLE_RECIPES, ACHIEVEMENTS,
        is_monster_unlocked, is_rune_unlocked, is_recipe_unlocked,
    )
    if tab == "monsters" and not is_monster_unlocked(save_data, key):
        price = UNLOCKABLE_MONSTERS.get(key, {}).get("price", 0)
        return True, f"Купить в Лавке ({price} серебра)"
    if tab == "runes" and not is_rune_unlocked(save_data, key):
        ach_id = UNLOCKABLE_RUNES.get(key)
        ach_name = ACHIEVEMENTS.get(ach_id, {}).get("name", "Достижение")
        return True, f"Достижение: «{ach_name}»"
    if tab == "recipes" and not is_recipe_unlocked(save_data, key):
        ach_id = UNLOCKABLE_RECIPES.get(key)
        ach_name = ACHIEVEMENTS.get(ach_id, {}).get("name", "Достижение")
        return True, f"Достижение: «{ach_name}»"
    return False, ""


def draw_bestiary_screen(screen, tab="monsters", selected_key=None, scroll=0,
                         wave_builder=False, custom_wave=None, save_data=None):
    """Отрисовка экрана Бестиария. Возвращает (hovered_any, popup_rect)."""
    screen.fill(COLOR_BG)
    font_huge = get_font(36, bold=True)
    font_mid = get_font(16, bold=True)
    font_small = get_font(14)

    title_text = "КОНСТРУКТОР ВОЛНЫ (ДЕБАГ)" if wave_builder else "БЕСТИАРИЙ"
    title = font_huge.render(title_text, True, COLOR_HIGHLIGHT)
    screen.blit(title, title.get_rect(center=(WIDTH // 2, 38)))

    mx, my = pygame.mouse.get_pos()
    hovered_any = False
    wave_counts = {}

    if wave_builder:
        custom_wave = custom_wave or []
        for k in custom_wave:
            wave_counts[k] = wave_counts.get(k, 0) + 1

        if wave_counts:
            summary_parts = [
                f"{ENEMY_TYPES.get(k, {}).get('name', k)} ×{cnt}"
                for k, cnt in wave_counts.items()
            ]
            summary = f"Состав ({len(custom_wave)}): " + ", ".join(summary_parts)
        else:
            summary = "ЛКМ по монстру — добавить в волну, ПКМ — убрать 1 шт."

        sum_surf = font_mid.render(summary, True, COLOR_TEXT)
        if sum_surf.get_width() > WIDTH - 120:
            sum_surf = font_small.render(summary, True, COLOR_TEXT)
        screen.blit(sum_surf, sum_surf.get_rect(center=(WIDTH // 2, 108)))
    else:
        for btn in get_bestiary_tab_buttons():
            r = btn["rect"]
            is_active = (btn["tab"] == tab)
            is_hover = r.collidepoint((mx, my))
            if is_hover:
                hovered_any = True
            bg = COLOR_BTN_HOVER if (is_active or is_hover) else COLOR_BTN_BG
            border = COLOR_HIGHLIGHT if is_active else COLOR_BTN_BORDER
            pygame.draw.rect(screen, bg, r, border_radius=8)
            pygame.draw.rect(screen, border, r, 2, border_radius=8)
            ts = font_mid.render(btn["text"], True, COLOR_HIGHLIGHT if is_active else COLOR_BTN_TEXT)
            screen.blit(ts, ts.get_rect(center=r.center))

    # Заголовки секций и таблица карточек
    visible_headers, visible_items, _ = _layout_bestiary(tab, scroll)
    sec_font = get_font(20, bold=True)
    for sec_title, hrect in visible_headers:
        stxt = sec_font.render(sec_title, True, COLOR_HIGHLIGHT)
        screen.blit(stxt, (hrect.x, hrect.y + 4))
        line_x = hrect.x + stxt.get_width() + 14
        if line_x < hrect.right:
            pygame.draw.line(screen, (65, 80, 100), (line_x, hrect.y + 16), (hrect.right, hrect.y + 16), 1)
    selected_item = None
    for item in visible_items:
        r = item["rect"]
        is_sel = (item["key"] == selected_key)
        is_hover = r.collidepoint((mx, my))
        if is_hover:
            hovered_any = True
        if is_sel:
            selected_item = item

        bg = COLOR_CARD_HOVER if (is_sel or is_hover) else COLOR_CARD_BG
        border = COLOR_HIGHLIGHT if is_sel else item["color"]
        pygame.draw.rect(screen, bg, r, border_radius=8)
        pygame.draw.rect(screen, border, r, 2 if is_sel else 1, border_radius=8)

        # Визуал слева
        icon_center = (r.x + 48, r.centery)
        if item["kind"] == "monster":
            spr = get_enemy_sprite(item["key"], (68, 68), "idle", 0, -1)
            if spr:
                screen.blit(spr, spr.get_rect(center=icon_center))
            else:
                pygame.draw.circle(screen, item["color"], icon_center, 22)
        elif item["kind"] in ("god", "weather"):
            pygame.draw.circle(screen, (26, 34, 48), icon_center, 25)
            pygame.draw.circle(screen, item["color"], icon_center, 25, 2)
            emblem = "☀" if item["kind"] == "weather" else item["name"][0].upper()
            emb_surf = get_font(22, bold=True).render(emblem, True, item["color"])
            screen.blit(emb_surf, emb_surf.get_rect(center=icon_center))
        else:
            spr = get_tower_sprite(item["key"], (58, 66), 1)
            if spr:
                screen.blit(spr, spr.get_rect(center=icon_center))
            else:
                pygame.draw.circle(screen, item["color"], icon_center, 22)

        # Краткая инфа справа от иконки
        tx = r.x + 92
        max_text_w = r.w - 100
        name_s = font_mid.render(item["name"], True, item["color"])
        if name_s.get_width() > max_text_w:
            name_s = font_small.render(item["name"], True, item["color"])
        screen.blit(name_s, (tx, r.y + 18))

        if item["kind"] == "monster":
            d = item["data"]
            sub1 = f"HP: {d.get('hp', '?')}   Ск: {d.get('speed', '?')}"
            sub2 = f"Награда: {d.get('reward', 0)}" + ("  ★ БОСС" if d.get("is_boss") else "")
        elif item["kind"] == "rune":
            st1 = item["data"].get(1, {})
            dmg = st1.get("damage")
            sub1 = f"Урон ур.1: {dmg}" if dmg is not None else "Аура поддержки"
            sub2 = f"Радиус: {st1.get('range', 0)}"
        elif item["kind"] == "god":
            d = item["data"]
            sub1 = f"+ {d.get('bonus_text', '')}"
            sub2 = f"- {d.get('malus_text', '')}"
        elif item["kind"] == "weather":
            sub1 = f"Шанс: {int(round(WEATHER_CHANCE * 100))}% на волну"
            sub2 = item["data"].get("desc", "")
        else:
            d = item["data"]
            lbl = "Урон/с" if d.get("attack_mode") == "aura" else "Урон"
            sub1 = f"{lbl}: {d.get('damage', 0)}"
            sub2 = f"Радиус: {d.get('range', 0)}"

        def _fit_sub(txt):
            while font_small.size(txt)[0] > max_text_w and len(txt) > 4:
                txt = txt[:-4] + "..."
            return txt

        screen.blit(font_small.render(_fit_sub(sub1), True, COLOR_TEXT), (tx, r.y + 48))
        screen.blit(font_small.render(_fit_sub(sub2), True, COLOR_TEXT_DIM), (tx, r.y + 70))


        # Счётчик добавленных в волну монстров прямо на карточке
        if wave_builder and item["key"] in wave_counts:
            cnt_txt = font_mid.render(f"×{wave_counts[item['key']]}", True, (120, 240, 140))
            screen.blit(cnt_txt, (r.right - cnt_txt.get_width() - 10, r.y + 14))

        # Замок поверх закрытого контента
        lock_tab = "monsters" if item["kind"] == "monster" else ("runes" if item["kind"] == "rune" else "recipes")
        is_locked, lock_reason = _get_bestiary_lock_info(lock_tab, item["key"], save_data)
        if is_locked and not wave_builder:
            lock_ov = pygame.Surface((r.width, r.height), pygame.SRCALPHA)
            lock_ov.fill((10, 12, 18, 185))
            screen.blit(lock_ov, r.topleft)
            pygame.draw.rect(screen, (195, 95, 95), r, 2, border_radius=8)
            lt1 = get_font(15, bold=True).render("🔒 ЗАБЛОКИРОВАНО", True, (255, 130, 130))
            screen.blit(lt1, lt1.get_rect(center=(r.centerx, r.centery - 11)))
            lt2 = get_font(13).render(lock_reason, True, (225, 205, 160))
            screen.blit(lt2, lt2.get_rect(center=(r.centerx, r.centery + 12)))


    if get_bestiary_max_scroll(tab) > 0:
        hint = font_small.render("Колесо мыши — прокрутка списка", True, COLOR_TEXT_DIM)
        screen.blit(hint, (WIDTH - hint.get_width() - 30, 110))

    popup_rect = None
    if selected_item is not None and not wave_builder:
        popup_rect = _draw_bestiary_popup(screen, selected_item)

    if wave_builder:
        for btn in get_wave_builder_buttons():
            r = btn["rect"]
            is_hover = r.collidepoint((mx, my))
            if is_hover:
                hovered_any = True
            bg = COLOR_BTN_HOVER if is_hover else COLOR_BTN_BG
            border = (120, 220, 120) if btn["action"] == "apply" else COLOR_BTN_BORDER
            pygame.draw.rect(screen, bg, r, border_radius=8)
            pygame.draw.rect(screen, border, r, 2, border_radius=8)
            btxt = get_font(20).render(btn["text"], True, COLOR_BTN_TEXT)
            screen.blit(btxt, btxt.get_rect(center=r.center))
    else:
        back_btn = get_bestiary_back_button()
        br = back_btn["rect"]
        if br.collidepoint((mx, my)):
            hovered_any = True
            pygame.draw.rect(screen, COLOR_BTN_HOVER, br, border_radius=8)
        else:
            pygame.draw.rect(screen, COLOR_BTN_BG, br, border_radius=8)
        pygame.draw.rect(screen, COLOR_BTN_BORDER, br, 2, border_radius=8)
        btxt = get_font(22).render(back_btn["text"], True, COLOR_BTN_TEXT)
        screen.blit(btxt, btxt.get_rect(center=br.center))

    return hovered_any, popup_rect

# ============================================================
#  3. ЛАВКА
# ============================================================
def get_shop_upgrade_rects(num_upgrades):
    cols = 2
    card_w, card_h, gap_x, gap_y = 520, 92, 24, 16
    total_w = cols * card_w + (cols - 1) * gap_x
    start_x = WIDTH // 2 - total_w // 2
    start_y = 140
    rects = []
    for i in range(num_upgrades):
        row = i // cols
        col = i % cols
        rects.append(pygame.Rect(
            start_x + col * (card_w + gap_x),
            start_y + row * (card_h + gap_y),
            card_w,
            card_h,
        ))
    return rects

def get_shop_back_button():
    btn_w, btn_h = 160, 50
    return {
        "rect": pygame.Rect(WIDTH // 2 - btn_w // 2, HEIGHT - 80, btn_w, btn_h),
        "text": "Назад",
        "action": "back",
    }


def draw_shop_screen(screen, save_data, upgrades_list, get_price_func):
    screen.fill(COLOR_BG)
    font_huge = get_font(36, bold=True)
    font_big = get_font(24)
    font_card = get_font(18)
    font_mid = get_font(16)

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

        screen.blit(font_big.render(upgrade["name"], True, COLOR_TEXT), (rect.x + 80, rect.y + 12))
        screen.blit(font_card.render(upgrade["desc"], True, COLOR_TEXT_DIM), (rect.x + 80, rect.y + 45))

        level_surf = font_mid.render(f"{current_level}/{max_level}", True, COLOR_TEXT)
        screen.blit(level_surf, level_surf.get_rect(midright=(rect.right - 160, rect.centery)))

        if is_maxed:
            price_text, price_color = "MAX", (120, 220, 120)
        else:
            price_text = f"{price}"
            price_color = (255, 220, 100) if can_afford else (180, 80, 80)

        price_surf = font_big.render(price_text, True, price_color)
        screen.blit(price_surf, price_surf.get_rect(midright=(rect.right - 20, rect.centery)))

    from game.progression.unlocks import UNLOCKABLE_MONSTERS, is_monster_unlocked

    m_title = get_font(22, bold=True).render("Открытие новых врагов в забегах:", True, COLOR_HIGHLIGHT)
    screen.blit(m_title, m_title.get_rect(center=(WIDTH // 2, 595)))

    for idx, (mkey, mrect) in enumerate(get_shop_monster_rects()):
        cfg = UNLOCKABLE_MONSTERS[mkey]
        mname = ENEMY_TYPES.get(mkey, {}).get("name", mkey)
        unlocked = is_monster_unlocked(save_data, mkey)
        can_buy = (not unlocked) and save_data.get("silver", 0) >= cfg["price"]
        is_hov = mrect.collidepoint((mx, my)) and can_buy
        if is_hov:
            hovered = 100 + idx

        bg = (34, 58, 44) if unlocked else (COLOR_BTN_HOVER if is_hov else COLOR_BTN_BG)
        border = (120, 230, 140) if unlocked else (COLOR_HIGHLIGHT if is_hov else COLOR_BTN_BORDER)
        pygame.draw.rect(screen, bg, mrect, border_radius=8)
        pygame.draw.rect(screen, border, mrect, 2, border_radius=8)

        header = f"{mname} — ОТКРЫТО" if unlocked else f"{mname} — Открыть ({cfg['price']} серебра)"
        screen.blit(get_font(18, bold=True).render(header, True, (180, 255, 190) if unlocked else COLOR_TEXT), (mrect.x + 16, mrect.y + 12))
        screen.blit(get_font(14).render(cfg["hint"], True, COLOR_TEXT_DIM), (mrect.x + 16, mrect.y + 44))

    back_btn = get_shop_back_button()
    back_rect = back_btn["rect"]
    if back_rect.collidepoint(mx, my):
        pygame.draw.rect(screen, COLOR_BTN_HOVER, back_rect, border_radius=8)
    else:
        pygame.draw.rect(screen, COLOR_BTN_BG, back_rect, border_radius=8)
    pygame.draw.rect(screen, COLOR_BTN_BORDER, back_rect, 2, border_radius=8)
    back_txt = font_big.render(back_btn["text"], True, COLOR_BTN_TEXT)
    screen.blit(back_txt, back_txt.get_rect(center=back_rect.center))

    return hovered


def get_shop_monster_rects():
    from game.progression.unlocks import UNLOCKABLE_MONSTERS
    cols = 2
    card_w, card_h, gap_x, gap_y = 520, 76, 24, 14
    total_w = cols * card_w + (cols - 1) * gap_x
    start_x = WIDTH // 2 - total_w // 2
    start_y = 625
    rects = []
    for i, mkey in enumerate(UNLOCKABLE_MONSTERS.keys()):
        r, c = i // cols, i % cols
        rects.append((mkey, pygame.Rect(start_x + c * (card_w + gap_x), start_y + r * (card_h + gap_y), card_w, card_h)))
    return rects

# ============================================================
#  4. НАСТРОЙКИ
# ============================================================
DROPDOWN_VISIBLE = 6


def get_settings_sliders():
    slider_w, track_h = 400, 12
    start_x = WIDTH // 2 - slider_w // 2
    y_music = HEIGHT // 2 - 190
    return [
        {"rect": pygame.Rect(start_x, y_music, slider_w, track_h), "action": "music"},
        {"rect": pygame.Rect(start_x, y_music + 70, slider_w, track_h), "action": "sfx"},
    ]


def get_settings_buttons(resolution_name="1920x1080"):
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


def get_resolution_items(labels, scroll=0):
    res_btn = get_settings_buttons()[0]["rect"]
    item_h, step = 44, 4
    visible_bottom = HEIGHT - 10
    items = []
    for i, lab in enumerate(labels):
        y = res_btn.bottom + 4 + (i - scroll) * (item_h + step)
        if y + item_h > visible_bottom:
            break
        if y < res_btn.bottom:
            continue
        items.append({"rect": pygame.Rect(res_btn.x, y, res_btn.w, item_h), "label": lab, "idx": i})
    return items


def draw_slider(screen, slider, value):
    font_mid = get_font(16)
    rect = slider["rect"]
    pygame.draw.rect(screen, (40, 40, 55), rect, border_radius=6)
    fill_w = int(rect.w * value)
    if fill_w > 0:
        pygame.draw.rect(screen, (120, 180, 120), (rect.x, rect.y, fill_w, rect.h), border_radius=6)
    pygame.draw.rect(screen, COLOR_BTN_BORDER, rect, 2, border_radius=6)

    handle_x = rect.x + int(rect.w * value)
    pygame.draw.circle(screen, (255, 220, 100), (handle_x, rect.centery), 13)
    pygame.draw.circle(screen, (80, 80, 90), (handle_x, rect.centery), 13, 2)

    label = "Музыка" if slider["action"] == "music" else "Звуки"
    label_surf = font_mid.render(label, True, COLOR_TEXT)
    screen.blit(label_surf, label_surf.get_rect(midbottom=(rect.centerx, rect.y - 6)))
    pct_surf = font_mid.render(f"{int(value * 100)}%", True, COLOR_TEXT_DIM)
    screen.blit(pct_surf, pct_surf.get_rect(midleft=(rect.right + 15, rect.centery)))


def draw_settings_screen(screen, fullscreen, music_vol, sfx_vol,
                         dropdown_open=False, res_labels=None, res_idx=1,
                         resolution_name="1920x1080", dropdown_scroll=0):
    if res_labels is None:
        res_labels = ["1280x720", "1600x900", "1920x1080", "2560x1440"]
    screen.fill(COLOR_BG)
    font_huge = get_font(36, bold=True)
    font_big = get_font(24)
    font_mid = get_font(16)
    font_small = get_font(13)

    title = font_huge.render("НАСТРОЙКИ", True, COLOR_HIGHLIGHT)
    screen.blit(title, title.get_rect(center=(WIDTH // 2, 80)))
    hint = font_small.render("Тяни ползунок мышью или кликай по дорожке", True, COLOR_TEXT_DIM)
    screen.blit(hint, hint.get_rect(center=(WIDTH // 2, 120)))

    for slider in get_settings_sliders():
        value = music_vol if slider["action"] == "music" else sfx_vol
        draw_slider(screen, slider, value)

    mx, my = pygame.mouse.get_pos()
    hovered = -1

    for i, btn in enumerate(get_settings_buttons(resolution_name)):
        rect = btn["rect"]
        is_hover = rect.collidepoint(mx, my)
        txt = f"Полный экран: {'ВКЛ' if fullscreen else 'ВЫКЛ'}" if btn["action"] == "fullscreen" else btn["text"]

        if is_hover:
            hovered = i
            pygame.draw.rect(screen, COLOR_BTN_HOVER, rect, border_radius=10)
        else:
            pygame.draw.rect(screen, COLOR_BTN_BG, rect, border_radius=10)
        pygame.draw.rect(screen, COLOR_BTN_BORDER, rect, 3, border_radius=10)

        txt_surf = font_big.render(txt, True, COLOR_BTN_TEXT)
        screen.blit(txt_surf, txt_surf.get_rect(center=rect.center))

    if dropdown_open:
        items = get_resolution_items(res_labels, dropdown_scroll)
        for item in items:
            r = item["rect"]
            is_cur = item["idx"] == res_idx
            is_hover = r.collidepoint(mx, my)
            bg = COLOR_BTN_HOVER if is_hover else ((60, 95, 70) if is_cur else COLOR_BTN_BG)
            pygame.draw.rect(screen, bg, r, border_radius=8)
            pygame.draw.rect(screen, COLOR_BTN_BORDER, r, 2, border_radius=8)
            mark = "✓ " if is_cur else ""
            surf = font_mid.render(f"{mark}{item['label']}", True, COLOR_BTN_TEXT)
            screen.blit(surf, surf.get_rect(midleft=(r.x + 20, r.centery)))

        if len(res_labels) > DROPDOWN_VISIBLE and items:
            top = items[0]["rect"].y
            bottom = items[-1]["rect"].bottom
            track = pygame.Rect(items[0]["rect"].right + 6, top, 6, bottom - top)
            pygame.draw.rect(screen, (40, 40, 55), track, border_radius=3)
            max_scroll = max(1, len(res_labels) - DROPDOWN_VISIBLE)
            bar_h = max(24, int(track.h * DROPDOWN_VISIBLE / len(res_labels)))
            bar_y = track.y + int((dropdown_scroll / max_scroll) * (track.h - bar_h))
            pygame.draw.rect(screen, (150, 150, 180), (track.x, bar_y, track.w, bar_h), border_radius=3)

    return hovered
# ============================================================
#  ЭКРАН СЕТЕВОГО ЛОББИ (3 ДЕЙСТВИЯ: СОЗДАТЬ / СПИСОК / НАПРЯМУЮ)
# ============================================================
def get_lobby_tab_buttons():
    cx = WIDTH // 2
    w, h, gap = 250, 50, 16
    total_w = w * 3 + gap * 2
    sx = cx - total_w // 2
    return [
        {"rect": pygame.Rect(sx, 200, w, h),               "text": "1. Создать лобби",        "action": "tab_create"},
        {"rect": pygame.Rect(sx + (w + gap), 200, w, h),   "text": "2. Список лобби",         "action": "tab_list"},
        {"rect": pygame.Rect(sx + (w + gap)*2, 200, w, h), "text": "3. Подключиться напрямую", "action": "tab_direct"},
    ]


def get_lobby_action_buttons(tab):
    cx = WIDTH // 2
    buttons = list(get_lobby_tab_buttons())
    if tab == "create":
        buttons.extend([
            {"rect": pygame.Rect(cx - 290, 300, 280, 52), "text": "Режим: Общая таверна",    "action": "mode_coop"},
            {"rect": pygame.Rect(cx + 10,  300, 280, 52), "text": "Режим: Две таверны (PvP)", "action": "mode_versus"},
            {"rect": pygame.Rect(cx - 290, 385, 580, 56), "text": "Открыть лобби (Хост)",     "action": "host"},
            {"rect": pygame.Rect(cx - 290, 465, 580, 58), "text": "Начать сетевую игру",      "action": "start_mp"},
        ])
    elif tab == "list":
        buttons.extend([
            {"rect": pygame.Rect(cx - 290, 280, 580, 46), "text": "Обновить список лобби",    "action": "refresh_list"},
        ])
    elif tab == "direct":
        buttons.extend([
            {"rect": pygame.Rect(cx - 290, 410, 380, 56), "text": "Подключиться по IP",       "action": "join"},
            {"rect": pygame.Rect(cx + 110, 410, 180, 56), "text": "Сохранить IP",             "action": "save_ip"},
        ])

    buttons.append({"rect": pygame.Rect(cx - 180, HEIGHT - 95, 360, 48), "text": "Назад в меню", "action": "back"})
    return buttons


def get_lobby_list_item_rects(lobbies):
    cx = WIDTH // 2
    rects = []
    y = 345
    for lob in lobbies[:5]:
        rects.append((lob, pygame.Rect(cx - 340, y, 680, 64)))
        y += 74
    return rects


def draw_lobby_screen(screen, state, local_ip="127.0.0.1", discovered=None, saved_servers=None, upnp_status=""):
    bg, stars = _get_prepare_bg()
    screen.blit(bg, (0, 0))
    t = pygame.time.get_ticks() / 1000.0
    for sx, sy in stars:
        brightness = max(80, min(255, int(150 + 100 * math.sin(t * 2 + sx))))
        pygame.draw.circle(screen, (brightness, brightness, brightness), (sx, sy), 1)

    title = get_font(38, bold=True).render("МУЛЬТИПЛЕЕР (2 ИГРОКА)", True, COLOR_HIGHLIGHT)
    screen.blit(title, title.get_rect(center=(WIDTH // 2, 95)))

    sub = get_font(17).render(
        f"Ваш локальный / VPN IP: {local_ip}   |   {upnp_status or 'Порт: 25565'}",
        True, (185, 200, 215),
    )
    screen.blit(sub, sub.get_rect(center=(WIDTH // 2, 145)))

    tab = getattr(state, "mp_lobby_tab", "create")
    mx, my = pygame.mouse.get_pos()
    hovered = -1
    buttons = get_lobby_action_buttons(tab)

    for i, btn in enumerate(buttons):
        rect = btn["rect"]
        act = btn["action"]
        is_selected = (
            (act == "tab_create" and tab == "create")
            or (act == "tab_list" and tab == "list")
            or (act == "tab_direct" and tab == "direct")
            or (act == "mode_coop" and state.mp_mode == "coop")
            or (act == "mode_versus" and state.mp_mode == "versus")
        )
        can_click = (act != "start_mp") or (state.mp_role == "host" and state.mp_peer_connected)

        if rect.collidepoint((mx, my)) and can_click:
            hovered = i

        bg_col = (53, 61, 64) if not can_click else (
            (150, 128, 79) if is_selected else (COLOR_BTN_HOVER if hovered == i else COLOR_BTN_BG)
        )
        pygame.draw.rect(screen, bg_col, rect, border_radius=8)
        pygame.draw.rect(
            screen,
            COLOR_HIGHLIGHT if (is_selected or hovered == i) and can_click else COLOR_BTN_BORDER,
            rect,
            2,
            border_radius=8,
        )
        txt = get_font(19, bold=True).render(
            btn["text"], True, COLOR_BTN_TEXT if can_click else COLOR_TEXT_DIM
        )
        screen.blit(txt, txt.get_rect(center=rect.center))

    # Содержимое активной вкладки
    if tab == "create":
        hint = get_font(16).render(
            "1) Выберите режим   2) Нажмите «Открыть лобби»   3) Передайте свой IP другу",
            True, COLOR_TEXT_DIM,
        )
        screen.blit(hint, hint.get_rect(center=(WIDTH // 2, 560)))

    elif tab == "list":
        all_lobbies = list((discovered or {}).values())
        for addr in (saved_servers or []):
            if not any(l["ip"] == addr for l in all_lobbies):
                all_lobbies.append({
                    "name": f"Сохранённый сервер ({addr})",
                    "mode": "coop / pvp",
                    "ip": addr,
                    "port": 25565,
                    "source": "Избранное",
                })

        if not all_lobbies:
            empty = get_font(18).render(
                "Открытых лобби не найдено. Нажмите «Обновить» или подключитесь напрямую по IP.",
                True, COLOR_TEXT_DIM,
            )
            screen.blit(empty, empty.get_rect(center=(WIDTH // 2, 430)))
        else:
            for idx, (lob, lrect) in enumerate(get_lobby_list_item_rects(all_lobbies)):
                is_hov = lrect.collidepoint((mx, my))
                if is_hov:
                    hovered = 50 + idx
                pygame.draw.rect(screen, COLOR_CARD_HOVER if is_hov else COLOR_CARD_BG, lrect, border_radius=8)
                pygame.draw.rect(screen, COLOR_HIGHLIGHT if is_hov else COLOR_BTN_BORDER, lrect, 2, border_radius=8)

                mode_lbl = "Общая таверна" if lob["mode"] == "coop" else ("Две таверны" if lob["mode"] == "versus" else lob["mode"])
                t1 = get_font(18, bold=True).render(f"{lob['name']}  [{mode_lbl}]", True, COLOR_TEXT)
                t2 = get_font(15).render(f"Адрес: {lob['ip']}  ({lob.get('source', 'Сеть')})  — клик для входа", True, COLOR_TEXT_DIM)
                screen.blit(t1, (lrect.x + 18, lrect.y + 10))
                screen.blit(t2, (lrect.x + 18, lrect.y + 36))

    elif tab == "direct":
        ip_box = pygame.Rect(WIDTH // 2 - 290, 320, 580, 56)
        pygame.draw.rect(screen, (22, 30, 42), ip_box, border_radius=8)
        pygame.draw.rect(screen, COLOR_HIGHLIGHT, ip_box, 2, border_radius=8)
        ip_lbl = get_font(20).render(f"IP или IP:ПОРТ Хоста:   {state.mp_ip_input}_", True, COLOR_TEXT)
        screen.blit(ip_lbl, ip_lbl.get_rect(center=ip_box.center))

    # Строка статуса
    status_text = state.mp_status or "Выберите нужное действие выше"
    st_color = (120, 235, 145) if state.mp_peer_connected else (235, 200, 120)
    st_surf = get_font(18, bold=True).render(status_text, True, st_color)
    screen.blit(st_surf, st_surf.get_rect(center=(WIDTH // 2, HEIGHT - 145)))

    return hovered

# ============================================================
#  ПАНЕЛЬ ОТПРАВКИ ВОЛНЫ СОПЕРНИКУ (РЕЖИМ «ДВЕ ТАВЕРНЫ»)
# ============================================================
def get_versus_builder_rects():
    from game.core.net_sync import VERSUS_MONSTER_COSTS
    keys = list(VERSUS_MONSTER_COSTS.keys())
    panel = pygame.Rect(WIDTH // 2 - 420, 140, 840, 680)
    items = []
    cols = 3
    bw, bh, gx, gy = 250, 56, 18, 14
    sx = panel.x + 27
    sy = panel.y + 115
    for i, k in enumerate(keys):
        r, c = i // cols, i % cols
        items.append((k, pygame.Rect(sx + c * (bw + gx), sy + r * (bh + gy), bw, bh)))
    clear_btn = pygame.Rect(panel.x + 40, panel.bottom - 68, 220, 44)
    close_btn = pygame.Rect(panel.right - 260, panel.bottom - 68, 220, 44)
    return panel, items, clear_btn, close_btn

def draw_versus_builder_overlay(screen, state):
    from game.core.config import ENEMY_TYPES
    from game.core.net_sync import VERSUS_MONSTER_COSTS

    panel, items, clear_btn, close_btn = get_versus_builder_rects()
    overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
    overlay.fill((8, 12, 20, 190))
    screen.blit(overlay, (0, 0))

    pygame.draw.rect(screen, (26, 35, 48), panel, border_radius=12)
    pygame.draw.rect(screen, COLOR_HIGHLIGHT, panel, 2, border_radius=12)

    title = get_font(26, bold=True).render("ОТПРАВИТЬ ОРДУ СОПЕРНИКУ", True, COLOR_HIGHLIGHT)
    screen.blit(title, title.get_rect(center=(panel.centerx, panel.y + 34)))

    info = get_font(18, bold=True).render(
        f"Очки найма: {state.versus_budget}   |   В отряде для врага: {len(state.versus_send_queue)} монстров",
        True, (150, 230, 175),
    )
    screen.blit(info, info.get_rect(center=(panel.centerx, panel.y + 72)))

    mx, my = pygame.mouse.get_pos()
    for etype, rect in items:
        cost = VERSUS_MONSTER_COSTS[etype]
        name = ENEMY_TYPES.get(etype, {}).get("name", etype)
        cnt = state.versus_send_queue.count(etype)
        can_buy = state.versus_budget >= cost
        hover = rect.collidepoint((mx, my)) and can_buy

        bg = (55, 75, 65) if hover else ((38, 48, 62) if can_buy else (28, 32, 40))
        pygame.draw.rect(screen, bg, rect, border_radius=7)
        pygame.draw.rect(screen, COLOR_HIGHLIGHT if hover else COLOR_BTN_BORDER, rect, 1, border_radius=7)

        lbl = f"{name} ({cost})" + (f"  ×{cnt}" if cnt > 0 else "")
        ts = get_font(16, bold=(cnt > 0)).render(lbl, True, COLOR_TEXT if can_buy else COLOR_TEXT_DIM)
        screen.blit(ts, ts.get_rect(center=rect.center))

    for btn, text in ((clear_btn, "Сбросить отряд"), (close_btn, "Готово [V]")):
        hov = btn.collidepoint((mx, my))
        pygame.draw.rect(screen, COLOR_BTN_HOVER if hov else COLOR_BTN_BG, btn, border_radius=7)
        pygame.draw.rect(screen, COLOR_HIGHLIGHT if hov else COLOR_BTN_BORDER, btn, 2, border_radius=7)
        ts = get_font(18, bold=True).render(text, True, COLOR_BTN_TEXT)
        screen.blit(ts, ts.get_rect(center=btn.center))
        # ============================================================
#  ЭКРАН ДОСТИЖЕНИЙ И РАЗБЛОКИРОВКИ МОНСТРОВ
# ============================================================
def get_achievements_ui_rects():
    from game.progression.unlocks import UNLOCKABLE_MONSTERS
    back_btn = pygame.Rect(WIDTH // 2 - 180, HEIGHT - 78, 360, 48)
    monster_rects = []
    rx = WIDTH - 620
    ry = 180
    for mkey in UNLOCKABLE_MONSTERS:
        monster_rects.append((mkey, pygame.Rect(rx, ry, 540, 105)))
        ry += 120
    return back_btn, monster_rects


def draw_achievements_screen(screen, save_data, scroll=0):
    from game.core.config import ENEMY_TYPES
    from game.progression.unlocks import (
        ACHIEVEMENTS, UNLOCKABLE_MONSTERS, is_monster_unlocked, ensure_unlock_fields,
    )
    ensure_unlock_fields(save_data)

    overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
    overlay.fill((10, 14, 22, 238))
    screen.blit(overlay, (0, 0))

    title = get_font(36, bold=True).render("ДОСТИЖЕНИЯ И ОТКРЫТИЯ", True, COLOR_HIGHLIGHT)
    screen.blit(title, title.get_rect(center=(WIDTH // 2, 55)))

    silver_txt = get_font(22, bold=True).render(f"Серебро в казне: {save_data.get('silver', 0)}", True, (255, 220, 100))
    screen.blit(silver_txt, silver_txt.get_rect(center=(WIDTH // 2, 98)))

    # Левая колонка: 10 достижений
    hdr_left = get_font(22, bold=True).render("Достижения (открывают руны и рецепты):", True, COLOR_TEXT)
    screen.blit(hdr_left, (80, 138))

    done_set = set(save_data.get("unlocked_achievements", []))
    y = 180 - scroll
    for ach_id, cfg in ACHIEVEMENTS.items():
        box = pygame.Rect(80, y, 1140, 74)
        if 145 <= box.bottom and box.top <= HEIGHT - 95:
            is_done = ach_id in done_set
            cur = min(cfg["target"], cfg["progress_fn"](save_data, None))
            bg = (34, 58, 44) if is_done else (28, 36, 48)
            border = (120, 230, 140) if is_done else COLOR_BTN_BORDER
            pygame.draw.rect(screen, bg, box, border_radius=8)
            pygame.draw.rect(screen, border, box, 2 if is_done else 1, border_radius=8)

            status_mark = "✓ " if is_done else ""
            t_name = get_font(19, bold=True).render(
                f"{status_mark}{cfg['name']} — {cfg['desc']}",
                True, (170, 255, 185) if is_done else COLOR_TEXT,
            )
            screen.blit(t_name, (box.x + 16, box.y + 10))

            t_rew = get_font(15).render(
                f"Награда: {cfg['reward_text']}   |   Прогресс: {cur} / {cfg['target']}",
                True, (235, 205, 130) if is_done else COLOR_TEXT_DIM,
            )
            screen.blit(t_rew, (box.x + 16, box.y + 42))
        y += 82

    # Правая колонка: монстры за серебро
    hdr_right = get_font(22, bold=True).render("Новые монстры (за серебро):", True, COLOR_TEXT)
    screen.blit(hdr_right, (WIDTH - 620, 138))

    mx, my = pygame.mouse.get_pos()
    hovered = -1
    back_btn, monster_rects = get_achievements_ui_rects()

    for idx, (mkey, rect) in enumerate(monster_rects):
        cfg = UNLOCKABLE_MONSTERS[mkey]
        mname = ENEMY_TYPES.get(mkey, {}).get("name", mkey)
        unlocked = is_monster_unlocked(save_data, mkey)
        can_buy = (not unlocked) and save_data.get("silver", 0) >= cfg["price"]
        if rect.collidepoint((mx, my)) and can_buy:
            hovered = idx

        bg = (34, 58, 44) if unlocked else ((55, 72, 65) if hovered == idx else (30, 38, 50))
        pygame.draw.rect(screen, bg, rect, border_radius=8)
        pygame.draw.rect(screen, (120, 230, 140) if unlocked else COLOR_BTN_BORDER, rect, 2, border_radius=8)

        lbl = f"{mname} — ОТКРЫТО" if unlocked else f"{mname} — Открыть за {cfg['price']} серебра"
        screen.blit(get_font(19, bold=True).render(lbl, True, (180, 255, 190) if unlocked else COLOR_HIGHLIGHT), (rect.x + 16, rect.y + 14))
        screen.blit(get_font(15).render(cfg["hint"], True, COLOR_TEXT_DIM), (rect.x + 16, rect.y + 52))

    if back_btn.collidepoint((mx, my)):
        hovered = 99
    pygame.draw.rect(screen, COLOR_BTN_HOVER if hovered == 99 else COLOR_BTN_BG, back_btn, border_radius=8)
    pygame.draw.rect(screen, COLOR_HIGHLIGHT if hovered == 99 else COLOR_BTN_BORDER, back_btn, 2, border_radius=8)
    btxt = get_font(20, bold=True).render("Назад в меню", True, COLOR_BTN_TEXT)
    screen.blit(btxt, btxt.get_rect(center=back_btn.center))

    return hovered
