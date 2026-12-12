# ============================================================
#  PROJECTILES.PY — снаряды и поиск цели для башен
#  Расположение: game/towers/projectiles.py
# ============================================================

import math
import random
import pygame
from game.towers.towers_setup import RECIPES
from game.towers.tower_effects import on_projectile_hit


# Visual lifetimes use the same 60 Hz simulation ticks as lightning_list.
_URUZ_TRAIL_TICKS = 7.0
_URUZ_IMPACT_TICKS = 12
_RUNE_HITS = {"Эйваз": "venom", "Совело": "sun", "Турисаз": "stone"}
_URUZ_CHIPS = ((0.95, 0.30), (-0.75, 0.55), (0.25, -0.97),
               (-0.55, -0.83), (0.55, 0.83), (-0.99, -0.12))


def draw_uruz_impact(screen, event):
    """Draw a confirmed hit; timer/max_timer are remaining/initial game ticks.

    Event: {kind: 'uruz_impact', x, y, crit: bool, timer, max_timer}.
    Rendering is deterministic and never advances the event or combat RNG.
    """
    lifetime = event.get("max_timer", _URUZ_IMPACT_TICKS)
    remaining = event.get("timer", 0)
    if lifetime <= 0 or remaining <= 0:
        return
    progress = 1.0 - min(1.0, remaining / lifetime)
    alpha = round(220 * (1.0 - progress))
    layer = pygame.Surface((72, 72), pygame.SRCALPHA)
    for i, (dx, dy) in enumerate(_URUZ_CHIPS):
        radius = 3 + progress * (14 + i)
        x = round(36 + dx * radius)
        y = round(36 + dy * radius + 7 * progress * progress)
        size = 2 if i % 2 else 3
        pygame.draw.polygon(layer, (167, 151, 129, alpha),
                            [(x - size, y), (x, y - size),
                             (x + size, y + 1), (x, y + size)])
    if event.get("crit", False):
        for i in range(8):
            angle = i * math.tau / 8 + 0.2
            dx, dy = math.cos(angle), math.sin(angle)
            radius = 5 + progress * 24
            start = (round(36 + dx * radius), round(36 + dy * radius))
            end = (round(36 + dx * (radius - 5)), round(36 + dy * (radius - 5)))
            pygame.draw.line(layer, (255, 213, 126, alpha), start, end, 2)
    screen.blit(layer, (round(event["x"]) - 36, round(event["y"]) - 36))


def _draw_uruz_trail(surface, projectile, ux, uy):
    # RemoteProjectile uses Projectile.draw without local movement history.
    history = getattr(projectile, "_uruz_trail", None)
    if history is None:
        history = [(projectile.x - ux * 8 * age,
                    projectile.y - uy * 8 * age, age) for age in range(6, 0, -1)]
    if not history:
        return
    left = math.floor(min(projectile.x, min(p[0] for p in history))) - 3
    top = math.floor(min(projectile.y, min(p[1] for p in history))) - 3
    right = math.ceil(max(projectile.x, max(p[0] for p in history))) + 3
    bottom = math.ceil(max(projectile.y, max(p[1] for p in history))) + 3
    layer = pygame.Surface((right - left + 1, bottom - top + 1), pygame.SRCALPHA)
    previous = (round(projectile.x - left), round(projectile.y - top))
    for px, py, age in reversed(history):
        point = (round(px - left), round(py - top))
        fade = max(0.0, 1.0 - age / _URUZ_TRAIL_TICKS)
        pygame.draw.line(layer, (171, 151, 125, round(165 * fade)),
                         previous, point, 3 if fade > 0.5 else 2)
        previous = point
    surface.blit(layer, (left, top))


