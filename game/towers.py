# ============================================================
#  TOWERS.PY — снаряды и стрельба
#  Класс Projectile, создание снарядов, эффекты попадания
# ============================================================

import math
import pygame
from game.config import CELL, RECIPES


class Projectile:
    """
    Снаряд, летящий к цели.
    При попадании наносит урон и применяет эффект (если есть).
    """

    def __init__(self, x, y, target, color, damage, source_type, source_key):
        """
        x, y         — стартовая позиция (пиксели)
        target       — объект Enemy (цель)
        color        — цвет снаряда
        damage       — урон при попадании
        source_type  — "rune" или "recipe"
        source_key   — тип руны ("Уруз") или ключ рецепта ("mjoelnir")
        """
        self.x = x
        self.y = y
        self.target = target
        self.color = color
        self.damage = damage
        self.source_type = source_type
        self.source_key = source_key
        self.speed = 8
        self.alive = True

        # --- Эффекты (по умолчанию — нет) ---
        self.slow_factor = None        # замедление (0.8 = до 80%)
        self.slow_duration = 0         # длительность замедления (кадров)
        self.poison_dps = None         # урон яда в секунду
        self.poison_duration = 0       # длительность яда (кадров)

    def update(self, game_speed, enemies, damage_callback, splash_callback,
               lightning_list=None):
        """
        Двигает снаряд. При попадании наносит урон.
        Возвращает True, если снаряд ещё жив.
        damage_callback(damage, source_type, source_key) — начислить урон.
        splash_callback(x, y, radius, damage, source_key, exclude) — урон по площади.
        """
        # Цель мертва — снаряд исчезает
        if not self.target.alive:
            self.alive = False
            return False

        dx = self.target.x - self.x
        dy = self.target.y - self.y
        dist = math.hypot(dx, dy)
        step = self.speed * game_speed

        if dist < step:
            # Попадание!
            impact_damage = self.damage
            recipe = RECIPES.get(self.source_key, {}) if self.source_type == "recipe" else {}
            if recipe.get("effect") == "execute":
                threshold = recipe.get("execute_threshold", 0.35)
                if self.target.hp <= self.target.max_hp * threshold:
                    impact_damage *= recipe.get("execute_multiplier", 2.0)
            dealt = self.target.take_damage(impact_damage, "projectile")
            if dealt <= 0:
                self.alive = False
                return False
            damage_callback(dealt, self.source_type, self.source_key, self.target)

            if self.source_type == "rune":
                if self.slow_factor is not None:
                    self.target.apply_slow(self.slow_factor, self.slow_duration)
                if self.poison_dps is not None:
                    self.target.apply_poison(
                        self.poison_dps,
                        self.poison_duration,
                        source_type="rune",
                        source_key=self.source_key,
                    )

            # --- Эффекты от рецептов ---
            if self.source_type == "recipe":
                recipe = RECIPES[self.source_key]               # рецепт
                effect = recipe.get("effect")                   # эффект

                # --- Урон по площади ---
                if effect == "splash":
                    radius = recipe.get("splash_radius", 1.5)           # радиус
                    splash_callback(
                        self.target.x, self.target.y,
                        radius, impact_damage,
                        self.source_key, self.target
                    )

                # --- Замедление ---
                elif effect == "slow":
                    self.target.apply_slow(
                        recipe.get("slow_factor", 0.5),
                        recipe.get("slow_duration", 120)
                    )

                elif effect == "aura_slow":
                    # Снаряд Фимбулвинтера: сильное замедление на 2 сек
                    self.target.apply_projectile_slow(
                        recipe.get("projectile_slow_factor", 0.5),
                        recipe.get("projectile_slow_duration", 120)
                    )

                # --- Яд ---
                elif effect == "poison":
                    self.target.apply_poison(
                        recipe.get("poison_dps", 10),
                        recipe.get("poison_duration", 300),
                        source_type="recipe",
                        source_key=self.source_key,
                    )

                # --- Оглушение ---
                elif effect == "stun":
                    self.target.apply_stun(recipe.get("stun_duration", 60))

                elif effect == "mark":
                    self.target.apply_mark(
                        recipe.get("mark_duration", 180),
                        recipe.get("mark_damage_factor", 1.2),
                    )

            # Цель умерла?
            if self.target.hp <= 0:
                self.target.alive = False
            self.alive = False
            return False

        # Летим к цели
        self.x += dx / dist * step
        self.y += dy / dist * step
        return True

    def draw(self, surface, draw_circle_func):
        """Рисует снаряд — цветной кружок."""
        x, y = int(self.x), int(self.y)
        dx = self.target.x - self.x
        dy = self.target.y - self.y
        distance = math.hypot(dx, dy) or 1
        ux, uy = dx / distance, dy / distance
        tail = (int(x - ux * 13), int(y - uy * 13))
        key = str(self.source_key).lower()

        if key in ("уруз", "uruz"):
            pygame.draw.line(surface, (150, 45, 40), tail, (x, y), 4)
            pygame.draw.polygon(surface, (255, 118, 72),
                                [(x + int(ux * 7), y + int(uy * 7)),
                                 (x - int(uy * 5), y + int(ux * 5)),
                                 (x - int(ux * 7), y - int(uy * 7)),
                                 (x + int(uy * 5), y - int(ux * 5))])
            pygame.draw.circle(surface, (255, 220, 130), (x, y), 2)
        elif key in ("иса", "isa", "fimbulwinter", "ice_hammer"):
            pygame.draw.line(surface, (76, 158, 238), tail, (x, y), 3)
            pygame.draw.polygon(surface, (164, 232, 255),
                                [(x, y - 7), (x + 5, y), (x, y + 7), (x - 5, y)])
            pygame.draw.line(surface, (245, 255, 255), (x, y - 5), (x, y + 4), 2)
        elif key in ("эйваз", "eihwaz", "jormungandr"):
            pygame.draw.line(surface, (43, 132, 70), tail, (x, y), 3)
            pygame.draw.polygon(surface, (120, 230, 111),
                                [(x, y - 6), (x + 5, y + 2), (x, y + 7), (x - 5, y + 2)])
            pygame.draw.circle(surface, (220, 255, 150), (x, y - 1), 2)
        elif key in ("совело", "sowilo", "mjoelnir", "squall"):
            pygame.draw.line(surface, (208, 146, 44), tail, (x, y), 3)
            pygame.draw.line(surface, (255, 248, 150), (x - 6, y), (x + 6, y), 2)
            pygame.draw.line(surface, (255, 248, 150), (x, y - 6), (x, y + 6), 2)
            pygame.draw.circle(surface, (255, 255, 220), (x, y), 3)
        elif key == "stonebreaker":
            pygame.draw.line(surface, (106, 71, 48), tail, (x, y), 5)
            pygame.draw.rect(surface, (151, 100, 64), (x - 5, y - 5, 10, 10))
            pygame.draw.rect(surface, (238, 186, 109), (x - 3, y - 3, 6, 6))
        elif key == "fenrir_hunt":
            pygame.draw.line(surface, (144, 48, 62), tail, (x, y), 3)
            pygame.draw.polygon(surface, (242, 122, 116),
                                [(x + 7, y), (x - 2, y - 5), (x - 5, y), (x - 2, y + 5)])
        elif key == "rune_mark":
            pygame.draw.line(surface, (125, 62, 177), tail, (x, y), 3)
            pygame.draw.circle(surface, (229, 151, 255), (x, y), 6, 2)
            pygame.draw.circle(surface, (255, 225, 255), (x, y), 2)
        else:
            pygame.draw.line(surface, self.color, tail, (x, y), 3)
            draw_circle_func(surface, self.color, (x, y), 5)


