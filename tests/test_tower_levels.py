import unittest
from unittest.mock import patch

import pygame

from game.media import sprites_loader as sprites
from game.towers.towers_setup import RUNES_CONFIG


class TowerLevelTests(unittest.TestCase):
    def test_artwork_is_distinct_and_fits_slot(self):
        for size in ((40, 40), (52, 52), (74, 83)):
            images = set()
            for name, cfg in RUNES_CONFIG.items():
                for level in cfg["levels"]:
                    with self.subTest(rune=name, level=level, size=size):
                        sprite = sprites.get_tower_sprite(name, size, level)
                        self.assertIs(sprite, sprites.get_tower_sprite(cfg["kind"], size, level))
                        self.assertLessEqual(sprite.get_width(), size[0])
                        self.assertLessEqual(sprite.get_height(), size[1])
                        self.assertEqual(sprite.get_at((0, 0)).a, 0)
                        self.assertGreater(sprite.get_bounding_rect().height, size[1] // 2)
                        images.add(pygame.image.tobytes(sprite, "RGBA"))
            self.assertEqual(len(images), 30)

    def test_frames_contain_one_complete_tower(self):
        for cfg in RUNES_CONFIG.values():
            for level in cfg["levels"]:
                frame = sprites._level_frame(cfg["kind"], level)
                boxes = pygame.mask.from_surface(frame, 85).get_bounding_rects()
                self.assertEqual(sum(r.w * r.h > 100 for r in boxes), 1)

    def test_missing_sheet_uses_legacy_art(self):
        with patch.object(sprites, "_cache", {}), patch.object(sprites, "_level_frame", return_value=None):
            for name in RUNES_CONFIG:
                self.assertIsNotNone(sprites.get_tower_sprite(name, (40, 40), 5))
