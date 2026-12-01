# ============================================================
#  TOWERS.PY — снаряды и стрельба
#  Класс Projectile, создание снарядов, эффекты попадания
# ============================================================

import math
from config import CELL, RECIPES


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
            self.target.hp = max(0, self.target.hp - self.damage)
            damage_callback(self.damage, self.source_type, self.source_key, self.target)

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
                        radius, self.damage,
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
        draw_circle_func(surface, self.color, (int(self.x), int(self.y)), 5)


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