def _draw_rune_flight(surface, x, y, ux, uy, key, level):
    """Directional rune silhouettes using only fields shared with RemoteProjectile."""
    level = max(1, min(5, level))
    scale = 1.0 + (level - 1) * 0.12
    if ux == 0 and uy == 0:
        ux = 1.0

    def point(forward, side):
        return (round(x + (ux * forward - uy * side) * scale),
                round(y + (uy * forward + ux * side) * scale))

    if key in ("эйваз", "eihwaz"):
        # A rounded green head and pointed rear read as a drop, not a diamond.
        outline = [point(-13, 0), point(-3, -5), point(3, -6),
                   point(8, -3), point(9, 0), point(8, 3),
                   point(3, 6), point(-3, 5)]
        pygame.draw.polygon(surface, (39, 93, 52), outline)
        pygame.draw.polygon(surface, (95, 183, 91),
                            [point(-10, 0), point(0, -4), point(5, -3),
                             point(7, 0), point(5, 4), point(0, 4)])
        pygame.draw.line(surface, (191, 226, 137), point(1, -3), point(5, -1), 2)
        for i in range(level + 1):
            center = point(-15 - i * 3, (3 + i % 3) * (-1 if i % 2 else 1))
            radius = 2 if i % 2 else 3
            pygame.draw.circle(surface, (63, 130, 66), center, radius, 1)
            pygame.draw.circle(surface, (162, 202, 114),
                               (center[0], center[1] - 1), 1)
    elif key in ("совело", "sowilo"):
        # Small translucent halos keep the flight softer than the later impact.
        glow = pygame.Surface((64, 64), pygame.SRCALPHA)
        pygame.draw.circle(glow, (232, 176, 63, 18), (32, 32), round(15 * scale))
        pygame.draw.circle(glow, (255, 215, 109, 35), (32, 32), round(9 * scale))
        surface.blit(glow, (x - 32, y - 32))
        pygame.draw.line(surface, (157, 111, 42), point(-22, 0), point(5, 0), 3)
        pygame.draw.line(surface, (245, 204, 100), point(-18, 0), point(8, 0), 1)
        pygame.draw.polygon(surface, (218, 164, 59),
                            [point(12, 0), point(0, -5), point(-8, 0), point(0, 5)])
        pygame.draw.polygon(surface, (255, 238, 170),
                            [point(10, 0), point(1, -2), point(-5, 0), point(1, 2)])
        for i in range(level - 1):
            offset = 4 + i * 2
            pygame.draw.line(surface, (188, 148, 65), point(-12, offset),
                             point(-5, offset), 1)
            pygame.draw.line(surface, (188, 148, 65), point(-12, -offset),
                             point(-5, -offset), 1)
    else:  # Thurisaz: a faceted stone with three forward-facing thorns.
        pygame.draw.line(surface, (102, 82, 65), point(-17, 0), point(-4, 0), 3)
        pygame.draw.polygon(surface, (94, 82, 72),
                            [point(-8, -4), point(-3, -7), point(5, -6),
                             point(9, 0), point(5, 6), point(-3, 7), point(-8, 3)])
        for side in (-1, 0, 1):
            pygame.draw.polygon(surface, (165, 135, 101),
                                [point(1, side * 4 - 2),
                                 point(14 if side == 0 else 9, side * 9),
                                 point(3, side * 4 + 2)])
        pygame.draw.polygon(surface, (137, 119, 97),
                            [point(-5, -3), point(0, -5), point(4, -2),
                             point(0, 2), point(-5, 3)])
        pygame.draw.line(surface, (196, 164, 123), point(-4, -3), point(0, -5), 1)
        for i in range(level - 1):
            forward = -5 + i * 2
            pygame.draw.line(surface, (61, 58, 52), point(forward, -1),
                             point(forward + 2, 2), 1)


