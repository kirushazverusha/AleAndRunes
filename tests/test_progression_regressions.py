import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch

from game.core.input_router import _click_playing
from game.core.config import STATS_X, STATS_Y, STATS_H
from game.core.state import GameState
from game.progression.cards_logic import apply_damage_boost, apply_speed_boost
from game.progression.meta import reward_after_run
from game.core.game_rules import SILVER_PER_WAVE, SILVER_LOSE_BONUS


class ProgressionRegressionTests(unittest.TestCase):
    def test_damage_and_speed_cards_are_cumulative_and_capped(self):
        state = GameState()
        state.rune_stats = {"test": {1: {"damage": 100.0, "attack_speed": 1.0}}}
        state.recipe_stats = {"recipe": {"damage": 100.0, "attack_speed": 1.0}}

        for _ in range(6):
            apply_damage_boost(state, 5)
            apply_speed_boost(state, 6)

        self.assertAlmostEqual(state.rune_stats["test"][1]["damage"], 130.0)
        self.assertAlmostEqual(state.recipe_stats["recipe"]["damage"], 130.0)
        self.assertAlmostEqual(state.rune_stats["test"][1]["attack_speed"], 1.30)
        self.assertAlmostEqual(state.recipe_stats["recipe"]["attack_speed"], 1.30)
        self.assertEqual(state.card_bonuses["damage_percent"], 30)
        self.assertEqual(state.card_bonuses["speed_percent"], 30)

    def test_reward_excludes_wave_still_in_progress(self):
        state = GameState()
        state.wave_number = 5
        state.wave_in_progress = True
        save = {
            "silver": 0,
            "stats": {"total_wins": 0, "total_losses": 0,
                      "total_waves_passed": 0, "total_damage": 0},
            "upgrades": {},
        }
        with patch("game.progression.meta.save_game"):
            reward_after_run(state, save, won=False)
        self.assertEqual(save["stats"]["total_waves_passed"], 4)
        self.assertEqual(save["silver"], 4 * SILVER_PER_WAVE + SILVER_LOSE_BONUS)

    def test_deleting_one_of_two_towers_keeps_completed_placement(self):
        state = GameState()
        state.tower_placed = True
        state.info_panel_open = True
        state.info_cell = (1, 1)
        state.placed_runes = {
            (1, 1): {"type": "tower", "rune": "Уруз", "level": 1},
            (2, 1): {"type": "tower", "rune": "Иса", "level": 1},
        }
        with patch("game.core.input_router.ui.get_info_buttons", return_value=[{"rect": Mock(collidepoint=lambda pos: True), "action": "delete"}]):
            _click_playing(SimpleNamespace(button=1), STATS_X, STATS_Y + STATS_H + 1,
                           state, {"sound": Mock()})
        self.assertTrue(state.tower_placed)
        self.assertIn((2, 1), state.placed_runes)

    def test_deleting_last_tower_clears_placement_requirement(self):
        state = GameState()
        state.tower_placed = True
        state.info_panel_open = True
        state.info_cell = (1, 1)
        state.placed_runes = {(1, 1): {"type": "tower", "rune": "Уруз", "level": 1}}
        with patch("game.core.input_router.ui.get_info_buttons", return_value=[{"rect": Mock(collidepoint=lambda pos: True), "action": "delete"}]):
            _click_playing(SimpleNamespace(button=1), STATS_X, STATS_Y + STATS_H + 1,
                           state, {"sound": Mock()})
        self.assertFalse(state.tower_placed)


if __name__ == "__main__":
    unittest.main()
