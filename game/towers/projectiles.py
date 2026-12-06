# ============================================================
#  PROJECTILES.PY — снаряды и поиск цели для башен
#  Расположение: game/towers/projectiles.py
# ============================================================

import math
import pygame
from game.towers.towers_setup import RECIPES
from game.towers.tower_effects import on_projectile_hit


class Projectile:
    """Снаряд, летящий к цели."""

    def __init__(self, x, y, target, color, damage, source_type, source_key,
                 damage_school="physical"):
        self.x = x
        self.y = y
        self.target = target
        self.color = color
        self.damage = damage
        self.source_type = source_type
        self.source_key = source_key
        self.damage_school = damage_school  # "physical", "magic" или "hybrid"
        self.speed = 8
        self.alive = True

        self.slow_factor = None
        self.slow_duration = 0
        self.poison_dps = None
        self.poison_duration = 0

    def update(self, game_speed, enemies, damage_callback, splash_callback,
               lightning_list=None):
        if not self.target.alive:
            self.alive = False
            return False

        dx = self.target.x - self.x
        dy = self.target.y - self.y
        dist = math.hypot(dx, dy)
        step = self.speed * game_speed

        if dist < step:
            impact_damage = self.damage
            recipe = RECIPES.get(self.source_key, {}) if self.source_type == "recipe" else {}
            if recipe.get("effect") == "execute":
                threshold = recipe.get("execute_threshold", 0.35)
                if self.target.hp <= self.target.max_hp * threshold:
                    impact_damage *= recipe.get("execute_multiplier", 2.0)

            dealt = self.target.take_damage(
                impact_damage, self.damage_school, delivery="projectile"
            )
            if dealt <= 0:
                self.alive = False
                return False

            damage_callback(dealt, self.source_type, self.source_key, self.target)
            on_projectile_hit(self, self.target, impact_damage, recipe, splash_callback)

            if self.target.hp <= 0:
                self.target.alive = False
            self.alive = False
            return False

        self.x += dx / dist * step
        self.y += dy / dist * step
        return True

    def draw(self, surface, draw_circle_func):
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
