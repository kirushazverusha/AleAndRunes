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
BASE_HAND_SIZE = 5

def generate_hand(wave_num, extra_runes=0, luck_bonus=0, placed_runes=None):
    """
    Создаёт руку размера (BASE_HAND_SIZE + extra_runes).
    Работает корректно при любом количестве Т1-рун (5, 8, 12+):
    - если Т1-рун <= размера руки — гарантирует по одной каждого типа;
    - если Т1-рун > размера руки — выбирает уникальные типы с повышенным весом
      для рун, уже стоящих на поле (помогает собирать рецепты и слияния).
    """
    rune_names = list(RUNE_COLORS.keys())
    hand_size = max(1, BASE_HAND_SIZE + extra_runes)
    hand = []

    if len(rune_names) <= hand_size:
        for rtype in rune_names:
            lvl = random_level(max(1, wave_num), luck_bonus)
            hand.append({"type": rtype, "level": lvl})

        for _ in range(hand_size - len(hand)):
            rtype = random.choice(rune_names)
            lvl = random_level(max(1, wave_num), luck_bonus)
            hand.append({"type": rtype, "level": lvl})
    else:
        field_counts = {}
        if placed_runes:
            for d in placed_runes.values():
                if d.get("type") == "tower":
                    rt = d.get("rune")
                    field_counts[rt] = field_counts.get(rt, 0) + 1

        pool = list(rune_names)
        for _ in range(min(hand_size, len(pool))):
            weights = [10 + field_counts.get(rt, 0) * 6 for rt in pool]
            chosen = random.choices(pool, weights=weights, k=1)[0]
            pool.remove(chosen)
            lvl = random_level(max(1, wave_num), luck_bonus)
            hand.append({"type": chosen, "level": lvl})

    random.shuffle(hand)
    return hand

def reroll_hand_rune(hand, index):
    """Заменяет выбранную руну в руке на другую случайную руну того же уровня."""
    if not (0 <= index < len(hand)):
        return False
    old = hand[index]
    candidates = [r for r in RUNE_COLORS.keys() if r != old["type"]]
    if not candidates:
        return False
    hand[index] = {"type": random.choice(candidates), "level": old["level"]}
    return True
# ---------- ПОИСК РЕЦЕПТОВ ----------
def _get_recipe_requirements(recipe):
    """Приводит требования рецепта к единому списку кортежей:
    ("rune", <тип_руны>, <уровень>) или ("recipe", <ключ_рецепта>, 0)."""
    if "ingredients" in recipe:
        reqs = []
        for item in recipe["ingredients"]:
            if item[0] == "rune":
                reqs.append(("rune", item[1], item[2]))
            elif item[0] == "recipe":
                reqs.append(("recipe", item[1], 0))
        return reqs
    lvl = recipe.get("rune_level", 1)
    return [("rune", rtype, lvl) for rtype in recipe["rune_types"]]


def _cell_ingredient_token(data):
    """Возвращает токен постройки на клетке в том же формате, что _get_recipe_requirements."""
    if data.get("type") == "tower":
        return ("rune", data["rune"], data.get("level", 1))
    if data.get("type") == "recipe_tower":
        return ("recipe", data.get("recipe"), 0)
    return None


def get_recipe_cells(recipe_key, placed_runes, selected_cell=None):
    """
    Возвращает список клеток на поле, подходящих под указанный рецепт.
    Поддерживает как обычные руны одного уровня, так и составные рецепты
    из рун разных уровней и готовых рецептных башен.
    """
    recipe = RECIPES[recipe_key]
    needed = _get_recipe_requirements(recipe)

    field_items = []
    for cell, data in placed_runes.items():
        token = _cell_ingredient_token(data)
        if token is not None:
            field_items.append((cell, token))

    if selected_cell is not None:
        selected_token = None
        for cell, token in field_items:
            if cell == selected_cell:
                selected_token = token
                break

        if selected_token is None or selected_token not in needed:
            return []

        available = [(c, t) for c, t in field_items if c != selected_cell]
        used_cells = [selected_cell]
        needed_copy = list(needed)
        needed_copy.remove(selected_token)

        for req in needed_copy:
            for i, (cell, token) in enumerate(available):
                if token == req:
                    used_cells.append(cell)
                    available.pop(i)
                    break

        return used_cells if len(used_cells) == len(needed) else []

    used_cells = []
    available = list(field_items)
    for req in needed:
        for i, (cell, token) in enumerate(available):
            if token == req:
                used_cells.append(cell)
                available.pop(i)
                break

    return used_cells if len(used_cells) == len(needed) else []


