# ============================================================
#  DAMAGE_PANEL.PY — панель «Статистика урона» (клавиша Q)
#  Расположение: ui/damage_panel.py
# ============================================================

import pygame

# Геометрия правого блока статистики: панель рисуется ровно поверх него
from game.core.config import (
    STATS_X, STATS_Y, STATS_W, STATS_H,   # координаты и размер блока статистики
    get_font,                             # готовые шрифты с кириллицей
    ENEMY_TYPES,                          # чтобы показывать человеческие имена врагов
)
from game.towers.towers_setup import RECIPES, RUNE_COLORS  # имена/цвета рецептов и рун

PANEL_RECT = pygame.Rect(STATS_X, STATS_Y, STATS_W, STATS_H)  # прямоугольник панели

PAD = 10          # внутренний отступ от краёв панели
HEADER_H = 80     # высота шапки (заголовок + фильтр волн)
ENTRY_H = 84      # высота одной записи о башне в списке

# Цвета панели (тёмная северная гамма, в тон интерфейсу)
COLOR_PANEL_BG = (12, 18, 28, 238)   # фон с лёгкой прозрачностью
COLOR_BORDER = (70, 95, 120)         # рамка
COLOR_TITLE = (225, 225, 213)        # заголовки и названия башен
COLOR_TEXT = (158, 171, 173)         # основной текст
COLOR_DIM = (100, 120, 140)          # приглушённый текст (подсказки, нули)
COLOR_BAR_BG = (35, 48, 62)          # подложка полоски урона
COLOR_BAR = (0, 190, 255)            # цвет полоски, если не найден цвет башни
COLOR_KILL = (255, 120, 90)          # счётчик убийств
COLOR_BTN_BG = (43, 57, 62)          # обычная кнопка фильтра
COLOR_BTN_HOVER = (65, 82, 82)       # кнопка под курсором


def get_filter_buttons():
    """Прямоугольники кнопок ◀ ▶ (в абсолютных координатах экрана).
    Используются и для отрисовки, и для проверки кликов."""
    prev = pygame.Rect(PANEL_RECT.x + PAD, PANEL_RECT.y + 44, 30, 26)  # кнопка «предыдущая волна»
    nxt = pygame.Rect(PANEL_RECT.right - PAD - 30, PANEL_RECT.y + 44, 30, 26)  # кнопка «следующая»
    return prev, nxt


def handle_damage_panel_click(state, mx, my):
    """Обрабатывает клик по фильтру волн. Возвращает True, если клик «съеден»
    панелью (тогда main.py не должен передавать его дальше по полю)."""
    prev_r, next_r = get_filter_buttons()
    span = max(1, state.wave_number) + 1   # сколько положений у фильтра: 0 = «Все волны», потом 1..N
    if prev_r.collidepoint((mx, my)):      # клик по ◀ — листаем назад (по кругу)
        state.dmg_panel_wave_filter = (state.dmg_panel_wave_filter - 1) % span
        state.dmg_panel_scroll = 0         # сбрасываем прокрутку — список может стать короче
        return True
    if next_r.collidepoint((mx, my)):      # клик по ▶ — листаем вперёд (по кругу)
        state.dmg_panel_wave_filter = (state.dmg_panel_wave_filter + 1) % span
        state.dmg_panel_scroll = 0
        return True
    return False                           # клик не наш — пусть его обрабатывает поле

def _aggregate_waves(waves, wave_filter):
    """Суммирует урон/убийства/цели по волнам с учётом фильтра.
    Возвращает (total, kills, targets)."""
    if wave_filter:                                 # выбрана конкретная волна
        w = waves.get(wave_filter)
        if not w:
            return 0.0, 0, {}
        return w["total"], w["kills"], dict(w["targets"])
    total = sum(w["total"] for w in waves.values())     # «Все волны» — суммарно
    kills = sum(w["kills"] for w in waves.values())
    targets = {}
    for w in waves.values():                        # сливаем разбивку по врагам
        for et, d in w["targets"].items():
            targets[et] = targets.get(et, 0.0) + d
    return total, kills, targets


