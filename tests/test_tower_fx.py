import random
import unittest
from copy import deepcopy
from types import SimpleNamespace
from unittest.mock import Mock, patch

import pygame

from game.core.config import FIELD_X, FIELD_Y, CELL, WIDTH, HEIGHT
from game.core.input_router import _click_playing
from game.core.net_sync import apply_coop_snapshot, build_coop_snapshot, process_client_command
from game.core.state import GameState
from game.towers.towers_setup import RUNE_COLORS
from ui.tower_fx import draw_transitions, draw_magic


class TowerEffectsTests(unittest.TestCase):
    def setUp(self):
        self.state = GameState()
        self.app = {"sound": Mock()}
        self.screen = pygame.Surface((WIDTH, HEIGHT))
        self.cells = [(5, 4), (8, 4), (11, 4)]
        for cell in self.cells:
            self.state.placed_runes[cell] = dict(type="tower", rune="Совело", level=1)

    def test_only_confirmed_placement_is_animated(self):
        st = self.state
        st.hand_runes = [dict(type="Иса", level=1)]
        st.selected_rune_index = 0
        pos = FIELD_X + 3*CELL + 1, FIELD_Y + 4*CELL + 1
        _click_playing(SimpleNamespace(button=1), *pos, st, self.app)
        self.assertFalse(st.tower_effects)
        st.placed_runes[3, 4] = {"type": "wall"}
        st.tower_placed = False
        st.wave_number = 1
        _click_playing(SimpleNamespace(button=1), *pos, st, self.app)
        self.assertIn((3, 4), st.tower_effects)
        del st.placed_runes[3, 4]
        draw_transitions(self.screen, st, pygame.time.get_ticks())
        self.assertFalse(st.tower_effects)

    def test_recipe_sources_and_cleanup(self):
        target = self.cells[1]
        with patch("pygame.time.get_ticks", return_value=200):
            process_client_command(self.state, dict(action="craft_recipe", rkey="mjoelnir",
                                                     cell=target), self.app)
        self.assertEqual(set(self.state.tower_effects[target][2]), set(self.cells) - {target})
        before = deepcopy(self.state.placed_runes)
        for t in (200, 480, 710, 1299, 1300):
            draw_transitions(self.screen, self.state, t)
        self.assertFalse(self.state.tower_effects)
        self.assertEqual(self.state.placed_runes, before)

    def test_client_does_not_repeat_merge_or_animate_rejected_commands(self):
        client = GameState()
        apply_coop_snapshot(client, deepcopy(build_coop_snapshot(self.state)))
        self.assertFalse(client.tower_effects)
        process_client_command(self.state, dict(action="merge_field", cell=(1, 1)), self.app)
        self.assertFalse(self.state.tower_effects)
        target = self.cells[0]
        process_client_command(self.state, dict(action="merge_field", cell=target), self.app)
        snapshot = build_coop_snapshot(self.state)
        self.assertNotIn("tower_effects", snapshot)
        with patch("pygame.time.get_ticks", return_value=500):
            apply_coop_snapshot(client, snapshot)
        apply_coop_snapshot(client, snapshot)
        self.assertEqual(client.tower_effects[target][:3], (500, 800, (self.cells[1],)))

    def test_idle_animation_is_deterministic(self):
        before = random.getstate()
        for rune, color in RUNE_COLORS.items():
            images = []
            for now in (100, 800, 100):
                surface = pygame.Surface((128, 128))
                draw_magic(surface, pygame.Rect(30, 30, 60, 80), rune, color, 5, now)
                images.append(pygame.image.tobytes(surface, "RGB"))
            self.assertEqual(images[0], images[2])
            self.assertNotEqual(images[0], images[1])
        self.assertEqual(before, random.getstate())