def get_all_recipe_cells(recipe_key, placed_runes):
    """
    Возвращает ВСЕ клетки на поле, подходящие под рецепт.
    Используется для подсветки (подсвечиваем все совпадающие компоненты).
    """
    recipe = RECIPES[recipe_key]
    needed_set = set(_get_recipe_requirements(recipe))

    all_cells = []
    for cell, data in placed_runes.items():
        token = _cell_ingredient_token(data)
        if token is not None and token in needed_set:
            all_cells.append(cell)

    return all_cells

def get_merge_cells(placed_runes, selected_cell):
    """Ищет 3 одинаковые руны-башни одного уровня (1–4) для слияния в уровень +1.
    selected_cell всегда идёт первой в списке."""
    data = placed_runes.get(selected_cell)
    if not data or data.get("type") != "tower":
        return []
    rtype = data["rune"]
    lvl = data.get("level", 1)
    if lvl >= 5:
        return []

    others = [
        cell for cell, d in placed_runes.items()
        if cell != selected_cell
        and d.get("type") == "tower"
        and d.get("rune") == rtype
        and d.get("level", 1) == lvl
    ]
    if len(others) < 2:
        return []
    return [selected_cell, others[0], others[1]]


def get_all_mergeable_cells(placed_runes):
    """Возвращает множество всех клеток, где есть 3 одинаковые руны одного уровня (1–4)."""
    groups = {}
    for cell, data in placed_runes.items():
        if data.get("type") == "tower":
            lvl = data.get("level", 1)
            if lvl < 5:
                groups.setdefault((data["rune"], lvl), []).append(cell)

    result = set()
    for cells in groups.values():
        if len(cells) >= 3:
            result.update(cells)
    return result

def get_hand_merge_partner(placed_runes, target_cell, hand_rune):
    """Проверяет, можно ли слить выбранную руну из руки с target_cell и ещё одной
    такой же руной того же уровня на поле. Возвращает клетку-партнёра или None."""
    if not hand_rune:
        return None
    data = placed_runes.get(target_cell)
    if not data or data.get("type") != "tower":
        return None
    rtype = hand_rune["type"]
    lvl = hand_rune["level"]
    if lvl >= 5 or data["rune"] != rtype or data.get("level", 1) != lvl:
        return None

    for cell, d in placed_runes.items():
        if (cell != target_cell
                and d.get("type") == "tower"
                and d.get("rune") == rtype
                and d.get("level", 1) == lvl):
            return cell
    return None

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


def get_merge_cells(placed_runes, selected_cell):
    """Ищет 3 одинаковые руны-башни одного уровня (1–4) для слияния в уровень +1.
    selected_cell всегда идёт первой в списке."""
    data = placed_runes.get(selected_cell)
    if not data or data.get("type") != "tower":
        return []
    rtype = data["rune"]
    lvl = data.get("level", 1)
    if lvl >= 5:
        return []

    others = [
        cell for cell, d in placed_runes.items()
        if cell != selected_cell
        and d.get("type") == "tower"
        and d.get("rune") == rtype
        and d.get("level", 1) == lvl
    ]
    if len(others) < 2:
        return []
    return [selected_cell, others[0], others[1]]


def get_all_mergeable_cells(placed_runes):
    """Возвращает множество всех клеток, где есть 3 одинаковые руны одного уровня (1–4)."""
    groups = {}
    for cell, data in placed_runes.items():
        if data.get("type") == "tower":
            lvl = data.get("level", 1)
            if lvl < 5:
                groups.setdefault((data["rune"], lvl), []).append(cell)

    result = set()
    for cells in groups.values():
        if len(cells) >= 3:
            result.update(cells)
    return result
