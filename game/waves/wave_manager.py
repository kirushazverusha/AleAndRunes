# ============================================================
#  LOGIC.PY — игровая логика
#  BFS-путь, волны, спавн врагов, создание башен из рецептов
# ============================================================

import random
from collections import deque
from game.core.config import (
    GRID_COLS, GRID_ROWS, CELL, SPAWN_X, SPAWN_Y, TAVERN_X, TAVERN_Y,
    CHECKPOINTS, ENEMY_TYPES,
)
from game.towers.towers_setup import RECIPES
from game.waves.waves_setup import BOSS_TYPES, WAVE_CONFIG, WAVE_STAGE_TEMPLATES, ENDLESS_WAVE_SETTINGS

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
def build_wave_queue(wave_num, override_wave=None, allowed_monsters=None):
    """
    Собирает очередь врагов для волны на основе game/waves/waves_setup.py.
    Если передан override_wave — использует ТОЛЬКО его, игнорируя стандартную волну.
    """
    if override_wave:
        return list(override_wave)

    if wave_num in WAVE_CONFIG:
        wave_data = WAVE_CONFIG[wave_num]

        # Вариант А: Строгий порядок фаз (задан списком кортежей)
        if isinstance(wave_data, list):
            queue = []
            for enemy_type, count in wave_data:
                queue.extend([enemy_type] * count)
            return queue

        # Вариант Б: Случайный порядок с боссом в конце (задан словарём)
        if isinstance(wave_data, dict):
            bosses = []
            regular_enemies = []

            for enemy_type, count in wave_data.items():
                if enemy_type in BOSS_TYPES:
                    bosses.extend([enemy_type] * count)
                else:
                    regular_enemies.extend([enemy_type] * count)

            random.shuffle(regular_enemies)
            return regular_enemies + bosses

    # Проверяем тематические шаблоны этапов (волны 11–40)
    for stage in WAVE_STAGE_TEMPLATES:
        lo, hi = stage["range"]
        if lo <= wave_num <= hi:
            theme = random.choice(stage["themes"])
            weights_map = {
                k: w for k, w in theme["weights"].items()
                if k in ENEMY_TYPES and w > 0 and (allowed_monsters is None or k in allowed_monsters)
            }
            if not weights_map:
                break

            count = stage.get("base_count", 12) + (wave_num - lo) * stage.get("count_per_wave", 1)
            regular_enemies = random.choices(
                list(weights_map.keys()),
                weights=list(weights_map.values()),
                k=count,
            )

            bosses = []
            for btype, bcount in stage.get("milestone_bosses", {}).get(wave_num, {}).items():
                if btype in ENEMY_TYPES:
                    bosses.extend([btype] * bcount)

            return regular_enemies + bosses

    # Если волны нет в WAVE_CONFIG и шаблонах этапов — бесконечный режим (41+)
    count = ENDLESS_WAVE_SETTINGS.get("base_count", 10) + wave_num
    custom_weights = ENDLESS_WAVE_SETTINGS.get("weights", {})
    default_weight = ENDLESS_WAVE_SETTINGS.get("default_weight", 10)

    enemy_types = []
    enemy_weights = []
    for etype, data in ENEMY_TYPES.items():
        if etype in BOSS_TYPES or data.get("summon_only", False):
            continue
        if allowed_monsters is not None and etype not in allowed_monsters:
            continue
        w = data.get("spawn_weight", custom_weights.get(etype, default_weight))
        if w > 0:
            enemy_types.append(etype)
            enemy_weights.append(w)

    if not enemy_types:
        enemy_types = [k for k in ENEMY_TYPES if k not in BOSS_TYPES] or list(ENEMY_TYPES.keys())
        enemy_weights = [1] * len(enemy_types)

    queue = random.choices(enemy_types, weights=enemy_weights, k=count)
    if wave_num % 10 == 0 and BOSS_TYPES:
        boss_pool = [b for b in BOSS_TYPES if b in ENEMY_TYPES and b != "aegir"] or list(BOSS_TYPES)
        boss_count = max(1, wave_num // 20)
        queue.extend(random.choices(boss_pool, k=boss_count))
    return queue

def can_start_wave(tower_placed, wave_in_progress, enemies_to_spawn, enemies,
                   wave_number, max_waves, endless=False):
    """Можно ли запустить волну (для кнопки «Старт»)."""
    within_limit = True if endless else (wave_number < max_waves)
    return (tower_placed
            and not wave_in_progress
            and enemies_to_spawn == 0
            and not enemies
            and within_limit)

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


def merge_rune_towers(cells, placed_runes, tower_cooldowns):
    """Сливает 2 одинаковые руны одного уровня: первая повышает уровень на +1,
    вторая превращается в стену."""
    if len(cells) < 2:
        return False
    target_cell = cells[0]
    data = placed_runes.get(target_cell)
    if not data or data.get("type") != "tower":
        return False
    lvl = data.get("level", 1)
    if lvl >= 5:
        return False

    data["level"] = lvl + 1
    tower_cooldowns[target_cell] = 0

    for cell in cells[1:]:
        placed_runes[cell] = {"type": "wall", "rune": "стена", "level": 0}
    return True