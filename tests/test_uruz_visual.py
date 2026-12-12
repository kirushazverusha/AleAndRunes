"""Uruz visuals follow confirmed damage and never consume combat randomness."""
import copy
import json
import random
import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch

import pygame

from game.core.net_sync import RemoteProjectile, build_coop_snapshot, _serialize_field_view
from game.core.state import GameState
from game.enemies.enemy import Enemy
from game.towers.projectiles import Projectile, draw_uruz_impact


class UruzVisualTests(unittest.TestCase):
    def setUp(self):
        self.enemy = SimpleNamespace(x=100.25, y=100.75, alive=True, hp=100,
                                     max_hp=100, stun_timer=0)
        self.enemy.take_damage = Mock(side_effect=self.take_damage)
        self.events = []
        self.damage = Mock()
        self.hit = Mock()
        self.screen = pygame.Surface((256, 256), pygame.SRCALPHA)

    def take_damage(self, amount, *args, **kwargs):
        self.enemy.hp -= amount
        return amount

    def projectile(self, key="Уруз", source_type="rune", stats=None):
        return Projectile(self.enemy.x, self.enemy.y, self.enemy, (220, 60, 60),
                          10, source_type, key, source_cell=(2, 3),
                          combat_stats=stats if stats is not None else
                          {"effect": "crit", "crit_chance": 0.1, "crit_mult": 2})

    def update(self, projectile, speed=1, events=True):
        return projectile.update(speed, [self.enemy], self.damage, Mock(),
                                 self.events if events else None, self.hit)

    def test_confirmed_ordinary_and_critical_hit_format_and_callbacks(self):
        for roll, crit in ((0.5, False), (0.01, True)):
            with self.subTest(crit=crit):
                self.setUp()
                projectile = self.projectile()
                with patch("game.towers.projectiles.random.random", return_value=roll) as rng:
                    self.assertFalse(self.update(projectile))
                rng.assert_called_once_with()
                self.assertEqual(self.events, [{"kind": "uruz_impact", "x": 100.25,
                                               "y": 100.75, "crit": crit,
                                               "timer": 12, "max_timer": 12}])
                self.assertIs(self.events[0]["crit"], crit)
                expected = 20 if crit else 10
                self.enemy.take_damage.assert_called_once_with(
                    expected, "physical", delivery="projectile", armor_pierce=0.0)
                self.damage.assert_called_once_with(expected, "rune", "Уруз", self.enemy, (2, 3))
                self.hit.assert_called_once_with(projectile, False, False)
                self.assertEqual(json.loads(json.dumps(self.events)), self.events)

    def test_flight_dead_and_zero_damage_never_emit_impact(self):
        projectile = self.projectile()
        projectile.x = 0
        self.assertTrue(self.update(projectile))
        self.assertEqual(self.events, [])
        self.enemy.take_damage.assert_not_called()
        self.enemy.alive = False
        self.assertFalse(self.update(projectile))
        self.assertEqual(self.events, [])
        self.enemy.take_damage.assert_not_called()
        self.enemy.alive = True
        self.enemy.take_damage = Mock(return_value=0)
        with patch("game.towers.projectiles.random.random", return_value=0):
            self.assertFalse(self.update(self.projectile()))
        self.assertEqual(self.events, [])
        self.damage.assert_not_called()
        self.hit.assert_not_called()

    def test_lethal_damage_still_emits_hit_at_target_position(self):
        self.enemy.hp = 5
        with patch("game.towers.projectiles.random.random", return_value=0.5):
            self.update(self.projectile())
        self.assertFalse(self.enemy.alive)
        self.assertEqual(len(self.events), 1)
        self.assertEqual((self.events[0]["x"], self.events[0]["y"]), (100.25, 100.75))

    def test_other_runes_and_recipes_do_not_emit_uruz_events(self):
        for source_type, key in (("rune", "Иса"), ("recipe", "gungnir"),
                                 ("recipe", "Уруз")):
            with self.subTest(key=key, source_type=source_type):
                self.update(self.projectile(key, source_type, stats={}))
                self.assertEqual(self.events, [])

    def test_alias_extra_crit_and_execute_are_distinguished(self):
        projectile = self.projectile("uruz", stats={"effect": "execute"})
        self.enemy.hp = 30
        self.update(projectile)
        self.assertFalse(self.events[-1]["crit"])
        self.hit.assert_called_once_with(projectile, True, False)
        projectile = self.projectile("uruz", stats={})
        projectile.extra_crit_chance = 1
        self.update(projectile)
        self.assertTrue(self.events[-1]["crit"])

    def test_rendering_and_optional_events_preserve_combat_rng_and_results(self):
        initial = random.getstate()
        try:
            results = []
            for enabled in (False, True):
                self.setUp()
                random.seed(1729)
                projectile = self.projectile()
                projectile.x = 0
                for _ in range(20):
                    if enabled:
                        projectile.draw(self.screen, pygame.draw.circle)
                    if not self.update(projectile, events=enabled):
                        break
                for event in self.events:
                    draw_uruz_impact(self.screen, event)
                results.append((self.enemy.hp, self.enemy.alive, random.getstate(),
                                self.enemy.take_damage.call_args_list,
                                self.damage.call_count, self.hit.call_count))
            self.assertEqual(results[0], results[1])
        finally:
            random.setstate(initial)

    def test_real_shield_damage_and_invulnerability(self):
        enemy = Enemy("skeleton", {}, 1)
        projectile = self.projectile(stats={})
        projectile.target = enemy
        projectile.x, projectile.y = enemy.x, enemy.y
        hp = enemy.hp
        self.update(projectile)
        self.assertAlmostEqual(enemy.hp, hp - 6)
        self.assertEqual(len(self.events), 1)
        enemy = Enemy("nix", {}, 1)
        enemy.nix_invulnerable = True
        hp = enemy.hp
        projectile = self.projectile(stats={})
        projectile.target = enemy
        projectile.x, projectile.y = enemy.x, enemy.y
        self.update(projectile)
        self.assertAlmostEqual(enemy.hp, hp)
        self.assertEqual(len(self.events), 1)

    def test_real_dodge_uses_existing_roll_and_emits_no_critical_sparks(self):
        enemy = Enemy("wolf", {}, 4)
        projectile = self.projectile(stats={"effect": "crit", "crit_chance": 1})
        projectile.target = enemy
        projectile.x, projectile.y = enemy.x, enemy.y
        hp = enemy.hp
        with patch("game.towers.projectiles.random.random", return_value=0) as rng:
            self.update(projectile)
        self.assertEqual(rng.call_count, 2)  # Existing crit roll followed by dodge.
        self.assertEqual(enemy.hp, hp)
        self.assertEqual(self.events, [])
        self.damage.assert_not_called()

    def test_trail_is_bounded_timed_and_does_not_advance_during_pause(self):
        for speed in (1, 2):
            with self.subTest(speed=speed):
                projectile = self.projectile(stats={})
                projectile.x = -1000
                for _ in range(40):
                    self.update(projectile, speed)
                self.assertLessEqual(len(projectile._uruz_trail), 7)
                self.assertTrue(all(0 < age < 7 for _, _, age in projectile._uruz_trail))
                history = list(projectile._uruz_trail)
                position = (projectile.x, projectile.y)
                for _ in range(10):
                    self.update(projectile, 0)
                    projectile.draw(self.screen, pygame.draw.circle)
                self.assertEqual(projectile._uruz_trail, history)
                self.assertEqual((projectile.x, projectile.y), position)
                self.update(projectile, 8)
                self.assertEqual(projectile._uruz_trail, [])

    def test_impact_fades_expires_and_sparks_require_crit_without_mutation(self):
        event = {"kind": "uruz_impact", "x": 128, "y": 128,
                 "crit": False, "timer": 10, "max_timer": 12}
        before = copy.deepcopy(event)
        rng = random.getstate()
        with patch("game.towers.projectiles.pygame.draw.line", wraps=pygame.draw.line) as line:
            draw_uruz_impact(self.screen, event)
            line.assert_not_called()
            ordinary_alpha = sum(pygame.image.tobytes(self.screen, "RGBA")[3::4])
            self.screen.fill((0, 0, 0, 0))
            event["timer"] = 1
            draw_uruz_impact(self.screen, event)
            self.assertLess(sum(pygame.image.tobytes(self.screen, "RGBA")[3::4]), ordinary_alpha)
            event.update(timer=10, crit=True)
            draw_uruz_impact(self.screen, event)
            self.assertEqual(line.call_count, 8)
        event.update(timer=10, crit=False)
        self.assertEqual(event, before)
        self.assertEqual(random.getstate(), rng)
        for timer, lifetime in ((0, 12), (-1, 12), (1, 0)):
            self.screen.fill((0, 0, 0, 0))
            event.update(timer=timer, max_timer=lifetime)
            draw_uruz_impact(self.screen, event)
            self.assertFalse(self.screen.get_bounding_rect().width)

    def test_snapshot_schema_and_remote_draw_without_local_history(self):
        state = GameState()
        state.projectiles = [self.projectile(stats={})]
        state.lightning_effects = [{"kind": "uruz_impact", "x": 100, "y": 100,
                                    "crit": True, "timer": 12, "max_timer": 12}]
        for snapshot in (build_coop_snapshot(state), _serialize_field_view(state)):
            self.assertNotIn("lightning_effects", snapshot)
            data = json.loads(json.dumps(snapshot["projectiles"][0]))
            self.assertEqual(set(data), {"x", "y", "tx", "ty", "c", "st", "sk", "lv"})
            remote = RemoteProjectile(data)
            self.assertFalse(hasattr(remote, "_uruz_trail"))
            remote.draw(self.screen, pygame.draw.circle)
            self.assertTrue(self.screen.get_bounding_rect().width)


if __name__ == "__main__":
    unittest.main()
