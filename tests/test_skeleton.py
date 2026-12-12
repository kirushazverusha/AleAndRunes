"""Shield counterplay, wave integration and actual skeleton animation assets."""
import unittest

import pygame

from game.core.config import ENEMY_TYPES
from game.core.net_sync import RemoteEnemy, build_coop_snapshot
from game.core.state import GameState
from game.enemies.enemy import Enemy
from game.enemies.enemy_abilities import get_ability_description
from game.media.sprites_loader import get_enemy_sprite, get_sprite, _aligned_enemy_sheet
from game.progression.unlocks import is_monster_unlocked
from game.waves.wave_manager import build_wave_queue
from ui.menu_screens import _build_bestiary_sections, _format_bestiary_details


class SkeletonTests(unittest.TestCase):
    def test_shield_damage_and_counterplay(self):
        cases = [
            ("physical", "projectile", 0, 6),
            ("physical", "projectile", 0.5, 8),
            ("physical", "projectile", 1, 10),
            ("physical", "projectile", 2, 10),
            ("physical", "projectile", -1, 6),
            ("magic", "projectile", 0, 10),
            ("hybrid", "projectile", 0, 8),
            ("physical", "splash", 0, 10),
            ("physical", "aura", 0, 10),
            ("physical", "direct", 0, 10),
            ("poison", "poison", 0, 10),
        ]
        for school, delivery, pierce, expected in cases:
            with self.subTest(school=school, delivery=delivery, pierce=pierce):
                enemy = Enemy("skeleton", {}, 1)
                dealt = enemy.take_damage(10, school, delivery, pierce)
                self.assertAlmostEqual(dealt, expected)
                self.assertAlmostEqual(enemy.max_hp - enemy.hp, dealt)

    def test_scaling_movement_effects_and_death(self):
        enemy = Enemy("skeleton", {}, 3)
        self.assertEqual(enemy.max_hp, round(45 * 1.1 ** 2))
        initial = (enemy.x, enemy.y)
        for _ in range(40):
            enemy.update(1, {}, [enemy])
        self.assertNotEqual(initial, (enemy.x, enemy.y))
        self.assertEqual(enemy.animation_state, "walk")
        enemy.apply_stun(5)
        stopped = (enemy.x, enemy.y)
        enemy.update(1, {}, [enemy])
        self.assertEqual(stopped, (enemy.x, enemy.y))
        enemy.take_damage(10000, "magic")
        self.assertFalse(enemy.alive)
        self.assertEqual(enemy.animation_state, "death")
        for _ in range(24):
            self.assertTrue(enemy.update(1, {}, [enemy]))
        self.assertEqual(enemy.animation_frame, 3)
        self.assertFalse(enemy.update(1, {}, [enemy]))

    def test_hit_reaction_frames_are_not_overwritten_by_walking(self):
        enemy = Enemy("skeleton", {}, 1)
        enemy.walk_timer = 24
        enemy.take_damage(1, "magic")
        for expected_frame in (0, 1, 2, 3, 3):
            enemy.update(1, {}, [enemy])
            self.assertEqual(enemy.animation_state, "hit")
            self.assertEqual(enemy.animation_frame, expected_frame)
        enemy.update(1, {}, [enemy])
        self.assertEqual(enemy.animation_state, "walk")

    def test_introduction_and_unlock(self):
        self.assertNotIn("skeleton", build_wave_queue(1))
        self.assertNotIn("skeleton", build_wave_queue(2))
        for wave, count in ((3, 5), (6, 8), (9, 13)):
            queue = build_wave_queue(wave)
            self.assertEqual(len(queue), count)
            self.assertEqual(queue.count("skeleton"), 2)
        self.assertTrue(is_monster_unlocked({}, "skeleton"))
        self.assertEqual(set(build_wave_queue(41, allowed_monsters={"skeleton"})), {"skeleton"})

    def test_bestiary_explains_shield(self):
        entries = [item for _, items in _build_bestiary_sections("monsters") for item in items]
        item = next(item for item in entries if item["key"] == "skeleton")
        details = " ".join(_format_bestiary_details(item))
        self.assertIn("щит", details.lower())
        self.assertIn("40%", get_ability_description("wooden_shield", ENEMY_TYPES["skeleton"]))

    def test_coop_snapshot_keeps_identity_and_animation(self):
        state = GameState()
        enemy = Enemy("skeleton", {}, 3)
        enemy.animation_state, enemy.animation_frame, enemy.facing = "walk", 2, 1
        state.enemies = [enemy]
        remote = RemoteEnemy(build_coop_snapshot(state)["enemies"][0])
        self.assertEqual(remote.type_key, "skeleton")
        self.assertEqual(remote.abilities, {"wooden_shield"})
        self.assertEqual((remote.animation_state, remote.animation_frame, remote.facing), ("walk", 2, 1))

    def test_all_atlas_frames_are_visible_distinct_and_flip_correctly(self):
        sheet = get_sprite("skeleton-sheet.png")
        self.assertIsNotNone(sheet)
        aligned = _aligned_enemy_sheet(sheet, 4)
        self.assertEqual(aligned.get_width() % 4, 0)
        self.assertEqual(aligned.get_height() % 4, 0)
        self.assertEqual(sheet.get_at((0, 0)).a, 0)
        for animation in ("idle", "walk", "hit", "death"):
            frames = []
            for frame in range(4):
                right = get_enemy_sprite("skeleton", (98, 98), animation, frame, 1)
                left = get_enemy_sprite("skeleton", (98, 98), animation, frame, -1)
                self.assertTrue(right.get_bounding_rect().width)
                self.assertEqual(pygame.image.tobytes(left, "RGBA"),
                                 pygame.image.tobytes(pygame.transform.flip(right, True, False), "RGBA"))
                frames.append(pygame.image.tobytes(right, "RGBA"))
            self.assertGreater(len(set(frames)), 1, animation)
        self.assertIs(get_enemy_sprite("Скелет-щитоносец", (98, 98)),
                      get_enemy_sprite("skeleton", (98, 98)))


if __name__ == "__main__":
    unittest.main()
