# ============================================================
#  RUNES.PY — работа с рунами
#  Генерация руки, случайные уровни, поиск рецептов
#  Версия 0.11.3 — учитываем уровень руны при поиске рецепта
# ============================================================

# Импортируем random для случайного выбора
import random

# Из config импортируем константы
from game.towers.towers_setup import RUNE_COLORS, RECIPES
from game.core.game_rules import WAVE_LEVEL_CHANCES


# ---------- СЛУЧАЙНЫЙ УРОВЕНЬ РУНЫ ----------
def get_level_chances(wave_num):
    """
    Возвращает список (уровень, вес) для указанной волны.
    Например: [(1, 95), (2, 5)] — 95% шанс уровня 1, 5% — уровня 2.
    """
    # --- УСЛОВИЕ: на 1-й волне — ТОЛЬКО руны 1-го уровня ---
    if wave_num == 1:
        return [(1, 100)]                           # 100% — уровень 1

    # Проходим по всем диапазонам волн
    for (lo, hi), chances in WAVE_LEVEL_CHANCES.items():
        # Если волна в диапазоне — возвращаем шансы
        if lo <= wave_num <= hi:
            return chances

    # Если не нашли — по умолчанию только 1 уровень
    return [(1, 100)]


def random_level(wave_num, luck_bonus=0):
    """
    Возвращает случайный уровень руны по шансам текущей волны.
    luck_bonus — бонус к шансу ВЫСОКОГО уровня (в процентах от 0 до 100).
    Использует взвешенный случайный выбор.
    """
    # Получаем базовые шансы для этой волны
    chances = get_level_chances(wave_num)

    # --- Применяем бонус удачи ---
    # Если удача > 0, перераспределяем веса:
    # отнимаем от 1-го уровня, добавляем к остальным (пропорционально)
    if luck_bonus > 0 and len(chances) > 1:
        # Считаем, сколько всего веса у "не-1-го" уровня
        high_weight_total = sum(w for lvl, w in chances if lvl > 1)

        if high_weight_total > 0:
            # Считаем, сколько отнять от 1-го уровня
            # luck_bonus% от веса 1-го уровня
            first_weight = [w for lvl, w in chances if lvl == 1][0]
            take_from_first = int(first_weight * luck_bonus / 100)

            # Новый список с перераспределёнными весами
            new_chances = []
            for lvl, w in chances:
                if lvl == 1:
                    # Уменьшаем вес 1-го уровня
                    new_w = w - take_from_first
                    if new_w < 1:
                        new_w = 1                       # не меньше 1
                    new_chances.append((lvl, new_w))
                else:
                    # Увеличиваем вес высоких уровней пропорционально
                    bonus = int(take_from_first * (w / high_weight_total))
                    new_chances.append((lvl, w + bonus))

            chances = new_chances                       # заменяем шансы

    # Считаем сумму весов
    total = sum(w for _, w in chances)

    # Случайное число от 1 до total
    r = random.randint(1, total)

    # Проходим по шансам, накапливая вес
    acc = 0
    for lvl, weight in chances:
        acc += weight
        if r <= acc:                                    # если попали в этот диапазон
            return lvl                                  # возвращаем уровень

    # На всякий случай — 1
    return 1


# ---------- ГЕНЕРАЦИЯ РУКИ ----------
def generate_hand(wave_num, extra_runes=0, luck_bonus=0):
    """
    Создаёт руку: сначала гарантированно по одной руне каждого типа,
    остальные слоты — случайные. Уровни — по шансам волны.
    """
    rune_names = list(RUNE_COLORS.keys())
    hand = []

    # Гарантия разнообразия: по одной руне каждого типа
    for rtype in rune_names:
        lvl = random_level(max(1, wave_num), luck_bonus)
        hand.append({"type": rtype, "level": lvl})

    # Дополнительные руны (от апгрейда) — случайные
    for _ in range(max(0, (5 + extra_runes) - len(hand))):
        rtype = random.choice(rune_names)
        lvl = random_level(max(1, wave_num), luck_bonus)
        hand.append({"type": rtype, "level": lvl})

    random.shuffle(hand)   # перемешиваем порядок один раз, в самом конце
    return hand



