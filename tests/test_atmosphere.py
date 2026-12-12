import random
import unittest

import pygame

from game.core.config import FIELD_X, FIELD_Y, FIELD_W, FIELD_H, WIDTH, HEIGHT
from game.progression.pantheon import WEATHER_EVENTS
from ui.atmosphere import draw_atmosphere
from ui.ui import draw_field_background, tavern_stage


class AtmosphereTests(unittest.TestCase):
    def test_tavern_damage_and_repair(self):
        health = [20, 16, 15, 11, 10, 6, 5, 1, 0, 5, 10, 15, 20]
        self.assertEqual([tavern_stage(h, 20) for h in health],
                         [0, 0, 1, 1, 2, 2, 3, 3, 4, 3, 2, 1, 0])
        self.assertEqual(tavern_stage(0, 0), 4)

    def test_tavern_layers_and_restart(self):
        corner = self.screen.subsurface((FIELD_X+1100, FIELD_Y+580, 360, 340))
        def render(stage):
            draw_field_background(self.screen, stage)
            return pygame.image.tobytes(corner, "RGB")

        stages = [render(i) for i in range(5)]
        self.assertEqual(len(set(stages)), 5)
        self.assertEqual(render(0), stages[0])

    def setUp(self):
        self.screen = pygame.Surface((WIDTH, HEIGHT))
        self.field = pygame.Rect(FIELD_X, FIELD_Y, FIELD_W, FIELD_H)

    def frame(self, t, weather=None, effects=(), illustrated=True):
        self.screen.fill("black")
        draw_atmosphere(self.screen, weather, effects, illustrated, t)
        return pygame.image.tobytes(self.screen, "RGB")

    def test_motion_is_repeatable_and_keeps_combat_rng(self):
        before = random.getstate()
        for weather in (None, *WEATHER_EVENTS):
            with self.subTest(weather=weather):
                initial = self.frame(1, weather)
                self.assertNotEqual(initial, self.frame(2, weather))
                self.assertEqual(initial, self.frame(1, weather))
        self.assertEqual(before, random.getstate())

    def test_respects_existing_clip_and_field(self):
        clip = pygame.Rect(0, 0, WIDTH // 2, HEIGHT)
        self.screen.set_clip(clip)
        draw_atmosphere(self.screen, "blizzard", [], True, 7)
        self.assertEqual(self.screen.get_clip(), clip)
        self.screen.set_clip(None)
        self.screen.fill("black", self.field.clip(clip))
        self.assertFalse(any(pygame.image.tobytes(self.screen, "RGB")))

    def test_no_ghost_windows_on_fallback_map(self):
        self.frame(3, illustrated=False)
        x, y = FIELD_X + 1352, FIELD_Y + 732
        dark = self.screen.get_at((x, y)).r
        self.frame(3)
        self.assertGreater(self.screen.get_at((x, y)).r, dark)

    def test_storm_light_is_bound_to_actual_strike(self):
        pos = self.field.center
        event = {"kind": "storm", "points": [(pos[0], FIELD_Y), pos], "timer": 14}
        self.frame(0, "storm")
        normal = self.screen.get_at(pos).b
        self.frame(0, "storm", [dict(event, kind="mjoelnir")])
        self.assertEqual(self.screen.get_at(pos).b, normal)
        self.frame(0, "storm", [event])
        self.assertGreater(self.screen.get_at(pos).b, normal)
        self.assertEqual(event["timer"], 14)
