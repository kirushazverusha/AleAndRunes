import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch

import pygame

from game.core.config import MODE_PAUSE, MODE_PLAYING, MODE_PREPARE, MODE_SETTINGS
from game.core.game_rules import RESOLUTIONS
from game.core.input_router import handle_click, handle_keydown
from game.core.state import GameState
from ui import menu_screens as menus, ui


class MenuPanelTests(unittest.TestCase):
    def setUp(self):
        self.state = GameState(game_mode=MODE_SETTINGS)
        self.settings = {"fullscreen": False, "resolution": len(RESOLUTIONS)-1}
        self.app = {"sound": Mock(), "save_data": {"settings": self.settings},
                    "get_resolution_labels": lambda: [r[0] for r in RESOLUTIONS],
                    "apply_display_mode": Mock()}
        self.saved = self.enterContext(patch("game.progression.save.save_game"))
        self.res, self.full, self.back = [b["rect"] for b in menus.get_settings_buttons()]

    def click(self, rect):
        handle_click(SimpleNamespace(button=1, pos=rect.center), self.state, self.app)

    def escape(self):
        handle_keydown(SimpleNamespace(key=pygame.K_ESCAPE), self.state, self.app)

    def test_return_to_origin(self):
        self.click(self.back)
        self.assertEqual(self.state.game_mode, MODE_PREPARE)
        self.state.game_mode = MODE_PAUSE
        self.click(ui.get_menu_buttons()[2]["rect"])
        self.assertEqual(self.state.game_mode, MODE_SETTINGS)
        self.click(self.res)
        self.escape()
        self.assertFalse(self.state.resolution_open)
        self.assertEqual(self.state.game_mode, MODE_SETTINGS)
        self.escape()
        self.assertEqual(self.state.game_mode, MODE_PAUSE)
        self.click(ui.get_menu_buttons()[0]["rect"])
        self.assertEqual(self.state.game_mode, MODE_PLAYING)

    def test_dropdown_selection_and_close(self):
        self.click(self.res)
        items = menus.get_resolution_items(self.app["get_resolution_labels"](), self.state.resolution_scroll)
        self.assertEqual(len(items), menus.DROPDOWN_VISIBLE)
        self.assertEqual(items[-1]["idx"], len(RESOLUTIONS)-1)
        self.click(self.res)
        self.assertFalse(self.state.resolution_open)
        self.click(self.res)
        self.click(items[1]["rect"])
        self.app["apply_display_mode"].assert_called_once_with(False, items[1]["idx"])
        self.click(self.full)
        self.app["apply_display_mode"].assert_called_with(True, items[1]["idx"])

    def test_volume_extremes_and_escape(self):
        for slider in menus.get_settings_sliders():
            key = slider["action"]
            r = slider["rect"]
            for x, expected in ((r.left, 0), (r.centerx, .5), (r.right, 1)):
                handle_click(SimpleNamespace(button=1, pos=(x, r.centery)), self.state, self.app)
                self.assertEqual(self.settings[key+"_volume"], expected)
        self.escape()
        self.assertIsNone(self.state.volume_drag)
        self.saved.assert_called_once()
