# ============================================================
#  MENU_SCREENS.PY — экраны вне боя: Главное меню, Бестиарий, Лавка, Настройки
#  Расположение: ui/menu_screens.py
# ============================================================

import math
from collections import Counter
from functools import lru_cache
import random
import pygame

from game.core.config import (
    WIDTH, HEIGHT,
    COLOR_BG, COLOR_UI_BG, COLOR_TEXT, COLOR_TEXT_DIM,
    COLOR_BTN_BG, COLOR_BTN_HOVER, COLOR_BTN_BORDER, COLOR_BTN_TEXT,
    COLOR_CARD_BG, COLOR_CARD_BORDER, COLOR_CARD_HOVER,
    COLOR_HIGHLIGHT, ENEMY_TYPES, get_font,
)
from ui.workshop import (draw_shop_screen, get_shop_back_button, get_shop_monster_rects,
                         get_shop_upgrade_rects)
from game.progression.pantheon import PATRON_GODS, WEATHER_EVENTS, WEATHER_CHANCE
from game.waves.waves_setup import BOSS_TYPES
from game.enemies.enemy_abilities import get_ability_description
from game.towers.towers_setup import (
    RUNE_COLORS, RUNE_STATS, RUNE_EFFECTS, RUNE_COMBAT_PROPS,
    RECIPES, SCHOOL_LABELS, MODE_LABELS, get_effect_description,
)
from ui.tavern_menu import draw_prepare_screen, get_prepare_buttons, _art, _label
from game.media.sprites_loader import get_enemy_sprite, get_tower_sprite, get_sprite
from ui.enemy_fx import ANIMATED
from ui.patron_fx import emblem
from ui.menu_panels import (DROPDOWN_VISIBLE, draw_settings_screen, get_resolution_items,
                            get_settings_buttons, get_settings_sliders)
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
# ============================================================
#  2. БЕСТИАРИЙ (СЕТКА И ПОДГОТОВКА ДАННЫХ)
# ============================================================
BESTIARY_COLS = 3
BESTIARY_CELL_W = 214
BESTIARY_CELL_H = 118
BESTIARY_GAP_X = 9
BESTIARY_GAP_Y = 9
BESTIARY_START_Y = 194
BOOK_LIST = pygame.Rect(222, BESTIARY_START_Y, 660, 641)


def get_bestiary_tab_buttons():
    tabs = [
        ("Монстры", "monsters"),
        ("Башни", "towers"),
        ("Боги и Погода", "pantheon"),
    ]
    btn_w, btn_h, gap = 200, 42, 16
    total_w = btn_w * len(tabs) + gap * (len(tabs) - 1)
    start_x = BOOK_LIST.centerx - total_w // 2
    y = 132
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
    start_x = BOOK_LIST.left
    visible_bottom = BOOK_LIST.bottom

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
            if rect.colliderect(BOOK_LIST):
                item_copy = dict(item)
                item_copy["rect"] = rect
                visible_items.append(item_copy)

        cur_y += rows * (BESTIARY_CELL_H + BESTIARY_GAP_Y) + 12

    return visible_headers, visible_items, cur_y


def get_bestiary_grid_items(tab, scroll=0):
    """Возвращает видимые карточки таблицы с их прямоугольниками."""
    _, visible_items, _ = _layout_bestiary(tab, scroll)
    for item in visible_items:
        item["rect"] = item["rect"].clip(BOOK_LIST)
    return visible_items, len(visible_items)


def get_bestiary_max_scroll(tab):
    """Максимальный сдвиг прокрутки для вкладки Бестиария."""
    _, _, total_h = _layout_bestiary(tab, 0)
    visible_h = BOOK_LIST.height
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


INK = (51, 30, 21)
RUST = (126, 46, 26)
BRASS = (148, 97, 50)
PAGE_X = 1354


def _inscribe(screen, line, x, y, size, color=INK, width=610, bold=False):
    font = get_font(size, bold=bold)
    while size > 13 and font.size(line)[0] > width:
        size -= 1
        font = get_font(size, bold=bold)
    glyph = font.render(line, True, color)
    screen.blit(glyph, glyph.get_rect(center=(x, y)))


