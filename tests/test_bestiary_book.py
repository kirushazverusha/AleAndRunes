import unittest
from types import SimpleNamespace
from unittest.mock import patch

import pygame

from game.core.config import MODE_BESTIARY, MODE_PLAYING, MODE_PREPARE, get_font
from game.core.input_router import _click_bestiary, handle_keydown
from game.core.state import GameState
from game.progression.save import make_empty_save
from ui import menu_screens as book


class BookTests(unittest.TestCase):
    def setUp(self):
        pygame.font.init()
        get_font.cache_clear()
        self.screen = pygame.Surface((1920, 1080))
        self.state = GameState(game_mode=MODE_BESTIARY)
        self.enterContext(patch("pygame.mouse.get_pos", return_value=(0, 0)))

    def click(self, rect, button=1):
        _click_bestiary(SimpleNamespace(button=button), *rect.center, self.state, {})

    def test_all_entries_reachable_and_render(self):
        data = make_empty_save()
        for button in book.get_bestiary_tab_buttons():
            self.click(button["rect"])
            tab = button["tab"]
            self.assertEqual(self.state.bestiary_tab, tab)
            end = book.get_bestiary_max_scroll(tab)
            reached = set()
            for scroll in [*range(0, end, 45), end]:
                for item in book.get_bestiary_grid_items(tab, scroll)[0]:
                    self.assertTrue(book.BOOK_LIST.contains(item["rect"]))
                    if item["rect"].h == book.BESTIARY_CELL_H:
                        reached.add(item["key"])
            entries = [e for _, group in book._build_bestiary_sections(tab) for e in group]
            self.assertEqual(reached, {e["key"] for e in entries})
            for entry in entries:
                book.draw_bestiary_screen(self.screen, tab, entry["key"], end, save_data=data)
                self.assertEqual(self.screen.get_clip(), self.screen.get_rect())

    def test_pin_and_escape(self):
        item = book.get_bestiary_grid_items("monsters")[0][2]
        self.click(item["rect"])
        self.assertEqual(self.state.bestiary_selected, item["key"])
        esc = SimpleNamespace(key=pygame.K_ESCAPE)
        handle_keydown(esc, self.state, {})
        self.assertIsNone(self.state.bestiary_selected)
        handle_keydown(esc, self.state, {})
        self.assertEqual(self.state.game_mode, MODE_PREPARE)

    def test_builder(self):
        self.state.bestiary_wave_builder = True
        item = book.get_bestiary_grid_items("monsters")[0][3]
        for button in (1, 1, 3):
            self.click(item["rect"], button)
        self.assertEqual(self.state.debug_custom_wave, [item["key"]])
        book.draw_bestiary_screen(self.screen, wave_builder=True, custom_wave=self.state.debug_custom_wave)
        self.click(book.get_wave_builder_buttons()[0]["rect"])
        self.assertEqual(self.state.debug_override_wave, [item["key"]])
        self.assertEqual(self.state.game_mode, MODE_PLAYING)
