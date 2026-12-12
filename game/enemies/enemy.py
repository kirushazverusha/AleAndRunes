# ============================================================
#  ENEMIES.PY — враги
#  Класс Enemy, движение, эффекты (замедление, яд, оглушение)
# ============================================================

import math
import random
import pygame 
from collections import deque

from game.core.config import (
    GRID_COLS, GRID_ROWS, CELL, FIELD_X, FIELD_Y,
    SPAWN_X, SPAWN_Y,
    ENEMY_TYPES,
    CHECKPOINTS,
)
from game.core.game_rules import ENEMY_SPEED_PER_WAVE

from game.enemies.enemy_abilities import (
    on_enemy_init,
    on_enemy_take_damage,
    on_enemy_update,
    on_enemy_death,
    on_enemy_apply_effect,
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

        # Скорость и здоровье (+10% от существующего HP каждую волну)
        difficulty = max(0, wave_number - 1)
        hp_scale = 1.1 ** difficulty
        speed_scale = 1.0 + difficulty * ENEMY_SPEED_PER_WAVE
        self.base_speed = data["speed"] * speed_scale
        self.speed = self.base_speed
        self.slow_resist = 0.0  # 0.0..1.0 — сопротивление замедлению (например, 0.75 в Суровой зиме)

        # Здоровье
        self.hp = round(data["hp"] * hp_scale)
        self.max_hp = self.hp


        # Внешний вид
        self.color = data["color"]
        self.radius = data["radius"]
        self.reward = data["reward"]
        self.mark_timer = 0
        self.mark_damage_factor = 1.0


        # Живой?
        self.alive = True
        self.animation_state = "idle"
        self.animation_frame = 0
        self.animation_timer = 0
        self.walk_timer = 0
        self.idle_timer = 0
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
        self.poison_source_cell = None    # НОВОЕ: клетка башни, наложившей яд — для статистики урона     
        self.stun_timer = 0
        self.hit_flash_timer = 0
        # Аура Фимбулвинтера (отдельно от снаряда)
        self.aura_slow_timer = 0         # сколько кадров ещё «в ауре»
        self.aura_slow_factor = 1.0      # сила ауры
        # Снаряд Фимбулвинтера
        self.projectile_slow_timer = 0   # сколько кадров после снаряда
        self.projectile_slow_factor = 1.0
                # ← ДОБАВИТЬ: флаг «горит в огненной ауре»
        self.burning_timer = 0             # сколько кадров ещё горит (для визуала)
        on_enemy_init(self, data)
        # Ищем первый путь (от спавна до первой точки)
        self.find_path(placed_runes)

    def take_damage(self, amount, damage_school="physical", delivery="direct", armor_pierce=0.0):
        """
        Наносит урон с учётом школы ("physical", "magic", "hybrid", "poison")
        и способа доставки ("projectile", "splash", "aura", "poison", "direct").
        """
        if damage_school in ("hybrid", "poison"):
            half = amount * 0.5
            phys_part = on_enemy_take_damage(self, half, "physical", delivery, armor_pierce)
            magic_part = on_enemy_take_damage(self, half, "magic", delivery, armor_pierce)
            total = phys_part + magic_part
            if damage_school == "poison" and "poison_resist" in self.abilities:
                total *= 0.50
            amount = total
        else:
            amount = on_enemy_take_damage(self, amount, damage_school, delivery, armor_pierce)

        if amount <= 0:
            return 0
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
        self.death_timer = 24

    def _current_cell(self):
        """Возвращает текущую клетку врага (по позиции)."""
        gx = int((self.x - FIELD_X) // CELL)
        gy = int((self.y - FIELD_Y) // CELL)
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

                is_flying = "flying" in getattr(self, "abilities", set())
                occupied = (not is_flying) and ((nx, ny) in placed_runes)
                is_special = (nx, ny) == goal or (nx, ny) == start
                is_checkpoint = (nx, ny) in CHECKPOINTS

                if occupied and not is_special and not is_checkpoint:
                    continue

                if not is_flying and dx != 0 and dy != 0:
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
        # Несколько аур складываются по самому сильному замедлению.
        self.aura_slow_factor = min(self.aura_slow_factor, factor)
        self.aura_slow_timer = 2         # живёт 2 кадра (если не обновят — сбросится)

    def apply_projectile_slow(self, factor, duration):
        """Замедление от снаряда Фимбулвинтера — 2 секунды."""
        self.projectile_slow_factor = factor
        self.projectile_slow_timer = duration

    def apply_poison(self, dps, duration, source_type=None, source_key=None, source_cell=None):
        """Накладывает/обновляет яд. Если новый яд НЕ СЛАБЕЕ текущего —
        источник перезаписывается (урон запишется новому башне).
        Сила яда берётся по максимуму из двух."""
        if dps >= self.poison_dps:                # новый яд сильнее (или равен) — он «главный»
            self.poison_source_type = source_type # запоминаем, кто источник
            self.poison_source_key = source_key
            self.poison_source_cell = source_cell # и с какой клетки
        self.poison_dps = max(self.poison_dps, dps)        # сила яда — максимум из двух
        self.poison_timer = max(self.poison_timer, duration)  # длительность — тоже максимум


    def apply_stun(self, duration):
        duration = on_enemy_apply_effect(self, "stun", duration)
        if duration > 0:
            self.stun_timer = max(self.stun_timer, duration)


    def apply_mark(self, duration, damage_factor=1.2):
        self.mark_timer = max(self.mark_timer, duration)
        self.mark_damage_factor = max(self.mark_damage_factor, damage_factor)

    # ---------- ОБНОВЛЕНИЕ ----------
    def update(self, game_speed, placed_runes=None, enemies_list=None):
        """
        Обновляет врага за кадр.
        Возвращает False, если враг дошёл до таверны.
        """
        # Тик яда
        if not self.alive:
            if placed_runes is not None and enemies_list is not None:
                def _spawn_minion(spawn_type, x, y, checkpoint_idx):
                    child = Enemy(spawn_type, placed_runes, self.wave_number)
                    child.x = x
                    child.y = y
                    child.checkpoint_index = checkpoint_idx
                    child.find_path(placed_runes)
                    enemies_list.append(child)

                on_enemy_death(self, _spawn_minion)
            if self.death_timer > 0:
                self.death_timer -= 1.0
                self.animation_frame = min(3, int((24 - self.death_timer) / 6))
                return True
            return False

        if self.animation_timer > 0:
            self.animation_timer -= 1.0
            if self.animation_state == "hit":
                progress = int(6 - max(0, self.animation_timer))
                self.animation_frame = min(3, max(0, progress - 1))
            if self.animation_timer <= 0:
                self.animation_state = "idle"
                self.animation_frame = 0
        if self.type_key in ("draugr", "skeleton") and self.animation_state == "idle":
            self.idle_timer = (self.idle_timer + 1.0) % 32
            self.animation_frame = int(self.idle_timer // 8)
        if self.hit_flash_timer > 0:
            self.hit_flash_timer -= 1.0

        # Аура применяется после обновления врагов, поэтому её состояние
        # живёт до следующего кадра и сбрасывается, если враг вышел из радиуса.
        if self.aura_slow_timer > 0:
            self.aura_slow_timer -= game_speed
        if self.aura_slow_timer <= 0:
            self.aura_slow_timer = 0
            self.aura_slow_factor = 1.0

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

        # Итоговое замедление — берём сильнейшее из всех (с учётом сопротивления замедлению)
        raw_factor = min(
            self.slow_factor,
            self.aura_slow_factor,
            self.projectile_slow_factor,
        )
        resist = max(0.0, min(1.0, getattr(self, "slow_resist", 0.0)))
        final_factor = 1.0 - (1.0 - raw_factor) * (1.0 - resist)
        # Применяем абилки (например, ускорение берсерка в ярости)
        context = {
            "enemies": enemies_list if enemies_list is not None else [],
            "placed_runes": placed_runes,
            "enemy_cls": Enemy,
        }
        speed_multiplier = on_enemy_update(self, final_factor, game_speed, context)
        self.speed = self.base_speed * speed_multiplier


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
            # Вспышка попадания рисуется отдельно и не прерывает шаги.
            if self.animation_state != "hit":
                self.animation_state = "walk"
            walk_speed = max(0.6, min(1.8, self.speed))
            walk_frames = 4
            frame_ticks = 8
            self.walk_timer = (self.walk_timer + walk_speed) % (walk_frames * frame_ticks)
            if self.animation_state != "hit":
                self.animation_frame = int(self.walk_timer // frame_ticks)
            self.x += dx / dist * step
            self.y += dy / dist * step

        return True

    def get_poison_tick(self, game_speed):
        """Урон яда за кадр."""
        if self.poison_timer > 0:
            return self.poison_dps / 60 * game_speed
        return 0
