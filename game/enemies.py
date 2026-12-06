# ============================================================
#  ENEMIES.PY — враги
#  Класс Enemy, движение, эффекты (замедление, яд, оглушение)
#  Версия 0.18.1 — фикс пути и чекпоинтов
# ============================================================

import math
import random
import pygame 
from collections import deque

from game.config import (
    GRID_COLS, GRID_ROWS, CELL, HUD_TOP, FIELD_X, FIELD_Y,
    SPAWN_X, SPAWN_Y, TAVERN_X, TAVERN_Y,
    ENEMY_TYPES, COLOR_HP_BG, COLOR_HP_FG,
    CHECKPOINTS, ENEMY_HP_PER_WAVE, ENEMY_SPEED_PER_WAVE,
)


class Enemy:
    """
    Враг. Ходит от спавна к таверне по контрольным точкам.
    Может быть замедлен, отравлен, оглушён.
    """

    def __init__(self, enemy_type_key, placed_runes, wave_number=1):
        """
        enemy_type_key — ключ из ENEMY_TYPES ("draugr", "wolf", ...)
        placed_runes — текущий словарь рун на поле (для BFS-пути)
        """
        data = ENEMY_TYPES[enemy_type_key]
        self.type_key = enemy_type_key
        self.wave_number = wave_number
        self.name = data["name"]

        # Пиксельная позиция (центр стартовой клетки)
        self.x = FIELD_X + SPAWN_X * CELL + CELL // 2
        self.y = FIELD_Y + SPAWN_Y * CELL + CELL // 2

        # Путь (список клеток)
        self.path = []

        # Индекс текущей контрольной точки
        # 0 — спавн, 1, 2, 3, ... — промежуточные, последний — таверна
        self.checkpoint_index = 0

        # Скорость
        difficulty = max(0, wave_number - 1)
        hp_scale = 1.0 + difficulty * ENEMY_HP_PER_WAVE
        speed_scale = 1.0 + difficulty * ENEMY_SPEED_PER_WAVE
        self.base_speed = data["speed"] * speed_scale
        self.speed = self.base_speed

        # Здоровье
        self.hp = data["hp"] * hp_scale
        self.max_hp = self.hp

        # Внешний вид
        self.color = data["color"]
        self.radius = data["radius"]
        self.reward = data["reward"]
        self.abilities = set(data.get("abilities", []))
        # Уклонение появляется после стартового обучения игрока.
        if self.wave_number < 4:
            self.abilities.discard("evasive")
        self.enraged = False
        self.hex_attack_factor = 0.65
        self.mark_timer = 0
        self.mark_damage_factor = 1.0

        # Живой?
        self.alive = True
        self.animation_state = "idle"
        self.animation_frame = 0
        self.animation_timer = 0
        self.walk_timer = 0
        self.death_timer = 0
        self.facing = -1  # Canva sheets смотрят влево по умолчанию

        # Эффекты
        self.slow_timer = 0
        self.slow_factor = 1.0
        self.poison_timer = 0
        self.poison_dps = 0
         # Источник яда (кто наложил — руна или рецепт)
        self.poison_source_type = None    # "rune" или "recipe"
        self.poison_source_key = None     # "Эйваз" или "jormungandr"       
        self.stun_timer = 0
        self.hit_flash_timer = 0
        self.frozen = False              # флаг заморозки
        self.frozen_timer = 0            # таймер заморозки
        # Аура Фимбулвинтера (отдельно от снаряда)
        self.aura_slow_timer = 0         # сколько кадров ещё «в ауре»
        self.aura_slow_factor = 1.0      # сила ауры
        # Снаряд Фимбулвинтера
        self.projectile_slow_timer = 0   # сколько кадров после снаряда
        self.projectile_slow_factor = 1.0
                # ← ДОБАВИТЬ: флаг «горит в огненной ауре»
        self.burning_timer = 0             # сколько кадров ещё горит (для визуала)

        # Ищем первый путь (от спавна до первой точки)
        self.find_path(placed_runes)

    def take_damage(self, amount, damage_type="direct"):
        """Наносит урон с учётом защитных способностей врага."""
        if "evasive" in self.abilities and damage_type in ("projectile", "chain"):
            if random.random() < 0.20:
                return 0
        if "armor" in self.abilities and damage_type != "poison":
            amount *= 0.70
        if self.mark_timer > 0:
            amount *= self.mark_damage_factor
        dealt = min(self.hp, max(0, amount))
        self.hp -= dealt
        if dealt > 0:
            self.hit_flash_timer = 5
            if self.hp > 0:
                self.animation_state = "hit"
                self.animation_timer = 6
            else:
                self.start_death()
        return dealt

    def start_death(self):
        """Запускает короткую анимацию смерти перед удалением врага."""
        if self.death_timer > 0:
            return
        self.alive = False
        self.animation_state = "death"
        self.animation_frame = 0
        self.death_timer = 18

    def _current_cell(self):
        """Возвращает текущую клетку врага (по позиции)."""
        gx = int((self.x - FIELD_X) // CELL)
        gy = int((self.y - FIELD_Y) // CELL)
        # Стало (учитываем прямоугольную сетку)
        from game.config import GRID_COLS, GRID_ROWS
        gx = max(0, min(GRID_COLS - 1, gx))
        gy = max(0, min(GRID_ROWS - 1, gy))

        return (gx, gy)

    def find_path(self, placed_runes):
        """
        BFS-поиск пути от текущей позиции врага до следующей контрольной точки.
        """
        # --- Цель: следующая контрольная точка ---
        next_index = self.checkpoint_index + 1
        if next_index >= len(CHECKPOINTS):
            self.path = []
            return
        goal = CHECKPOINTS[next_index]

        # --- Старт: текущая клетка врага ---
        start = self._current_cell()

        # Если уже на цели — путь из одной клетки
        if start == goal:
            self.path = [start]
            return

        # --- BFS ---
        queue = deque([start])
        visited = {start: None}

        while queue:
            cx, cy = queue.popleft()
            if (cx, cy) == goal:
                break

            for dx, dy in [(1, 0), (-1, 0), (0, 1), (0, -1),
                           (1, 1), (1, -1), (-1, 1), (-1, -1)]:
                nx, ny = cx + dx, cy + dy

                if not (0 <= nx < GRID_COLS and 0 <= ny < GRID_ROWS):
                    continue
                if (nx, ny) in visited:
                    continue

                occupied = (nx, ny) in placed_runes
                is_special = (nx, ny) == goal or (nx, ny) == start
                is_checkpoint = (nx, ny) in CHECKPOINTS

                if occupied and not is_special and not is_checkpoint:
                    continue

                if dx != 0 and dy != 0:
                    side1 = (cx + dx, cy)
                    side2 = (cx, cy + dy)
                    if (side1 in placed_runes) and (side2 in placed_runes):
                        continue

                visited[(nx, ny)] = (cx, cy)
                queue.append((nx, ny))

        # Путь не найден
        if goal not in visited:
            self.path = []
            return

        # Восстанавливаем путь
        path = []
        cur = goal
        while cur is not None:
            path.append(cur)
            cur = visited[cur]
        path.reverse()

        self.path = path

    # ---------- ЭФФЕКТЫ ----------
    def apply_slow(self, factor, duration):
        """Обычное замедление (от руны Иса)."""
        self.slow_factor = min(self.slow_factor, factor)
        self.slow_timer = max(self.slow_timer, duration)

    def apply_aura_slow(self, factor):
        """Аура Фимбулвинтера — обновляется каждый кадр, пока враг в ауре."""
        self.aura_slow_factor = factor
        self.aura_slow_timer = 2         # живёт 2 кадра (если не обновят — сбросится)

    def apply_projectile_slow(self, factor, duration):
        """Замедление от снаряда Фимбулвинтера — 2 секунды."""
        self.projectile_slow_factor = factor
        self.projectile_slow_timer = duration

    def apply_poison(self, dps, duration, source_type=None, source_key=None):
        # Если новый яд сильнее — перезаписываем источник
        if dps >= self.poison_dps:
            self.poison_source_type = source_type
            self.poison_source_key = source_key
        self.poison_dps = max(self.poison_dps, dps)
        self.poison_timer = max(self.poison_timer, duration)

    def apply_stun(self, duration):
        self.stun_timer = max(self.stun_timer, duration)

    def apply_mark(self, duration, damage_factor=1.2):
        self.mark_timer = max(self.mark_timer, duration)
        self.mark_damage_factor = max(self.mark_damage_factor, damage_factor)

    # ---------- ОБНОВЛЕНИЕ ----------
    def update(self, game_speed, placed_runes=None):
        """
        Обновляет врага за кадр.
        Возвращает False, если враг дошёл до таверны.
        """
        # Тик яда
        if not self.alive:
            if self.death_timer > 0:
                self.death_timer -= game_speed
                self.animation_frame = min(2, int((18 - self.death_timer) / 6))
                return True
            return False

        if self.animation_timer > 0:
            self.animation_timer -= game_speed
            if self.animation_timer <= 0:
                self.animation_state = "idle"
        if self.hit_flash_timer > 0:
            self.hit_flash_timer -= game_speed

        if self.poison_timer > 0:
            self.poison_timer -= game_speed
            if self.hp <= 0:
                self.alive = False
                return True

        # Оглушение
        if self.stun_timer > 0:
            self.stun_timer -= game_speed
            return True

        # Тик огня (Огненный щит)
        if self.burning_timer > 0:
            self.burning_timer -= game_speed

        # Тик снаряда Фимбулвинтера
        if self.projectile_slow_timer > 0:
            self.projectile_slow_timer -= game_speed
            if self.projectile_slow_timer <= 0:
                self.projectile_slow_factor = 1.0

        if self.mark_timer > 0:
            self.mark_timer -= game_speed
            if self.mark_timer <= 0:
                self.mark_damage_factor = 1.0

        # Обычное замедление (от руны Иса)
        if self.slow_timer > 0:
            self.slow_timer -= game_speed
        else:
            self.slow_factor = 1.0

        # Итоговое замедление — берём сильнейшее из всех
        final_factor = min(
            self.slow_factor,
            self.aura_slow_factor,
            self.projectile_slow_factor,
        )
        if "enrage" in self.abilities and not self.enraged and self.hp <= self.max_hp * 0.5:
            self.enraged = True
        if self.enraged:
            final_factor *= 1.35
        self.speed = self.base_speed * final_factor

        # Нет пути — стоим
        if not self.path or len(self.path) < 2:
            # Если мы уже достигли последнего чекпоинта — враг в таверне
            if self.checkpoint_index >= len(CHECKPOINTS) - 1:
                return False
            # Иначе — пересчитываем путь (может, его перекрыли)
            if placed_runes is not None:
                self.find_path(placed_runes)
                if not self.path or len(self.path) < 2:
                    return True  # пути нет, стоим
            else:
                return True

        # Двигаемся к следующей клетке
        to_cell = self.path[1]
        tx = FIELD_X + to_cell[0] * CELL + CELL // 2
        ty = FIELD_Y + to_cell[1] * CELL + CELL // 2
        dx = tx - self.x
        dy = ty - self.y
        dist = math.hypot(dx, dy)

        if dx > 0.1:
            self.facing = 1
        elif dx < -0.1:
            self.facing = -1

        step = self.speed * game_speed
        if dist < step:
            # Дошли до клетки — убираем её
            self.path.pop(0)

            # Если путь закончился — дошли до чекпоинта
            if len(self.path) < 2:
                self.checkpoint_index += 1

                # Если дошли до таверны (последний чекпоинт)
                if self.checkpoint_index >= len(CHECKPOINTS) - 1:
                    return False

                # Ищем путь до следующего чекпоинта
                if placed_runes is not None:
                    self.find_path(placed_runes)
        else:
            if self.animation_state != "hit":
                self.animation_state = "walk"
                self.walk_timer = (self.walk_timer + game_speed) % 18
                self.animation_frame = int(self.walk_timer // 9)
            self.x += dx / dist * step
            self.y += dy / dist * step

        return True

    def get_poison_tick(self, game_speed):
        """Урон яда за кадр."""
        if self.poison_timer > 0:
            return self.poison_dps / 60 * game_speed
        return 0

    # ---------- ОТРИСОВКА ----------
    def draw(self, surface):
        """Рисует врага, HP-бар и индикаторы эффектов."""
        pygame_draw_circle(surface, self.color, (int(self.x), int(self.y)), self.radius)
        pygame_draw_circle(surface, (0, 0, 0), (int(self.x), int(self.y)), self.radius, 2)

        bar_w = self.radius * 2 + 6
        bar_h = 5
        bar_x = int(self.x) - bar_w // 2
        bar_y = int(self.y) - self.radius - 12
        pygame_draw_rect(surface, COLOR_HP_BG, (bar_x, bar_y, bar_w, bar_h))
        hp_ratio = max(0, self.hp / self.max_hp)
        pygame_draw_rect(surface, COLOR_HP_FG, (bar_x, bar_y, int(bar_w * hp_ratio), bar_h))

        # Индикатор яда — зелёная точка
        if self.poison_timer > 0:
            pygame_draw_circle(surface, (100, 220, 100),
                               (int(self.x), int(self.y) - self.radius - 20), 3)

        # Индикатор оглушения — жёлтая точка
        if self.stun_timer > 0:
            pygame_draw_circle(surface, (255, 240, 100),
                               (int(self.x), int(self.y) - self.radius - 20), 3)

        # Индикаторы особых способностей врага.
        if "hex" in self.abilities:
            pygame_draw_circle(surface, (180, 90, 255),
                               (int(self.x), int(self.y) + self.radius + 8), 3)
        if self.enraged:
            pygame_draw_circle(surface, (255, 90, 60),
                               (int(self.x), int(self.y) + self.radius + 16), 3)

        # Снежинки Фимбулвинтера
        # Снарядное замедление (сильное) — большая снежинка
        if self.projectile_slow_timer > 0:
            import random as _r
            for k in range(3):
                sx = int(self.x) + _r.randint(-6, 6)
                sy = int(self.y) - self.radius - 16 + _r.randint(-4, 4)
                pygame_draw_circle(surface, (200, 230, 255), (sx, sy), 2)
        # Огонь под ногами (Огненный щит)
        if self.burning_timer > 0:
            import math as _m
            t = pygame.time.get_ticks() / 150.0
            base_y = int(self.y) + self.radius - 2
            # Три языка пламени разного размера
            for k in range(3):
                # Смещение по X — веер
                offset_x = (k - 1) * (self.radius // 2)
                # Пульсация высоты
                phase = t + k * 1.2
                flame_h = int(self.radius * 0.9 + 4 * _m.sin(phase))
                flame_w = self.radius // 2 + 2
                # Рисуем треугольник пламени (сужается кверху)
                flame_color_outer = (255, 100 + k * 30, 40)
                flame_color_inner = (255, 200 + k * 15, 100)
                # Внешнее пламя
                points_outer = [
                    (int(self.x) + offset_x - flame_w, base_y),
                    (int(self.x) + offset_x + flame_w, base_y),
                    (int(self.x) + offset_x, base_y - flame_h),
                ]
                pygame.draw.polygon(surface, flame_color_outer, points_outer)
                # Внутреннее пламя (меньше)
                flame_h_inner = int(flame_h * 0.6)
                flame_w_inner = flame_w // 2
                points_inner = [
                    (int(self.x) + offset_x - flame_w_inner, base_y),
                    (int(self.x) + offset_x + flame_w_inner, base_y),
                    (int(self.x) + offset_x, base_y - flame_h_inner),
                ]
                pygame.draw.polygon(surface, flame_color_inner, points_inner)

# ---------- ОБЁРТКИ PYGAME ----------
_pygame_draw_circle = None
_pygame_draw_rect = None


def set_pygame_draw_funcs(circle_func, rect_func):
    global _pygame_draw_circle, _pygame_draw_rect
    _pygame_draw_circle = circle_func
    _pygame_draw_rect = rect_func


def pygame_draw_circle(surface, color, center, radius, width=0):
    if _pygame_draw_circle:
        _pygame_draw_circle(surface, color, center, radius, width)


def pygame_draw_rect(surface, color, rect, width=0):
    if _pygame_draw_rect:
        _pygame_draw_rect(surface, color, rect, width)
