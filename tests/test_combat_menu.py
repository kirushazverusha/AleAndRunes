import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch

import pygame

from game.core.config import HEIGHT, WIDTH, get_font
from game.core.input_router import MODE_CARD_SELECT, handle_click
from game.core.state import GameState
from game.progression.cards_logic import CARDS_POOL
from ui import ui
from ui.combat_menu import GIFTS, gift_icon


class CombatMenuTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pygame.font.init()
        get_font.cache_clear()
        if not pygame.display.get_surface():
            pygame.display.set_mode((1, 1), pygame.HIDDEN)
        ui.init_ui()

    def test_art_for_every_gift(self):
        self.assertCountEqual(GIFTS, [c[0] for c in CARDS_POOL])
        icons = {pygame.image.tobytes(gift_icon(name), "RGBA") for name in GIFTS}
        self.assertEqual(len(icons), len(GIFTS))

    def test_client_click_matches_hover(self):
        screen = pygame.Surface((WIDTH, HEIGHT))
        state = GameState(game_mode=MODE_CARD_SELECT, mp_enabled=True, mp_role="client",
                          active_cards=CARDS_POOL[:3])
        net = Mock()
        for i in range(3):
            rect = ui.get_card_rect(i)
            self.assertTrue(screen.get_rect().contains(rect))
            with patch("pygame.mouse.get_pos", return_value=rect.center):
                self.assertEqual(ui.draw_cards(screen, state.active_cards), i)
            handle_click(SimpleNamespace(button=1, pos=rect.center), state, {"net": net})
            net.send.assert_called_once_with({"type": "cmd", "action": "pick_card", "index": i})
            net.reset_mock()
            handle_click(SimpleNamespace(button=1, pos=rect.midright), state, {"net": net})
            net.send.assert_not_called()

    def test_hand_fits_above_reroll(self):
        for count in range(5, 13):
            slots = [ui.get_hand_rect(i, count) for i in range(count)]
            for upper, lower in zip(slots, slots[1:] + [ui.get_reroll_button_rect()]):
                self.assertLessEqual(upper.bottom, lower.top)