def _illustration(screen, item, pos, size, animate=False):
    key, kind = item["key"], item["kind"]
    if kind == "monster":
        moving = animate and key in ANIMATED
        frame = (pygame.time.get_ticks() // 185) % 4 if moving else 0
        sprite = get_enemy_sprite(key, (size, size), "walk" if moving else "idle", frame, -1)
    elif kind == "god":
        sprite = emblem(key.removeprefix("god_"), size)
    elif kind == "weather":
        sprite = _weather_seal(key, size)
    else:
        sprite = get_tower_sprite(key, (size, size), 1)
    if sprite:
        screen.blit(sprite, sprite.get_rect(center=pos))


@lru_cache(maxsize=12)
def _weather_seal(key, size):
    seal = pygame.Surface((200, 200), pygame.SRCALPHA)
    pygame.draw.circle(seal, (35, 44, 58), (100, 100), 75)
    pygame.draw.circle(seal, BRASS, (100, 100), 80, 3)
    color = WEATHER_EVENTS[key.removeprefix("weather_")]["color"]
    if key == "weather_blood_moon":
        pygame.draw.circle(seal, color, (100, 100), 51)
        pygame.draw.circle(seal, (35, 44, 58), (119, 87), 42)
    elif key == "weather_storm":
        pygame.draw.polygon(seal, color, [(107,39),(62,108),(94,108),(83,161),(140,88),(107,88)])
    elif key == "weather_blizzard":
        for i in range(6):
            direction = pygame.Vector2(1, 0).rotate(60*i)
            origin = pygame.Vector2(100, 100)
            pygame.draw.line(seal, color, origin, origin+direction*56, 6)
            for a in (-40, 40):
                p = origin + direction*30
                pygame.draw.line(seal, color, p, p+direction.rotate(a)*22, 5)
    else:
        for i in range(4):
            x = 49 + (i%2)*18
            pygame.draw.line(seal, color, (x, 65+i*24), (x+83, 65+i*24), 7)
    return pygame.transform.smoothscale(seal, (size, size))


def _entry_lock(item, save_data):
    group = {"monster": "monsters", "rune": "runes", "recipe": "recipes"}.get(item["kind"])
    return _get_bestiary_lock_info(group, item["key"], save_data)[1] if group else ""


def _detail_rows(item):
    data = item["data"]
    if item["kind"] == "monster":
        rows = [("Описание", data["description"])] if data.get("description") else []
        for ability in data.get("abilities", []):
            desc = get_ability_description(ability, data)
            name, sep, body = desc.partition(": ")
            rows.append((name, body) if sep else ("Особенность", desc))
        return rows or [("Способности", "Обычный противник")]
    rows = []
    for line in _format_bestiary_details(item):
        title, _, body = line.partition(": ")
        if title != "По уровням":
            rows.append((title, body))
    return rows


def _entry_page(screen, item, lock):
    key, data = item["key"], item["data"]
    monster = item["kind"] == "monster"
    category = {"monster": "Босс" if key in BOSS_TYPES else "Противник",
                "rune": "Руна", "recipe": "Рецепт", "weather": "Погода", "god": "Покровитель"}
    _inscribe(screen, category[item["kind"]].upper(), PAGE_X, 101, 19, RUST, bold=True)
    _inscribe(screen, item["name"].removeprefix("Руна: "), PAGE_X, 150, 40, INK, 565, True)
    for radius in (141, 147):
        pygame.draw.circle(screen, BRASS, (PAGE_X, 339), radius, 1)
    for i in range(32):
        v = pygame.Vector2(1, 0).rotate(i*11.25)
        center = pygame.Vector2(PAGE_X, 339)
        pygame.draw.aaline(screen, RUST, center+v*147, center+v*(158 if i%4 == 0 else 151))
    _illustration(screen, item, (PAGE_X, 337), 267, True)
    y = 520
    if lock:
        _inscribe(screen, "Закрыто   ·   "+lock, PAGE_X, y, 20, RUST, bold=True)
        y += 38
    if monster:
        for i, (title, field) in enumerate((("Здоровье", "hp"), ("Скорость", "speed"), ("Награда", "reward"))):
            x = PAGE_X + (i-1)*188
            _inscribe(screen, title.upper(), x, y+5, 16, RUST, bold=True)
            _inscribe(screen, str(data.get(field, 0)), x, y+36, 27, bold=True)
        y += 77
    rows = _detail_rows(item)
    rune = item["kind"] == "rune"
    bottom = 688 if rune else 890
    for size in range(23, 15, -1):
        font = get_font(size)
        lines = [(title, _wrap_text(body, font, 562)) for title, body in rows]
        if y + sum(37+len(parts)*(size+4) for _, parts in lines) <= bottom:
            break
    for title, parts in lines:
        pygame.draw.polygon(screen, RUST, [(1045,y+11),(1053,y+2),(1061,y+11),(1053,y+20)])
        screen.blit(get_font(19, bold=True).render(title.upper(), True, RUST), (1075,y))
        y += 25
        for line in parts:
            screen.blit(font.render(line, True, INK), (1075,y))
            y += size+4
        y += 12
    if rune:
        columns = (1106, 1260, 1420, 1575)
        for x, label in zip(columns, ("Уровень", "Урон", "Радиус", "Скорость")):
            _inscribe(screen, label, x, 700, 19, RUST, bold=True)
        pygame.draw.line(screen, BRASS, (1040, 717), (1660, 717))
        for i, (level, stats) in enumerate(sorted(data.items())):
            values = (level, stats.get("damage"), stats.get("range"), stats.get("attack_speed"))
            for x, value in zip(columns, values):
                _inscribe(screen, str(value) if value is not None else "—", x, 736+30*i, 21)


def _wave_page(screen, counts):
    _inscribe(screen, f"Состав волны   ·   {sum(counts.values())}", PAGE_X, 142, 33, bold=True)
    _inscribe(screen, "ЛКМ добавляет врага, ПКМ убирает одного", PAGE_X, 195, 21, RUST)
    for i, (key, count) in enumerate(counts.items()):
        x, y = 1040 + (i//11)*317, 256 + i%11*55
        name = ENEMY_TYPES.get(key, {}).get("name", key)
        _inscribe(screen, name, x+116, y, 20, width=225)
        _inscribe(screen, f"×{count}", x+262, y, 19, RUST, 58, True)


def draw_bestiary_screen(screen, tab="monsters", selected_key=None, scroll=0,
                         wave_builder=False, custom_wave=None, save_data=None):
    book = get_sprite("bestiary-book.png", (WIDTH, HEIGHT))
    if book:
        screen.blit(book, (0, 0))
    else:
        screen.fill((236, 199, 144))
    mouse = pygame.mouse.get_pos()
    hovered = False
    counts = Counter(custom_wave or [])
    if wave_builder:
        tab = "monsters"
        _wave_page(screen, counts)
    _inscribe(screen, "Конструктор волны" if wave_builder else "БЕСТИАРИЙ",
              BOOK_LIST.centerx, 93, 36, RUST, bold=True)
    buttons = get_wave_builder_buttons() if wave_builder else get_bestiary_tab_buttons()+[get_bestiary_back_button()]
    for btn in buttons:
        rect = btn["rect"]
        hot = rect.collidepoint(mouse)
        hovered |= hot
        active = btn.get("tab") == tab or btn.get("action") == "apply"
        screen.blit(pygame.transform.smoothscale(_art(1 if active else 2, hot), rect.size), rect)
        _label(screen, btn["text"], 19, rect.center, limit=rect.w-48)

    headers, items, total = _layout_bestiary(tab, scroll)
    preview = None
    clip = screen.get_clip()
    screen.set_clip(clip.clip(BOOK_LIST))
    try:
        for title, rect in headers:
            _inscribe(screen, title, rect.centerx, rect.centery, 20, RUST, bold=True)
        for item in items:
            r = item["rect"]
            hot = BOOK_LIST.collidepoint(mouse) and r.collidepoint(mouse)
            if hot:
                hovered = True
                preview = item
            selected = item["key"] == selected_key
            if selected or hot:
                pygame.draw.rect(screen, (243, 197, 129), r, border_radius=8)
            pygame.draw.rect(screen, RUST if selected or hot else BRASS, r,
                             3 if selected else 1, border_radius=8)
            _illustration(screen, item, (r.centerx, r.y+44), 82, hot)
            _inscribe(screen, item["name"].removeprefix("Руна: "), r.centerx, r.y+98,
                      18, INK, r.w-10, True)
            if wave_builder and item["key"] in counts:
                _inscribe(screen, f'×{counts[item["key"]]}', r.right-30, r.y+19, 17, RUST, 54, True)
            elif not wave_builder and _entry_lock(item, save_data):
                pygame.draw.arc(screen, RUST, (r.x+15,r.y+10,14,20), 0, math.pi, 3)
                pygame.draw.rect(screen, RUST, (r.x+12,r.y+19,20,15), border_radius=3)
    finally:
        screen.set_clip(clip)
    if total > BOOK_LIST.h:
        track = pygame.Rect(898, BOOK_LIST.top, 4, BOOK_LIST.h)
        pygame.draw.rect(screen, BRASS, track)
        thumb = round(track.h*track.h/total)
        y = track.y + round((track.h-thumb)*scroll/(total-track.h))
        pygame.draw.rect(screen, RUST, (894,y,12,thumb), border_radius=6)
        _inscribe(screen, "Колесо мыши для прокрутки", BOOK_LIST.centerx, 876, 18)
    if not wave_builder:
        pinned = next((entry for _, group in _build_bestiary_sections(tab)
                       for entry in group if entry["key"] == selected_key), None)
        current = pinned or preview or next((entry for entry in items
                                              if entry["rect"].centery >= BOOK_LIST.top), None)
        if current:
            _entry_page(screen, current, _entry_lock(current, save_data))
        hint = "Повторный клик снимает выбор" if pinned else "Нажмите на карточку, чтобы закрепить запись"
        _inscribe(screen, hint, PAGE_X, 908, 17, RUST, 520)
    return hovered, None


# ============================================================
#  4. НАСТРОЙКИ
# ============================================================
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
#  ЭКРАН ДОСТИЖЕНИЙ
# ============================================================
def get_achievements_ui_rects():
    back_btn = pygame.Rect(WIDTH // 2 - 180, HEIGHT - 78, 360, 48)
    return back_btn, []


def draw_achievements_screen(screen, save_data, scroll=0):
    from game.progression.unlocks import ACHIEVEMENTS, ensure_unlock_fields
    ensure_unlock_fields(save_data)

    overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
    overlay.fill((10, 14, 22, 238))
    screen.blit(overlay, (0, 0))

    title = get_font(36, bold=True).render("ДОСТИЖЕНИЯ", True, COLOR_HIGHLIGHT)
    screen.blit(title, title.get_rect(center=(WIDTH // 2, 55)))

    hdr = get_font(22, bold=True).render("Испытания (открывают новые руны и рецепты):", True, COLOR_TEXT)
    screen.blit(hdr, hdr.get_rect(center=(WIDTH // 2, 108)))

    done_set = set(save_data.get("unlocked_achievements", []))
    box_w = 1240
    box_x = WIDTH // 2 - box_w // 2
    y = 148 - scroll

    for ach_id, cfg in ACHIEVEMENTS.items():
        box = pygame.Rect(box_x, y, box_w, 74)
        if 125 <= box.bottom and box.top <= HEIGHT - 95:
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
            screen.blit(t_name, (box.x + 18, box.y + 10))

            t_rew = get_font(15).render(
                f"Награда: {cfg['reward_text']}   |   Прогресс: {cur} / {cfg['target']}",
                True, (235, 205, 130) if is_done else COLOR_TEXT_DIM,
            )
            screen.blit(t_rew, (box.x + 18, box.y + 42))
        y += 82

    mx, my = pygame.mouse.get_pos()
    back_btn, _ = get_achievements_ui_rects()
    hovered = 99 if back_btn.collidepoint((mx, my)) else -1

    pygame.draw.rect(screen, COLOR_BTN_HOVER if hovered == 99 else COLOR_BTN_BG, back_btn, border_radius=8)
    pygame.draw.rect(screen, COLOR_HIGHLIGHT if hovered == 99 else COLOR_BTN_BORDER, back_btn, 2, border_radius=8)
    btxt = get_font(20, bold=True).render("Назад в меню", True, COLOR_BTN_TEXT)
    screen.blit(btxt, btxt.get_rect(center=back_btn.center))

    return hovered
