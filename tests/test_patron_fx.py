import json
import random
import unittest

import pygame

from game.core.config import FIELD_X, FIELD_Y, HEIGHT, WIDTH
from game.core.net_sync import (apply_coop_snapshot, apply_versus_snapshot,
                                build_coop_snapshot, build_versus_snapshot)
from game.core.state import GameState
from game.progression.pantheon import PATRON_GODS
from ui.patron_fx import SIGNS, draw_patron, draw_patron_event


class PatronVisualTests(unittest.TestCase):
    def test_art_and_clip(self):
        self.assertEqual(set(SIGNS), set(PATRON_GODS) - {"none"})
        screen = pygame.Surface((WIDTH, HEIGHT))
        region = pygame.Rect(FIELD_X, FIELD_Y, 370, 280)
        screen.set_clip(region)
        rng = random.getstate()

        def frame(key, time):
            screen.fill("black")
            draw_patron(screen, key, time, 0)
            self.assertEqual(screen.get_clip(), region)
            return pygame.image.tobytes(screen.subsurface(region), "RGB")

        self.assertFalse(any(frame("none", 0)))
        self.assertEqual(len({frame(k, 2) for k in SIGNS}), 4)
        for key in SIGNS:
            first = frame(key, 1)
            self.assertNotEqual(first, frame(key, 3))
            self.assertEqual(first, frame(key, 1))
        self.assertEqual(rng, random.getstate())

    def test_snapshots_replace_effects_without_changing_local_selection(self):
        client = GameState(patron_god="odin")
        host = GameState(patron_god="freya")
        host.lightning_effects = [{"kind": "patron_impact", "patron": "freya",
                                    "timer": 40, "max_timer": 78, "amount": 2}]
        snap = json.loads(json.dumps(build_coop_snapshot(host)))
        for _ in range(2):
            apply_coop_snapshot(client, snap)
            self.assertEqual(client.remote_patron, "freya")
            self.assertEqual(client.patron_god, "odin")
            self.assertEqual(len(client.lightning_effects), 1)
            event = client.lightning_effects[0]
            self.assertEqual(event["amount"], 2)
            screen = pygame.Surface((WIDTH, HEIGHT))
            pygame.font.init()
            draw_patron_event(screen, event, True)
            self.assertTrue(any(pygame.image.tobytes(screen, "RGB")))
        del snap["patron_view"]
        apply_coop_snapshot(client, snap)
        self.assertEqual(client.remote_patron, "none")
        self.assertFalse(client.lightning_effects)

    def test_versus_isolated_fields(self):
        client = GameState()
        p1 = GameState(patron_god="loki", wave_in_progress=True)
        p2 = GameState(patron_god="thor", wave_in_progress=True)
        p1.lightning_effects = [
            {"kind": "patron_impact", "patron": "loki", "x": i, "y": 2, "timer": 10}
            for i in range(20)]
        apply_versus_snapshot(client, build_versus_snapshot(p1, p2))
        self.assertEqual(client.remote_patron, "thor")
        self.assertFalse(client.lightning_effects)
        effects = client.enemy_field_view["patron_effects"]
        self.assertEqual(len(effects), 16)
        self.assertEqual(effects[-1]["x"], 19)
        self.assertEqual(effects[-1]["patron"], "loki")