def _collect_entries(state):
    """Собирает данные по всем башням с учётом фильтра волн.

    Два источника:
      1) живые башни на поле (state.placed_runes);
      2) израсходованные руны — их записи остались в damage_records,
         но клетки уже пусты (руны ушли в рецепт).
    Возвращает список записей, отсортированный по убыванию урона."""
    entries = []
    placed_cells = set()

    # --- Источник 1: живые башни ---
    for cell, data in state.placed_runes.items():
        if data.get("type") not in ("tower", "recipe_tower"):
            continue                                # стены и прочее не стреляют
        placed_cells.add(cell)
        waves = state.damage_records.get(cell, {}).get("waves", {})
        total, kills, targets = _aggregate_waves(waves, state.dmg_panel_wave_filter)
        entries.append({"cell": cell, "data": data, "total": total,
                        "kills": kills, "targets": targets, "archived": False})

    # --- Источник 2: израсходованные руны (клетка пуста или сменилась) ---
    for cell, rec in state.damage_records.items():
        if cell in placed_cells:                    # живая башня уже показана выше
            continue
        if rec.get("kind") not in ("rune", "recipe"):
            continue
        waves = rec.get("waves", {})
        total, kills, targets = _aggregate_waves(waves, state.dmg_panel_wave_filter)
        entries.append({"cell": cell,
                        "data": {"kind": rec.get("kind"), "key": rec.get("key"),
                                 "level": rec.get("level", 1)},
                        "total": total, "kills": kills, "targets": targets,
                        "archived": True,
                        "absorbed_by": rec.get("absorbed_by")})

    entries.sort(key=lambda e: -e["total"])         # самые «убойные» сверху
    return entries


def _entry_title_color(data):
    """Возвращает (заголовок записи, цвет полоски). Понимает и живые башни,
    и архивные записи израсходованных рун."""
    kind = data.get("type") or data.get("kind")     # у архива поле называется "kind"
    if kind == "recipe_tower" or kind == "recipe":
        recipe = RECIPES.get(data.get("recipe") or data.get("key"), {})
        return recipe.get("name", "?"), recipe.get("color", COLOR_BAR)
    rune = data.get("rune") or data.get("key", "?") # у архива поле называется "key"
    return f"{rune} ур.{data.get('level', 1)}", RUNE_COLORS.get(rune, COLOR_BAR)

def _draw_entry(surf, entry, x, y, w, max_total, small_f, tiny_f):
    """Рисует одну запись: название, цифру урона, полоску-долю, топ-целей,
    счётчик убийств и пометку для израсходованных рун."""
    title, color = _entry_title_color(entry["data"])
    gx, gy = entry["cell"]                                     # клетка башни (столбец, строка)

    # Строка 1: название + клетка слева, число урона справа
    line1 = small_f.render(f"{title} ({gx},{gy})", True, COLOR_TITLE)
    surf.blit(line1, (x, y))
    dmg_txt = small_f.render(str(int(entry["total"])), True,   # урон без дробей
                             COLOR_BAR if entry["total"] > 0 else COLOR_DIM)  # ноль — приглушённо
    surf.blit(dmg_txt, (x + w - dmg_txt.get_width(), y))       # цифра прижата к правому краю

    # Строка 2: полоска — доля этой башни от лидера
    bar_y = y + 22
    pygame.draw.rect(surf, COLOR_BAR_BG, (x, bar_y, w, 8), border_radius=3)   # тёмная подложка
    if max_total > 0 and entry["total"] > 0:
        bw = max(3, int(w * entry["total"] / max_total))       # минимум 3px, чтобы полоска была видна
        pygame.draw.rect(surf, color, (x, bar_y, bw, 8), border_radius=3)

    ty = bar_y + 14

    # Строка 3: топ-3 цели по урону
    top = sorted(entry["targets"].items(), key=lambda kv: -kv[1])[:3]
    if top:
        parts = [f"{ENEMY_TYPES.get(et, {}).get('name', et)} {int(d)}" for et, d in top]
        tl = tiny_f.render(" · ".join(parts), True, COLOR_TEXT)
        surf.blit(tl, (x, ty))
        ty += 17

    # Строка 4: счётчик убийств
    if entry["kills"]:
        kl = tiny_f.render(f"убито: {entry['kills']}", True, COLOR_KILL)
        surf.blit(kl, (x, ty))
        ty += 17

    # Пометка для архивных записей: note создаётся в ОБЕИХ ветках — краш невозможен
    if entry.get("archived"):
        if entry.get("absorbed_by"):        # знаем, во что руна была собрана
            rname = RECIPES.get(entry["absorbed_by"], {}).get("name", entry["absorbed_by"])
            note = tiny_f.render(f"собрана в: {rname}", True, COLOR_DIM)
        else:                               # клетка опустела: башню удалили или руны ушли в рецепт
            note = tiny_f.render("руна израсходована в рецепт", True, COLOR_DIM)
        surf.blit(note, (x, ty))
    elif entry["total"] == 0 and not entry["kills"]:
        nt = tiny_f.render("(урона не наносит)", True, COLOR_DIM)  # ауры без урона не «теряются»
        surf.blit(nt, (x, ty))