def find_target(x, y, range_px, enemies):
    """
    Ищет ближайшего врага в радиусе.
    x, y — пиксельная позиция башни.
    range_px — радиус в пикселях.
    Возвращает Enemy или None.
    """
    target = None
    best_dist = range_px

    for e in enemies:
        if not e.alive:
            continue
        d = math.hypot(e.x - x, e.y - y)
        if d < best_dist:
            target = e
            best_dist = d

    return target

# ============================================================
#  СПЕЦ-ЭФФЕКТЫ БАШЕН (перенос из main.py)
#  main.update_logic вызывает их для башен, у которых
#  recipe["effect"] == "aura_slow" / "aura_damage" / "chain_lightning".
#  Рецепт передаётся АРГУМЕНТОМ, а не читается из глобального RECIPES —
#  так бонусы карт (state["recipe_stats"]) работают и для спец-эффектов.
# ============================================================

def apply_aura_slow(tower_x, tower_y, radius_px, factor, enemies, duration=2):
    """Фимбулвинтер (aura_slow): каждый кадр замедляет врагов в радиусе.

    tower_x, tower_y — позиция башни в пикселях;
    radius_px        — радиус ауры в пикселях;
    factor           — во сколько раз замедляем (0.5 = вдвое медленнее);
    duration         — длительность в кадрах (2 — обновляется каждый кадр).

    Возвращает количество затронутых врагов (удобно для debug-вывода).
    """
    count = 0
    for e in enemies:
        if not e.alive:
            continue
        if math.hypot(e.x - tower_x, e.y - tower_y) <= radius_px:
            e.apply_slow(factor, duration)
            count += 1
    return count


