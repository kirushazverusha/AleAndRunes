import random
import unittest

import pygame

from game.core.config import CELL, FIELD_X, FIELD_Y, SPAWN_X, SPAWN_Y
from game.enemies.enemy import Enemy
from game.media.sprites_loader import WALK_ROWS, get_enemy_sprite
from ui.enemy_fx import ANIMATED, draw_creature
from ui.field_renderer import _ground_shadow


class EnemyFXTests(unittest.TestCase):
    def test_isolated_scope(self):
        self.assertTrue({"small_rat", "big_rat"}.isdisjoint(ANIMATED))

    def test_walk_cycles_and_facing(self):
        for key in WALK_ROWS:
            frames = set()
            feet = []
            for frame in range(4):
                left = get_enemy_sprite(key, (96, 96), "walk", frame, -1)
                right = get_enemy_sprite(key, (96, 96), "walk", frame, 1)
                bounds = left.get_bounding_rect(min_alpha=96)
                self.assertGreater(bounds.width, 30, key)
                feet.append(bounds.bottom)
                frames.add(pygame.image.tobytes(left, "RGBA"))
                self.assertNotEqual(pygame.image.tobytes(left, "RGBA"),
                                    pygame.image.tobytes(right, "RGBA"))
            self.assertEqual(len(frames), 4, key)
            self.assertLessEqual(max(feet)-min(feet), 2, key)

    def test_all_phases_leave_simulation_and_sprite_intact(self):
        screen = pygame.Surface((900, 600))
        for key in ANIMATED:
            e = Enemy(key, {})
            e.stun_timer = e.poison_timer = e.slow_timer = 5
            e.x = FIELD_X + SPAWN_X*CELL + CELL//2
            e.y = FIELD_Y + SPAWN_Y*CELL + CELL//2
            for action in ("idle", "walk", "hit", "death"):
                for frame in range(4):
                    e.animation_state, e.animation_frame = action, frame
                    e.death_timer = 24-6*frame if action == "death" else 0
                    sprite = get_enemy_sprite(key, (110, 110), action, frame)
                    original = pygame.image.tobytes(sprite, "RGBA")
                    state = vars(e).copy()
                    rng = random.getstate()
                    pose = draw_creature(screen, e, sprite, 110, 1200, _ground_shadow)
                    self.assertEqual(pose is None, action == "death")
                    self.assertEqual(state, vars(e))
                    self.assertEqual(random.getstate(), rng)
                    self.assertEqual(original, pygame.image.tobytes(sprite, "RGBA"))
