"""Patron impact events reuse confirmed damage and the existing crit roll."""
import json
import random
import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch

from game.enemies.enemy import Enemy
from game.towers.projectiles import Projectile


class PatronImpactTests(unittest.TestCase):
    def setUp(self):
        self.enemy = SimpleNamespace(x=100.25, y=80.75, hp=100, max_hp=100,
                                     alive=True, stun_timer=0)
        def take_damage(amount, *args, **kwargs):
            dealt = min(self.enemy.hp, amount)
            self.enemy.hp -= dealt
            return dealt
        self.enemy.take_damage = Mock(side_effect=take_damage)
        self.events = []
        self.damage = Mock()
        self.hit = Mock()

    def projectile(self, patron, stats=None, source_type="recipe", key="test"):
        shot = Projectile(self.enemy.x, self.enemy.y, self.enemy, (200, 150, 100),
                          10, source_type, key, source_cell=(2, 3),
                          combat_stats=stats if stats is not None else {})
        shot.patron_god = patron
        return shot

    def update(self, shot, with_events=True):
        return shot.update(1, [self.enemy], self.damage, Mock(),
                           self.events if with_events else None, self.hit)

    def expected(self, patron):
        return {"kind": "patron_impact", "patron": patron, "x": 100.25,
                "y": 80.75, "timer": 18, "max_timer": 18}

    def test_thor_emits_for_ordinary_and_critical_positive_damage(self):
        for crit in (False, True):
            with self.subTest(crit=crit):
                self.setUp()
                stats = {"effect": "crit", "crit_chance": 1} if crit else {}
                shot = self.projectile("thor", stats)
                with patch("game.towers.projectiles.random.random", return_value=0) as rng:
                    self.assertFalse(self.update(shot))
                self.assertEqual(rng.call_count, int(crit))
                self.assertEqual(self.events, [self.expected("thor")])
                self.damage.assert_called_once_with(20 if crit else 10, "recipe", "test",
                                                    self.enemy, (2, 3))
                self.hit.assert_called_once_with(shot, False, False)
                self.assertEqual(json.loads(json.dumps(self.events)), self.events)

    def test_loki_requires_actual_successful_crit_roll(self):
        for roll, emits in ((0.1, True), (0.5, False), (0.9, False)):
            with self.subTest(roll=roll):
                self.setUp()
                shot = self.projectile("loki", {"effect": "crit", "crit_chance": .5})
                with patch("game.towers.projectiles.random.random", return_value=roll) as rng:
                    self.update(shot)
                rng.assert_called_once_with()
                self.assertEqual(self.events, [self.expected("loki")] if emits else [])

    def test_loki_accepts_extra_crit_and_rejects_execute_without_crit(self):
        shot = self.projectile("loki")
        shot.extra_crit_chance = 1
        self.update(shot)
        self.assertEqual(self.events, [self.expected("loki")])
        self.setUp()
        self.enemy.hp = 30
        shot = self.projectile("loki", {"effect": "execute"})
        with patch("game.towers.projectiles.random.random") as rng:
            self.update(shot)
            rng.assert_not_called()
        self.assertEqual(self.events, [])
        self.hit.assert_called_once_with(shot, True, False)

    def test_no_events_during_flight_or_for_dead_or_blocked_targets(self):
        for patron in ("thor", "loki"):
            with self.subTest(patron=patron):
                self.setUp()
                shot = self.projectile(patron, {"effect": "crit", "crit_chance": 1})
                shot.x = 0
                self.assertTrue(self.update(shot))
                self.assertEqual(self.events, [])
                self.enemy.take_damage.assert_not_called()
                self.enemy.alive = False
                self.assertFalse(self.update(shot))
                self.assertEqual(self.events, [])
                self.enemy.take_damage.assert_not_called()
                self.enemy.alive = True
                for dealt in (0, -1):
                    self.enemy.take_damage = Mock(return_value=dealt)
                    self.update(self.projectile(patron, {"effect": "crit", "crit_chance": 1}))
                    self.assertEqual(self.events, [])
                self.damage.assert_not_called()
                self.hit.assert_not_called()

    def test_lethal_and_fractional_damage_still_confirm_impact(self):
        for patron in ("thor", "loki"):
            for hp in (1, .25):
                with self.subTest(patron=patron, hp=hp):
                    self.setUp()
                    self.enemy.hp = hp
                    shot = self.projectile(patron, {"effect": "crit", "crit_chance": 1})
                    self.update(shot)
                    self.assertFalse(self.enemy.alive)
                    self.assertEqual(self.events, [self.expected(patron)])
                    self.assertEqual(self.damage.call_args.args[0], hp)

    def test_missing_unknown_patron_and_optional_event_list_are_supported(self):
        for patron in (None, "none", "odin", "freya"):
            self.setUp()
            shot = self.projectile(patron, {"effect": "crit", "crit_chance": 1})
            if patron is None:
                del shot.patron_god
            self.update(shot)
            self.assertEqual(self.events, [])
        for patron in ("thor", "loki"):
            self.setUp()
            self.update(self.projectile(patron, {"effect": "crit", "crit_chance": 1}), False)
            self.assertEqual(self.events, [])
            self.damage.assert_called_once()
            self.hit.assert_called_once()

    def test_patron_events_coexist_with_existing_rune_events(self):
        for key, kind in (("Уруз", "uruz_impact"), ("Совело", "rune_impact")):
            for patron in ("thor", "loki"):
                self.setUp()
                shot = self.projectile(patron, {"effect": "crit", "crit_chance": 1}, "rune", key)
                self.update(shot)
                self.assertEqual(sum(event["kind"] == kind for event in self.events), 1)
                self.assertEqual([e for e in self.events if e["kind"] == "patron_impact"],
                                 [self.expected(patron)])

    def test_real_combat_damage_effects_callbacks_and_rng_are_unchanged(self):
        original_rng = random.getstate()
        try:
            results = []
            for patron in (None, "thor", "loki"):
                for with_events in (False, True):
                    random.seed(41)
                    enemy = Enemy("draugr", {}, 1)
                    enemy.hp = enemy.max_hp = 1000
                    stats = {"effect": ["crit", "stun", "armor_pierce"],
                             "crit_chance": .5, "stun_chance": .5,
                             "armor_pierce": .5}
                    shot = Projectile(enemy.x, enemy.y, enemy, (200, 150, 100),
                                      10, "recipe", "gridrvel", combat_stats=stats)
                    if patron is not None:
                        shot.patron_god = patron
                    damage, hit, splash = Mock(), Mock(), Mock()
                    events = []
                    shot.update(1, [enemy], damage, splash,
                                events if with_events else None, hit)
                    results.append((enemy.hp, enemy.alive, enemy.stun_timer,
                                    damage.call_args.args[0], hit.call_args.args[1:],
                                    splash.call_args_list, random.getstate()))
            self.assertTrue(all(result == results[0] for result in results))
        finally:
            random.setstate(original_rng)


if __name__ == "__main__":
    unittest.main()
