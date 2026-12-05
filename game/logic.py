# ============================================================
#  LOGIC.PY — игровая логика
#  BFS-путь, волны, спавн врагов, создание башен из рецептов
# ============================================================

import random
from collections import deque
from game.config import (
    GRID_COLS, GRID_ROWS, CELL, SPAWN_X, SPAWN_Y, TAVERN_X, TAVERN_Y,
    RECIPES,
    CHECKPOINTS,
    WAVES,                              # <-- ДОБАВИЛИ (таблица волн)
)


# ============================================================
#  ПРОВЕРКА ПУТИ (BFS)
# ============================================================
def _bfs_path_exists(start, goal, placed_runes, extra_block=None):
    """
    Внутренняя функция: проверяет, есть ли путь от start до goal.
    start, goal — клетки (x, y).
    placed_runes — занятые клетки.
    extra_block — клетка, которую временно считаем занятой.
    """
    queue = deque([start])
    visited = {start}

    while queue:
        cx, cy = queue.popleft()
        if (cx, cy) == goal:
            return True

        # 8 направлений
        for dx, dy in [(1, 0), (-1, 0), (0, 1), (0, -1),
                       (1, 1), (1, -1), (-1, 1), (-1, -1)]:
            nx, ny = cx + dx, cy + dy
            if not (0 <= nx < GRID_COLS and 0 <= ny < GRID_ROWS):
                continue
            if (nx, ny) in visited:
                continue

            occupied = (nx, ny) in placed_runes or (nx, ny) == extra_block
            # Спецклетки: start, goal и все чекпоинты
            is_special = (nx, ny) == goal or (nx, ny) == start
            is_checkpoint = (nx, ny) in CHECKPOINTS

            if occupied and not is_special and not is_checkpoint:
                continue

            # Диагональ — проверяем «угол»
            if dx != 0 and dy != 0:
                side1 = (cx + dx, cy)
                side2 = (cx, cy + dy)
                side1_blocked = (side1 in placed_runes) or (side1 == extra_block)
                side2_blocked = (side2 in placed_runes) or (side2 == extra_block)
                if side1_blocked and side2_blocked:
                    continue

            visited.add((nx, ny))
            queue.append((nx, ny))

    return False


def is_path_valid(placed_runes, extra_block=None):
    """
    Проверяет, есть ли путь МЕЖДУ ВСЕМИ парами контрольных точек.
    Возвращает True, если все пути есть.
    extra_block — клетка, которую временно считаем занятой.
    """
    # Проходим по всем парам соседних чекпоинтов
    for i in range(len(CHECKPOINTS) - 1):
        start = CHECKPOINTS[i]
        goal = CHECKPOINTS[i + 1]

        # Проверяем путь между ними
        if not _bfs_path_exists(start, goal, placed_runes, extra_block):
            return False                                # хотя бы один путь заблокирован

    return True                                         # все пути есть


# ============================================================
#  ВОЛНЫ
# ============================================================
def build_wave_queue(wave_num):
    """
    Собирает очередь врагов для волны.
    Читает из WAVES (загружено из waves.json).
    Формат: {номер_волны: {тип_врага: количество}}.
    """
    # --- Если волна есть в таблице — берём оттуда ---
    if wave_num in WAVES:
        wave_data = WAVES[wave_num]              # {"draugr": 5, "wolf": 4}

        # --- Собираем очередь из счётчиков ---
        queue = []
        boss_last = None                         # босс (если есть)

        for enemy_type, count in wave_data.items():
            # Если это босс — запоминаем отдельно
            if enemy_type in ("hel", "dragon", "jotun"):
                boss_last = enemy_type
            else:
                # Добавляем count врагов этого типа
                queue.extend([enemy_type] * count)

        # Особые волны идут фазами: игрок успевает понять угрозу и ответить
        # подходящей сборкой, а не получает полностью случайную кашу.
        phase_order = {
            4: ["wolf", "seer", "troll"],
            5: ["draugr", "seer", "troll"],
            6: ["wolf", "seer", "troll"],
            7: ["draugr", "wolf", "seer", "troll"],
            8: ["wolf", "troll", "seer", "draugr"],
            9: ["seer", "draugr", "wolf", "troll"],
            10: ["draugr", "wolf", "seer", "troll"],
        }.get(wave_num)
        if phase_order:
            ordered = []
            for enemy_type in phase_order:
                ordered.extend([enemy_type] * wave_data.get(enemy_type, 0))
            queue = ordered
        else:
            random.shuffle(queue)

        # --- Если есть босс — ставим после основной группы ---
        if boss_last is not None:
            queue.append(boss_last)

        return queue

    # --- Для волн, которых нет в таблице (если MAX_WAVES > 10) ---
    queue = []
    count = 10 + wave_num
    for i in range(count):
        r = random.randint(1, 100)
        if r <= 50:
            queue.append("draugr")
        elif r <= 80:
            queue.append("wolf")
        else:
            queue.append("troll")
    return queue


def can_start_wave(tower_placed, wave_in_progress, enemies_to_spawn, enemies, wave_number, max_waves):
    """Можно ли запустить волну (для кнопки «Старт»)."""
    return (tower_placed
            and not wave_in_progress
            and enemies_to_spawn == 0
            and not enemies
            and wave_number < max_waves)


# ============================================================
#  СОЗДАНИЕ БАШНИ ИЗ РЕЦЕПТА
# ============================================================
def create_recipe_tower(recipe_key, cells, placed_runes, tower_cooldowns, selected_cell=None):
    """
    Создаёт башню из рецепта.
    selected_cell — клетка, на которую кликнул игрок (башня встанет на неё).
    Если не передана — берётся первая.
    Остальные клетки становятся стенами.
    """
    # Если игрок указал клетку — используем её, иначе первую
    if selected_cell is not None and selected_cell in cells:
        tower_cell = selected_cell
    else:
        tower_cell = cells[0]

    # Ставим башню из рецепта
    placed_runes[tower_cell] = {
        "type": "recipe_tower",
        "recipe": recipe_key,
        "rune": None,
        "level": 0,
    }
    tower_cooldowns[tower_cell] = 0

    # Остальные клетки — стены
    for cell in cells:
        if cell == tower_cell:
            continue                                # башню не трогаем
        placed_runes[cell] = {"type": "wall", "rune": "стена", "level": 0}
