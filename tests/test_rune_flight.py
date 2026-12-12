"""Directional flight visuals, tier readability and the existing network schema."""
import json
import math
import random
import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch

import pygame

from game.core.net_sync import RemoteProjectile, build_coop_snapshot, _serialize_field_view
from game.core.state import GameState
from game.enemies.enemy import Enemy
from game.towers import projectiles
from game.towers.towers_setup import RUNES_CONFIG


RUNES = (("Эйваз", "eihwaz"), ("Совело", "sowilo"), ("Турисаз", "thurisaz"))


class RuneFlightTests(unittest.TestCase):
    def projectile(self, key, level=1, direction=(1, 0), source_type="rune"):
        target = SimpleNamespace(x=96 + direction[0] * 100,
                                 y=96 + direction[1] * 100)
        shot = projectiles.Projectile(96, 96, target, (120, 130, 140), 10,
                                      source_type, key, combat_stats={})
        shot.visual_level = level
        return shot

    def render(self, shot):
        surface = pygame.Surface((192, 192), pygame.SRCALPHA)
        shot.draw(surface, pygame.draw.circle)
        return surface

    def pixels(self, surface):
        return pygame.image.tobytes(surface, "RGBA")

    def test_all_five_levels_are_visible_distinct_and_local(self):
        for key, _ in RUNES:
            with self.subTest(key=key):
                frames = []
                bounds = []
                for level in range(1, 6):
                    frame = self.render(self.projectile(key, level))
                    bounds.append(frame.get_bounding_rect())
                    self.assertTrue(bounds[-1].width)
                    self.assertTrue(pygame.Rect(48, 48, 96, 96).contains(bounds[-1]))
                    frames.append(self.pixels(frame))
                self.assertEqual(len(set(frames)), 5)
                self.assertGreater(bounds[-1].width, bounds[0].width)

    def test_aliases_render_identically_and_silhouettes_differ(self):
        silhouettes = []
        for key, alias in RUNES:
            for level in range(1, 6):
                with self.subTest(key=key, level=level):
                    native = self.render(self.projectile(key, level))
                    latin = self.render(self.projectile(alias, level))
                    self.assertEqual(self.pixels(native), self.pixels(latin))
            silhouettes.append(pygame.mask.from_surface(native).to_surface().get_buffer().raw)
        self.assertEqual(len(set(silhouettes)), 3)

    def test_body_rotates_with_flight_in_cardinal_and_diagonal_directions(self):
        for key, _ in RUNES:
            for level in (1, 5):
                with patch.object(pygame.draw, "polygon", wraps=pygame.draw.polygon) as polygon:
                    self.render(self.projectile(key, level))
                    east = polygon.call_args_list[0].args[2]
                for dx, dy in ((0, 1), (-1, 0), (0, -1)):
                    with self.subTest(key=key, level=level, direction=(dx, dy)):
                        with patch.object(pygame.draw, "polygon", wraps=pygame.draw.polygon) as polygon:
                            self.render(self.projectile(key, level, (dx, dy)))
                        expected = [(96 + dx * (x - 96) - dy * (y - 96),
                                     96 + dy * (x - 96) + dx * (y - 96)) for x, y in east]
                        self.assertEqual(polygon.call_args_list[0].args[2], expected)
            # At tier one the integer local vertices also allow exact diagonal checks.
            with patch.object(pygame.draw, "polygon", wraps=pygame.draw.polygon) as polygon:
                self.render(self.projectile(key))
                east = polygon.call_args_list[0].args[2]
            for dx, dy in ((1, 1), (-1, 1), (-1, -1), (1, -1)):
                with patch.object(pygame.draw, "polygon", wraps=pygame.draw.polygon) as polygon:
                    self.render(self.projectile(key, direction=(dx, dy)))
                expected = [(round(96 + (dx * (x - 96) - dy * (y - 96)) / math.sqrt(2)),
                             round(96 + (dy * (x - 96) + dx * (y - 96)) / math.sqrt(2)))
                            for x, y in east]
                self.assertEqual(polygon.call_args_list[0].args[2], expected)

    def test_zero_distance_and_tier_bounds_are_safe(self):
        for key, _ in RUNES:
            for level in range(1, 6):
                self.assertEqual(self.pixels(self.render(self.projectile(key, level, (0, 0)))),
                                 self.pixels(self.render(self.projectile(key, level))))
            self.assertEqual(self.pixels(self.render(self.projectile(key, 0))),
                             self.pixels(self.render(self.projectile(key, 1))))
            self.assertEqual(self.pixels(self.render(self.projectile(key, 100))),
                             self.pixels(self.render(self.projectile(key, 5))))

    def test_bubbles_glow_and_stone_have_separate_materials(self):
        with patch.object(pygame.draw, "circle", wraps=pygame.draw.circle) as circle:
            self.render(self.projectile("Эйваз", 5))
            self.assertEqual(sum(call.args[-1] == 1 and len(call.args) == 5
                                 for call in circle.call_args_list), 6)
        sunlight = self.render(self.projectile("Совело"))
        halo = sunlight.get_at((96, 108))
        self.assertGreater(halo.a, 0)
        self.assertLess(halo.a, 60)
        self.assertGreater(halo.r, halo.b)
        stone = self.render(self.projectile("Турисаз"))
        self.assertGreater(stone.get_at((110, 96)).a, 0)  # Forward thorn.
        self.assertEqual(stone.get_at((96, 108)).a, 0)  # No magical halo.

    def test_draw_is_repeatable_and_does_not_mutate_state_or_rng(self):
        before_rng = random.getstate()
        for key, _ in RUNES:
            shot = self.projectile(key, 5)
            before_shot = dict(vars(shot))
            before_target = dict(vars(shot.target))
            first = self.pixels(self.render(shot))
            self.assertEqual(first, self.pixels(self.render(shot)))
            self.assertEqual(vars(shot), before_shot)
            self.assertEqual(vars(shot.target), before_target)
        self.assertEqual(random.getstate(), before_rng)

    def test_existing_coop_and_versus_projectiles_render_like_host(self):
        state = GameState()
        for key, _ in RUNES:
            for level in range(1, 6):
                shot = self.projectile(key, level, (-1, 1))
                state.projectiles = [shot]
                for snapshot in (build_coop_snapshot(state), _serialize_field_view(state)):
                    data = json.loads(json.dumps(snapshot["projectiles"][0]))
                    self.assertEqual(set(data), {"x", "y", "tx", "ty", "c", "st", "sk", "lv"})
                    remote = RemoteProjectile(data)
                    self.assertEqual(self.pixels(self.render(remote)), self.pixels(self.render(shot)))
                del data["lv"]
                self.assertEqual(self.pixels(self.render(RemoteProjectile(data))),
                                 self.pixels(self.render(self.projectile(key, 1, (-1, 1)))))

    def test_recipes_and_other_runes_keep_their_render_paths(self):
        with patch.object(projectiles, "_draw_rune_flight") as draw:
            for source, key in (("recipe", "jormungandr"), ("recipe", "mjoelnir"),
                                ("recipe", "gridrvel"), ("rune", "Уруз"), ("rune", "Иса")):
                self.render(self.projectile(key, source_type=source))
            draw.assert_not_called()

    def test_combat_results_match_with_and_without_flight_rendering(self):
        original_rng = random.getstate()
        try:
            for key, _ in RUNES:
                for level in range(1, 6):
                    for speed in (1, 2):
                        results = []
                        for render in (False, True):
                            random.seed(815)
                            enemy = Enemy("draugr", {}, 1)
                            enemy.x, enemy.y = 160, 96
                            enemy.hp = enemy.max_hp = 1000
                            stats = dict(RUNES_CONFIG[key]["levels"][level])
                            shot = projectiles.Projectile(96, 96, enemy, RUNES_CONFIG[key]["color"],
                                                          stats["damage"], "rune", key,
                                                          RUNES_CONFIG[key]["damage_school"],
                                                          combat_stats=stats)
                            shot.visual_level = level
                            damage, hit, splash = Mock(), Mock(), Mock()
                            events = []
                            for _ in range(20):
                                if render:
                                    self.render(shot)
                                if not shot.update(speed, [enemy], damage, splash, events, hit):
                                    break
                            self.assertFalse(shot.alive)
                            results.append((enemy.hp, enemy.poison_timer, enemy.stun_timer,
                                            shot.x, shot.y, damage.call_args.args[0],
                                            hit.call_args.args[1:], splash.call_args_list,
                                            events, random.getstate()))
                        with self.subTest(key=key, level=level, speed=speed):
                            self.assertEqual(results[0], results[1])
        finally:
            random.setstate(original_rng)


if __name__ == "__main__":
    unittest.main()
