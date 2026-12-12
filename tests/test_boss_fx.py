import random
import unittest
from unittest.mock import patch

import pygame

from game.core.config import FIELD_X, FIELD_Y, HEIGHT, WIDTH
from game.core.state import GameState
from game.enemies.enemy import Enemy
from game.waves.waves_setup import BOSS_TYPES
from ui.boss_fx import TITLES, boss_totals, draw_boss_bars, draw_boss_intro


class BossVisualTests(unittest.TestCase):
    def setUp(self):
        self.screen = pygame.Surface((WIDTH, HEIGHT))
        self.state = GameState(wave_in_progress=True)

    def test_group_only_live_bosses(self):
        self.assertEqual(set(TITLES), BOSS_TYPES)
        enemies = [Enemy(key, {}, 1) for key in (*TITLES, "hel", "troll")]
        enemies[0].hp = 1
        self.assertEqual(boss_totals(enemies)["hel"],
                         (1 + enemies[3].hp, 2 * enemies[3].max_hp, 2))
        draw_boss_bars(self.screen, enemies)
        for rect in ((0, 0, 295, 50), (690, 0, 355, 50), (1380, 0, 540, 50)):
            self.assertFalse(any(pygame.image.tobytes(self.screen.subsurface(rect), "RGB")))
        enemies[0].alive = False
        enemies[3].hp = 0
        self.assertNotIn("hel", boss_totals(enemies))

    def test_intro_lifetime_and_clip(self):
        region = pygame.Rect(FIELD_X, FIELD_Y, 370, 280)
        self.screen.set_clip(region)

        def frame(t):
            self.screen.fill("black")
            with patch("pygame.time.get_ticks", return_value=t):
                draw_boss_intro(self.screen, self.state, True)
            self.assertEqual(self.screen.get_clip(), region)
            return pygame.image.tobytes(self.screen.subsurface(region), "RGB")

        images = set()
        for key in TITLES:
            boss = Enemy(key, {}, 1)
            self.state.enemies = [boss]
            self.state.boss_intro = (key, 100)
            rng = random.getstate()
            images.add(frame(550))
            self.assertFalse(any(frame(1550)))
            boss.hp = 0
            self.assertFalse(any(frame(550)))
            self.assertEqual(random.getstate(), rng)
        self.assertEqual(len(images), 3)
        self.state.spawn_queue = ["hel"]
        self.state.spawn_timer = 10
        self.assertTrue(any(frame(2000)))
        self.state.spawn_timer = 60
        self.assertFalse(any(frame(2000)))