def apply_aura_damage(tower_x, tower_y, radius_px, dps, enemies,
                      damage_callback, source_key, game_speed=1.0):
    """Огненный щит (aura_damage): тикает урон по всем врагам в радиусе.

    damage_callback(damage, source_type, source_key, enemy) —
    та же сигнатура, что у снарядов (записывает урон в статистику).
    source_key — ключ рецепта, чтобы урон попадал в recipe_damage_stats.

    Возвращает список врагов, по которым тикнул урон.
    """
    dmg = dps * game_speed
    hit = []
    for e in enemies:
        if not e.alive:
            continue
        if math.hypot(e.x - tower_x, e.y - tower_y) <= radius_px:
            dealt = e.take_damage(dmg, "aura")
            damage_callback(dealt, "recipe", source_key, e)
            if e.hp <= 0:
                e.alive = False
            hit.append(e)
    return hit


def fire_chain_lightning(tower_x, tower_y, first_target, damage, source_key,
                         enemies, damage_callback, lightning_list,
                         max_jumps=3, jump_radius_px=None, decay=0.8):
    """Мьёльнир (chain_lightning): молния перескакивает на ближайших врагов.

    ВАЖНО: damage и параметры прыжков берутся из ПЕРЕДАННОГО рецепта,
    а не из глобального RECIPES — иначе бонусы карт не действуют на молнию.

    tower_x, tower_y — позиция башни (пиксели);
    first_target     — враг, по которому выстрелили;
    lightning_list   — список для отрисовки: сегменты (x1, y1, x2, y2);
    max_jumps        — сколько перескоков после первой цели;
    jump_radius_px   — радиус поиска следующей цели (None = 3 клетки);
    decay            — во сколько раз слабее каждый следующий прыжок.

    Возвращает список поражённых врагов.
    """
    if jump_radius_px is None:
        jump_radius_px = 3 * CELL

    hit = [first_target]

    # Первая цель получает полный урон
    if first_target.alive:
        dealt = first_target.take_damage(damage, "chain")
        damage_callback(dealt, "recipe", source_key, first_target)
        if first_target.hp <= 0:
            first_target.alive = False
    if lightning_list is not None:
        lightning_list.append((tower_x, tower_y, first_target.x, first_target.y))

    # Перескоки: каждый раз — ближайший ещё не поражённый враг
    cur = first_target
    dmg = damage
    for _ in range(max_jumps):
        nxt = None
        best = jump_radius_px
        for e in enemies:
            if not e.alive or e in hit:
                continue
            d = math.hypot(e.x - cur.x, e.y - cur.y)
            if d < best:
                nxt, best = e, d
        if nxt is None:
            break
        dmg = int(dmg * decay)
        dealt = nxt.take_damage(dmg, "chain")
        damage_callback(dealt, "recipe", source_key, nxt)
        if nxt.hp <= 0:
            nxt.alive = False
        hit.append(nxt)
        if lightning_list is not None:
            lightning_list.append((cur.x, cur.y, nxt.x, nxt.y))
        cur = nxt

    return hit
