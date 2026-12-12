import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

import pygame

from game.core.config import MODE_PREPARE, MODE_SHOP, get_font
from game.core.input_router import _click_shop, handle_keydown
from game.core.state import GameState
from game.progression import save
from game.progression.unlocks import UNLOCKABLE_MONSTERS
from ui.workshop import (draw_shop_screen, get_shop_upgrade_rects,
                         get_shop_monster_rects, get_shop_back_button)


class WorkshopTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.enterContext(patch.object(save, "SAVE_FILE", str(Path(folder.name)/"save.json")))
        self.data = save.make_empty_save()
        self.app = {"save_data": self.data, "sound": Mock()}
        self.state = GameState(game_mode=MODE_SHOP)
        self.rows = get_shop_upgrade_rects(len(self.state.shop_upgrades))

    def click(self, rect):
        _click_shop(SimpleNamespace(button=1), *rect.center, self.state, self.app)

    def test_purchase_and_maximum(self):
        self.data["silver"] = 80
        self.click(self.rows[0])
        self.assertEqual(self.data["silver"], 0)
        self.assertEqual(save.load_save()["upgrades"]["strong_tavern"], 1)
        self.assertEqual(self.state.shop_purchase[0], "strong_tavern")
        self.state.shop_purchase = None
        self.click(self.rows[1])
        self.data["silver"] = 10000
        self.data["upgrades"]["strong_tavern"] = 5
        self.click(self.rows[0])
        self.assertIsNone(self.state.shop_purchase)
        self.assertEqual(self.data["silver"], 10000)
        self.app["sound"].play.assert_called_once()

    def test_monsters_only_unlock_once(self):
        for key, rect in get_shop_monster_rects():
            self.data["silver"] = 2*UNLOCKABLE_MONSTERS[key]["price"]
            self.click(rect)
            self.assertEqual(self.state.shop_purchase[0], key)
            self.state.shop_purchase = None
            self.click(rect)
            self.assertIsNone(self.state.shop_purchase)
            self.assertEqual(self.data["silver"], UNLOCKABLE_MONSTERS[key]["price"])
            self.assertIn(key, save.load_save()["unlocked_monsters"])

    def test_layout_hover_and_exit(self):
        pygame.font.init()
        get_font.cache_clear()
        screen = pygame.Surface((1920, 1080))
        self.data["silver"] = 1000
        rects = self.rows + [r for _, r in get_shop_monster_rects()] + [get_shop_back_button()["rect"]]
        for i, rect in enumerate(rects):
            self.assertTrue(screen.get_rect().contains(rect))
            self.assertEqual(rect.collidelist(rects[:i]), -1)
            with patch("pygame.mouse.get_pos", return_value=rect.center):
                self.assertGreaterEqual(draw_shop_screen(screen, self.data, self.state.shop_upgrades,
                                                         save.get_upgrade_price), 0)
        self.click(rects[-1])
        self.assertEqual(self.state.game_mode, MODE_PREPARE)
        self.state.game_mode = MODE_SHOP
        handle_keydown(SimpleNamespace(key=pygame.K_ESCAPE), self.state, self.app)
        self.assertEqual(self.state.game_mode, MODE_PREPARE)