# ---------- ПОИСК РЕЦЕПТОВ ----------
def get_recipe_cells(recipe_key, placed_runes, selected_cell=None):
    """
    Возвращает список клеток на поле, подходящих под указанный рецепт.
    Учитывает И тип руны, И её уровень.
    Если рун БОЛЬШЕ, чем нужно — берём только нужное количество.
    Если задан selected_cell — она ВСЕГДА в списке (это башня).
    Остальные (для стен) — САМЫЕ СТАРЫЕ (первые в placed_runes).
    """
    # Берём рецепт по ключу
    recipe = RECIPES[recipe_key]

    # Копия списка нужных типов рун
    needed = list(recipe["rune_types"])

    # Требуемый уровень рун
    required_level = recipe["rune_level"]

    # Собираем все обычные руны-башни на поле: (клетка, тип, уровень)
    # ВАЖНО: порядок — как в placed_runes (старые первыми)
    field_runes = [
        (cell, data["rune"], data.get("level", 1))
        for cell, data in placed_runes.items()
        if data["type"] == "tower"
    ]

    # --- Если задана выбранная клетка — фильтруем по ней ---
    if selected_cell is not None:
        # Ищем выбранную клетку
        selected_data = None
        for cell, ftype, flevel in field_runes:
            if cell == selected_cell:
                selected_data = (cell, ftype, flevel)
                break

        if selected_data is None:
            return []                                   # выбранной клетки нет

        # Проверяем, что она подходит под рецепт
        sel_cell, sel_type, sel_level = selected_data
        if sel_type not in needed or sel_level != required_level:
            return []

        # Убираем её из общего списка
        available = [r for r in field_runes if r[0] != selected_cell]

        # Начинаем список с выбранной
        used_cells = [selected_cell]
        needed_copy = needed.copy()
        needed_copy.remove(sel_type)                    # убираем её тип

        # Добираем остальные (самые старые из доступных)
        for rtype in needed_copy:
            for i, (cell, ftype, flevel) in enumerate(available):
                if ftype == rtype and flevel == required_level:
                    used_cells.append(cell)
                    available.pop(i)
                    break

        # Если набрали нужное — возвращаем
        if len(used_cells) == len(needed):
            return used_cells
        return []

    # --- Без selected_cell: стандартная логика ---
    used_cells = []
    available = field_runes.copy()

    for rtype in needed:
        for i, (cell, ftype, flevel) in enumerate(available):
            if ftype == rtype and flevel == required_level:
                used_cells.append(cell)
                available.pop(i)
                break

    if len(used_cells) == len(needed):
        return used_cells
    return []

def get_all_recipe_cells(recipe_key, placed_runes):
    """
    Возвращает ВСЕ клетки на поле, подходящие под рецепт.
    Используется для подсветки (подсвечиваем все совпадающие руны).
    """
    # Берём рецепт
    recipe = RECIPES[recipe_key]

    # Нужные типы
    needed_types = set(recipe["rune_types"])

    # Требуемый уровень
    required_level = recipe["rune_level"]

    # Собираем все подходящие клетки
    all_cells = []
    for cell, data in placed_runes.items():
        if data["type"] == "tower":                         # если руна
            if data["rune"] in needed_types:                # если тип подходит
                if data.get("level", 1) == required_level:  # если уровень совпадает
                    all_cells.append(cell)                  # добавляем

    return all_cells
    
def find_available_recipe(placed_runes, selected_cell=None):
    """
    Ищет первый рецепт, который можно собрать из рун на поле.
    Возвращает (recipe_key, [клетки]) или (None, []).
    selected_cell — клетка, на которую кликнул игрок (её кладём первой).
    """
    # Проходим по всем рецептам
    for recipe_key in RECIPES:
        # Проверяем, можно ли собрать
        cells = get_recipe_cells(recipe_key, placed_runes, selected_cell=selected_cell)
        if cells:                                           # если можно
            return recipe_key, cells                        # возвращаем

    # Ничего не нашли
    return None, []