class Projectile:
    """Снаряд, летящий к цели."""

    def __init__(self, x, y, target, color, damage, source_type, source_key,
                 damage_school="physical", source_cell=None, combat_stats=None):
        self.x = x
        self.y = y
        self.target = target
        self.color = color
        self.damage = damage
        self.source_type = source_type
        self.source_key = source_key
        self.damage_school = damage_school
        self.source_cell = source_cell
        self.combat_stats = combat_stats if combat_stats is not None else (
            RECIPES.get(source_key, {}) if source_type == "recipe" else {}
        )
        self.visual_level = 1
        self.speed = 8
        self.alive = True
        self.extra_crit_chance = 0.0
        self._uruz_trail = (
            [] if source_type == "rune" and str(source_key).lower() in ("уруз", "uruz") else None
        )

    def update(self, game_speed, enemies, damage_callback, splash_callback,
               lightning_list=None, hit_callback=None):
        if not self.target.alive:
            self.alive = False
            return False

        dx = self.target.x - self.x
        dy = self.target.y - self.y
        dist = math.hypot(dx, dy)
        step = self.speed * game_speed

        if dist < step:
            impact_damage = self.damage
            empowered = False
            raw_eff = self.combat_stats.get("effects") or self.combat_stats.get("effect")
            effs = list(raw_eff) if isinstance(raw_eff, (list, tuple, set)) else ([raw_eff] if raw_eff else [])

            if "execute" in effs:
                threshold = self.combat_stats.get("execute_threshold", 0.35)
                if self.target.hp <= self.target.max_hp * threshold:
                    impact_damage *= self.combat_stats.get("execute_multiplier", 2.0)
                    empowered = True

            total_crit = self.extra_crit_chance + (
                self.combat_stats.get("crit_chance", 0.10) if "crit" in effs else 0.0
            )
            critical = total_crit > 0 and random.random() < total_crit
            if critical:
                impact_damage *= self.combat_stats.get("crit_mult", 2.0)
            pierce = self.combat_stats.get("armor_pierce", 0.0) if "armor_pierce" in effs else 0.0
            dealt = self.target.take_damage(
                impact_damage, self.damage_school, delivery="projectile", armor_pierce=pierce
            )
            if dealt <= 0:
                self.alive = False
                return False
            if self._uruz_trail is not None and lightning_list is not None:
                lightning_list.append({
                    "kind": "uruz_impact", "x": self.target.x, "y": self.target.y,
                    "crit": critical, "timer": _URUZ_IMPACT_TICKS,
                    "max_timer": _URUZ_IMPACT_TICKS,
                })
            patron = getattr(self, "patron_god", None)
            if lightning_list is not None and (patron == "thor" or (patron == "loki" and critical)):
                lightning_list.append({
                    "kind": "patron_impact", "patron": patron,
                    "x": self.target.x, "y": self.target.y,
                    "timer": 18, "max_timer": 18,
                })
            damage_callback(dealt, self.source_type, self.source_key,
                            self.target, self.source_cell)

            previous_stun = self.target.stun_timer
            on_projectile_hit(
                self, self.target, impact_damage, self.combat_stats,
                splash_callback, enemies, damage_callback, lightning_list
            )
            stunned = self.target.hp > 0 and self.target.stun_timer > previous_stun
            if lightning_list is not None and self.source_type == "rune":
                style = _RUNE_HITS.get(self.source_key)
                if style:
                    lifetime = 8 if style == "sun" else 14
                    lightning_list.append({
                        "kind": "rune_impact", "x": self.target.x, "y": self.target.y,
                        "style": "stun" if style == "stone" and stunned else style,
                        "timer": lifetime, "max_timer": lifetime,
                    })
            if hit_callback:
                hit_callback(self, empowered, stunned)

            if self.target.hp <= 0:
                self.target.alive = False
            self.alive = False
            return False

        if self._uruz_trail is not None and game_speed > 0:
            self._uruz_trail[:] = [(px, py, age + game_speed)
                                  for px, py, age in self._uruz_trail
                                  if age + game_speed < _URUZ_TRAIL_TICKS]
            if game_speed < _URUZ_TRAIL_TICKS:
                self._uruz_trail.append((self.x, self.y, game_speed))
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

        if self.source_type == "rune" and key in (
                "эйваз", "eihwaz", "совело", "sowilo", "турисаз", "thurisaz"):
            _draw_rune_flight(surface, x, y, ux, uy, key, self.visual_level)
            return

        if self.source_type == "recipe" and key in RECIPES:
            # Local coordinates keep every silhouette aligned with its flight.
            def point(forward, side):
                return (round(x + ux * forward - uy * side),
                        round(y + uy * forward + ux * side))

            pygame.draw.line(surface, self.color, point(-17, 0), (x, y), 2)
            if key == "mjoelnir":
                pygame.draw.lines(surface, (255, 235, 135), False,
                                  [point(-13, 1), point(-5, -4), point(-4, 1),
                                   point(3, -3), point(0, 3), point(10, -1)], 3)
            elif key == "jormungandr":
                pygame.draw.lines(surface, (118, 224, 105), False,
                                  [point(-15, -3), point(-10, 3), point(-5, -3),
                                   point(0, 3), point(6, 0)], 3)
                pygame.draw.circle(surface, (216, 255, 157), point(6, 0), 3)
            elif key == "gridrvel":
                pygame.draw.line(surface, (182, 151, 110), point(-10, 0), point(8, 0), 3)
                pygame.draw.polygon(surface, (220, 188, 255),
                                    [point(12, 0), point(2, -5), point(2, 5)])
            elif key == "plasma":
                pygame.draw.circle(surface, (230, 102, 210), (x, y), 7)
                pygame.draw.circle(surface, (255, 220, 255), (x, y), 3)
                pygame.draw.circle(surface, (130, 205, 255), point(-2, 1), 10, 1)
            elif key == "ice_hammer":
                pygame.draw.line(surface, (197, 230, 244), point(-10, 0), point(3, 0), 3)
                pygame.draw.polygon(surface, (136, 205, 240),
                                    [point(2, -8), point(8, -8), point(8, 8), point(2, 8)])
                pygame.draw.line(surface, (232, 252, 255), point(5, -6), point(5, 6), 2)
            elif key == "squall":
                for side in (-5, 0, 5):
                    pygame.draw.line(surface, (245, 239, 166), point(-11, side),
                                     point(8 - abs(side), side), 2)
            elif key == "stonebreaker":
                pygame.draw.polygon(surface, (151, 100, 64),
                                    [point(-7, -5), point(3, -7), point(9, -2),
                                     point(6, 6), point(-5, 7)])
                pygame.draw.line(surface, (238, 186, 109), point(-4, -3), point(3, 3), 2)
            elif key == "fenrir_hunt":
                for side in (-5, 0, 5):
                    pygame.draw.line(surface, (242, 122, 116), point(-8, side),
                                     point(7, side - 2), 2)
            elif key == "gungnir":
                pygame.draw.line(surface, (220, 180, 95), point(-16, 0), point(7, 0), 3)
                pygame.draw.polygon(surface, (255, 240, 150),
                                    [point(15, 0), point(4, -5), point(7, 0), point(4, 5)])
                pygame.draw.line(surface, (255, 255, 220), point(3, 0), point(13, 0), 1)
            elif key == "svartalf_twilight":
                pygame.draw.polygon(surface, (150, 95, 205),
                                    [point(11, 0), point(1, -5), point(-8, 0), point(1, 5)])
                pygame.draw.line(surface, (120, 235, 120), point(-5, 0), point(7, 0), 2)
                pygame.draw.circle(surface, (210, 255, 170), point(8, 0), 2)
            elif key == "ragnarok":
                pygame.draw.circle(surface, (255, 85, 105), (x, y), 8)
                pygame.draw.circle(surface, (255, 225, 115), (x, y), 4)
                pygame.draw.lines(surface, (140, 225, 255), False,
                                  [point(-14, -4), point(-5, 3), point(2, -4), point(10, 2)], 2)
        elif key in ("уруз", "uruz"):
            _draw_uruz_trail(surface, self, ux, uy)
            pygame.draw.polygon(surface, (129, 117, 101),
                                [(x + int(ux * 7), y + int(uy * 7)),
                                 (x - int(uy * 5), y + int(ux * 5)),
                                 (x - int(ux * 7), y - int(uy * 7)),
                                 (x + int(uy * 5), y - int(ux * 5))])
            pygame.draw.circle(surface, (210, 196, 169), (x, y), 2)
            return  # Uruz tiers share the timed trail, without permanent dots.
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

        # Higher tiers leave a longer, segmented trail behind the projectile.
        for i in range(1, min(5, self.visual_level)):
            distance = 10 + i * 5
            point = (int(x - ux * distance), int(y - uy * distance))
            pygame.draw.circle(surface, self.color, point, max(1, 3 - i // 2))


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
