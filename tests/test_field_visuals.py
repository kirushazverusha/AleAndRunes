import random
import unittest

import pygame

from game.enemies.enemy import Enemy
from game.towers.projectiles import Projectile
from ui.field_renderer import _draw_thunder_chain, _frost_rim, _rune_burst, _speed_rim


class FieldVisualTests(unittest.TestCase):
    def test_rune_hits_and_fade(self):
        for rune, stats, expected in (
            ("Турисаз", {"effect": "stun", "stun_chance": 0}, "stone"),
            ("Турисаз", {"effect": "stun", "stun_chance": 1}, "stun"),
            ("Совело", {"damage": 5}, "sun"),
            ("Эйваз", {"effect": "poison"}, "venom"),
        ):
            with self.subTest(rune=rune, expected=expected):
                target = Enemy("draugr", {})
                shot = Projectile(target.x, target.y, target, (0, 0, 0), 5, "rune", rune,
                                  combat_stats=stats)
                events = []
                shot.update(1, [target], lambda *args: None, None, events)
                event, = events
                self.assertEqual(event["style"], expected)
                self.assertGreater(_rune_burst(expected, 0).get_bounding_rect().width, 0)
                self.assertEqual(_rune_burst(expected, 12).get_bounding_rect().width, 0)

    def test_dead_target_does_not_trigger_sun_burst(self):
        target = Enemy("draugr", {})
        shot = Projectile(target.x, target.y, target, (0, 0, 0), 5, "rune", "Совело")
        target.alive = False
        effects = []
        shot.update(1, [target], lambda *args: None, None, effects)
        self.assertEqual(effects, [])

    def test_speed_aura_has_clear_center(self):
        rim = _speed_rim(115)
        center = rim.get_rect().center
        self.assertEqual(rim.get_at(center).a, 0)
        self.assertGreater(rim.get_bounding_rect().width, 225)

    def test_frost_has_clear_center_and_visible_boundary(self):
        rim = _frost_rim(115)
        cx, cy = rim.get_rect().center
        self.assertEqual(rim.get_at((cx, cy)).a, 0)
        self.assertGreater(rim.get_at((cx + 115, cy)).a, 0)

    def test_chain_follows_actual_hits_and_fades_without_randomness(self):
        enemies = [Enemy("draugr", {}) for _ in range(3)]
        for enemy, pos in zip(enemies, [(20, 35), (85, 55), (161, 30)]):
            enemy.x, enemy.y = pos
        effects = []
        shot = Projectile(20, 35, enemies[0], (255, 220, 80), 24, "recipe", "mjoelnir", "magic")
        shot.update(1, enemies, lambda *args: None, None, effects)
        event, = effects
        self.assertEqual(event["kind"], "mjoelnir")
        self.assertEqual(event["points"], [(e.x, e.y) for e in enemies])
        before = random.getstate()
        surface = pygame.Surface((190, 90))
        _draw_thunder_chain(surface, event)
        for point in event["points"]:
            self.assertGreater(surface.get_at(point).r, 0)
        bright = surface.get_at((20, 35)).r
        surface.fill("black")
        _draw_thunder_chain(surface, dict(event, timer=1))
        self.assertLess(surface.get_at((20, 35)).r, bright)
        self.assertEqual(random.getstate(), before)

    def test_lone_target_has_no_chain(self):
        enemy = Enemy("draugr", {})
        shot = Projectile(enemy.x, enemy.y, enemy, (255, 220, 80), 24, "recipe", "mjoelnir")
        effects = []
        shot.update(1, [enemy], lambda *args: None, None, effects)
        self.assertEqual(effects, [])