def draw_damage_panel(screen, state):
    """Главная функция: рисует панель целиком поверх блока статистики."""
    title_f = get_font(20, bold=True)   # шрифт заголовка
    small_f = get_font(16)              # шрифт основных строк
    tiny_f = get_font(14)               # шрифт мелких подписей

    # Полупрозрачная подложка с рамкой
    surf = pygame.Surface(PANEL_RECT.size, pygame.SRCALPHA)   # слой с альфой
    surf.fill(COLOR_PANEL_BG)
    pygame.draw.rect(surf, COLOR_BORDER, surf.get_rect(), 2)

    # Шапка: заголовок и подсказка про клавишу Q
    t = title_f.render("СТАТИСТИКА УРОНА", True, COLOR_TITLE)
    surf.blit(t, (PAD, 8))
    q = tiny_f.render("[Q] закрыть", True, COLOR_DIM)
    surf.blit(q, (PANEL_RECT.w - q.get_width() - PAD, 12))

    # --- Фильтр волн: «Все волны» / «Волна N» с кнопками ◀ ▶ ---
    prev_r, next_r = get_filter_buttons()
    label = ("Все волны" if not state.dmg_panel_wave_filter
             else f"Волна {state.dmg_panel_wave_filter}")
    lf = small_f.render(label, True, COLOR_TITLE)
    surf.blit(lf, (PANEL_RECT.w // 2 - lf.get_width() // 2, 50))  # по центру шапки
    mx, my = pygame.mouse.get_pos()                               # для подсветки ховера
    for rect, sym in ((prev_r, "◀"), (next_r, "▶")):
        rr = rect.copy()
        rr.x -= PANEL_RECT.x            # переводим в координаты СЛОЯ панели
        rr.y -= PANEL_RECT.y
        hovered = rect.collidepoint((mx, my))
        pygame.draw.rect(surf, COLOR_BTN_HOVER if hovered else COLOR_BTN_BG, rr, border_radius=6)
        pygame.draw.rect(surf, COLOR_BORDER, rr, 1, border_radius=6)
        s = small_f.render(sym, True, COLOR_TITLE)
        surf.blit(s, (rr.centerx - s.get_width() // 2, rr.centery - s.get_height() // 2))
    pygame.draw.line(surf, COLOR_BORDER, (PAD, 78), (PANEL_RECT.w - PAD, 78))  # линия под шапкой

    # --- Список башен ---
    entries = _collect_entries(state)
    area_y = 86                                       # начало зоны списка
    area_h = PANEL_RECT.h - area_y - PAD              # высота зоны списка
    max_total = max((e["total"] for e in entries), default=0.0)  # урон лидера — для полосок

    surf.set_clip(pygame.Rect(2, area_y, PANEL_RECT.w - 4, area_h))  # обрезаем всё за пределами зоны
    y = area_y - state.dmg_panel_scroll               # скролл сдвигает содержимое вверх
    for e in entries:
        if y + ENTRY_H > area_y:                      # рисуем только видимые записи
            _draw_entry(surf, e, PAD + 2, y, PANEL_RECT.w - 2 * PAD - 4,
                        max_total, small_f, tiny_f)
        y += ENTRY_H
    surf.set_clip(None)                               # снимаем обрезку

    # Ограничиваем скролл диапазоном содержимого
    content_h = len(entries) * ENTRY_H
    state.dmg_panel_scroll = max(0, min(state.dmg_panel_scroll, content_h - area_h))

    # Пустое состояние и подсказка про колесо
    if not entries:
        ne = small_f.render("Башен нет — статистики нет", True, COLOR_DIM)
        surf.blit(ne, (PAD + 4, area_y + 10))
    elif content_h > area_h:
        hint = tiny_f.render("колесо мыши — прокрутка", True, COLOR_DIM)
        surf.blit(hint, (PANEL_RECT.w - hint.get_width() - PAD, PANEL_RECT.h - 22))

    screen.blit(surf, PANEL_RECT.topleft)             # кладём готовый слой на экран
