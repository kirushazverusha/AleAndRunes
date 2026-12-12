import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch

import pygame

from game.core.config import get_font
from game.core.input_router import _click_prepare
from game.core.state import GameState
from game.progression.pantheon import PATRON_GODS
from ui.tavern_menu import MenuTransition, draw_prepare_screen, get_prepare_buttons


class TavernMenuTests(unittest.TestCase):
    def setUp(self):
        # Соседние наборы тестов могут завершить модуль шрифтов Pygame.
        pygame.font.init()
        get_font.cache_clear()
        self.state = GameState()
        self.buttons = get_prepare_buttons()
        self.app = {"start_new_run": Mock(), "net": Mock(), "save_data": {}}

    def click(self, button, dx=0):
        rect = button["rect"]
        return _click_prepare(SimpleNamespace(button=1), rect.centerx+dx, rect.centery,
                              self.state, self.app)

    def test_controls(self):
        screen = pygame.Surface((1920, 1080))
        for i, button in enumerate(self.buttons):
            rect = button["rect"]
            self.assertTrue(screen.get_rect().contains(rect))
            self.assertFalse(any(rect.colliderect(b["rect"]) for b in self.buttons[:i]))
            with patch("pygame.mouse.get_pos", return_value=rect.center):
                self.assertEqual(draw_prepare_screen(screen, 43, "endless_ragnarok", 15), i)
        self.assertEqual({b["key"] for b in self.buttons if "key" in b}, set(PATRON_GODS))

    def test_selection_and_launch(self):
        for button in reversed(self.buttons):
            if "key" in button:
                self.click(button)
                self.assertEqual(self.state.patron_god, button["key"])
        mode = next(b for b in self.buttons if b["action"] == "difficulty")
        self.click(mode, -140)
        self.assertEqual(self.state.difficulty, "endless_ragnarok")
        self.click(mode, 140)
        self.assertEqual(self.state.difficulty, "normal")
        self.click(self.buttons[0])
        self.app["start_new_run"].assert_called_once()
        self.assertEqual(self.click(self.buttons[7]), "quit")

    def test_transition_releases_frame(self):
        screen = pygame.Surface((10, 10))
        fx = MenuTransition()
        fx.begin(screen, True, 0)
        fx.begin(screen, False, 100)
        screen.fill("white")
        fx.draw(screen, 200)
        self.assertTrue(0 < screen.get_at((0, 0)).r < 255)
        fx.draw(screen, 340)
        self.assertIsNone(fx.previous)
