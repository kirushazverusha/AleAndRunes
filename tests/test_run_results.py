import json
import random
import unittest
from unittest.mock import patch, Mock

import pygame

from game.core.config import MODE_LOSE, MODE_WIN, get_font
from game.core.input_router import handle_click
from game.core.net_sync import build_coop_snapshot, apply_coop_snapshot
from game.core.state import GameState
from ui import run_results as results


class ResultTests(unittest.TestCase):
    def setUp(self):
        pygame.font.init()
        get_font.cache_clear()
        self.screen = pygame.Surface((1920, 1080))
        self.enterContext(patch("pygame.mouse.get_pos", return_value=(0, 0)))

    def test_loss_counts_only_finished_waves_and_zero_reward(self):
        with patch.object(results, "_label", wraps=results._label) as label:
            results.draw_end_screen(self.screen, False, 1, 10, 0, 100, [], 0,
                                    reward=0, wave_in_progress=True)
            strings = [call.args[1] for call in label.call_args_list]
            self.assertIn("0 / 10", strings)
            self.assertIn("Серебро   +0", strings)
            self.assertIn("Урона не нанесено", strings)

    def test_client_receives_ranking_without_personal_reward(self):
        host = GameState(game_mode=MODE_WIN, run_silver=130, total_damage=800)
        host.damage_records[(2, 1)] = {"kind": "rune", "key": "Уруз", "waves": {1: {"total": 800}}}
        client = GameState()
        apply_coop_snapshot(client, json.loads(json.dumps(build_coop_snapshot(host))))
        self.assertIsNone(client.run_silver)
        self.assertEqual(client.remote_top_sources[0][:2], ["Уруз", 800])
        results.draw_end_screen(self.screen, True, 10, 10, 1, 100,
                                client.remote_top_sources, client.total_damage, client=True)

    def test_environment_and_end_buttons(self):
        before = random.getstate()
        for win in (True, False):
            results._scene(self.screen, win, 0)
            region = self.screen.subsurface((900, 0, 1020, 1080))
            initial = pygame.image.tobytes(region, "RGB")
            results._scene(self.screen, win, 1)
            self.assertNotEqual(initial, pygame.image.tobytes(region, "RGB"))
        self.assertEqual(before, random.getstate())
        restart = Mock()
        for btn in results.get_end_buttons():
            event = pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=btn["rect"].center)
            action = handle_click(event, GameState(game_mode=MODE_LOSE), {"restart_game": restart})
            if btn["action"] == "quit":
                self.assertEqual(action, "quit")
        restart.assert_called_once()