# ============================================================
#  СПЕЦ-ЭФФЕКТЫ БАШЕН (перенос из main.py)
#  main.update_logic вызывает их для башен, у которых
#  recipe["effect"] == "aura_slow" / "aura_damage" / "chain_lightning".
# ============================================================

def apply_aura_slow(tower_x, tower_y, radius_px, factor, enemies):
    """Фимбулвинтер: каждый кадр замедляет врагов в радиусе.

    tower_x, tower_y — позиция башни в пикселях;
    radius_px        — радиус ауры в пикселях;
    factor           — во сколько раз замедляем (0.7 = скорость 70%).
    Возвращает количество затронутых врагов (для debug-вывода).
    """
    count = 0
    for e in enemies:
        if not e.alive:
            continue
        if math.hypot(e.x - tower_x, e.y - tower_y) <= radius_px:
            e.apply_aura_slow(factor)
            count += 1
    return count


def apply_aura_damage(tower_x, tower_y, radius_px, dps, enemies,
                      damage_callback, source_key, game_speed=1.0):
    """Огненный щит: тикает урон по всем врагам в радиусе.

    damage_callback(dmg, source_type, source_key, enemy) — колбэк статистики
    (в main.py это aura_damage_callback — без всплывающих цифр).
    """
    tick = dps / 60 * game_speed
    for e in enemies:
        if not e.alive:
            continue
        if math.hypot(e.x - tower_x, e.y - tower_y) <= radius_px:
            dealt = e.take_damage(tick, "aura")
            damage_callback(dealt, "recipe", source_key, e)
            e.burning_timer = 3
            if e.hp <= 0:
                e.alive = False


def fire_chain_lightning(tower_x, tower_y, first_target, damage, source_key,
                         enemies, damage_callback, lightning_list,
                         falloff=None, chain_range_px=None):
    """Мьёльнир: молния перескакивает на ближайших врагов с затуханием.

    damage берётся из ПЕРЕДАННОГО рецепта, а не из глобального RECIPES —
    так бонусы карт (state["recipe_stats"]) действуют и на молнию.
    lightning_list — state["lightning_effects"], формат {"points": [...], "timer": 12}.
    """
    if falloff is None:
        falloff = [1.0, 0.6, 0.3]
    if chain_range_px is None:
        chain_range_px = 3 * CELL

    points = [(tower_x, tower_y), (int(first_target.x), int(first_target.y))]

    def _hit(enemy, dmg_amount):
        dealt = enemy.take_damage(dmg_amount, "recipe")
        damage_callback(dealt, "recipe", source_key, enemy)
        if enemy.hp <= 0:
            enemy.alive = False

    _hit(first_target, damage)

    used = [first_target]
    current = first_target
    for i in range(1, len(falloff)):
        next_target = None
        next_dist = chain_range_px
        for e in enemies:
            if not e.alive or e in used:
                continue
            d = math.hypot(e.x - current.x, e.y - current.y)
            if d < next_dist:
                next_target = e
                next_dist = d
        if next_target is None:
            break
        _hit(next_target, damage * falloff[i])
        points.append((int(next_target.x), int(next_target.y)))
        used.append(next_target)
        current = next_target

    if lightning_list is not None:
        lightning_list.append({
            "points": points,
            "timer": 12,
            "color": (255, 224, 96),
        })
    return points
