"""Boss introductions are inferred locally; repeated snapshots keep their timer."""
import copy
import json
import unittest
from unittest.mock import patch

from game.core.net_sync import (
    apply_coop_snapshot, apply_versus_snapshot, build_coop_snapshot,
    build_versus_snapshot, _serialize_field_view,
)
from game.core.state import GameState
from game.waves.waves_setup import BOSS_TYPES


class BossSyncTests(unittest.TestCase):
    def setUp(self):
        self.state = GameState()
        self.boss, self.other = sorted(BOSS_TYPES)[:2]

    def enemy(self, type_key=None, alive=True, hp=100):
        return {"t": type_key or self.boss, "x": 120, "y": 180,
                "hp": hp, "mhp": 100, "al": alive}

    def snapshot(self, own=(), other=(), wave=True):
        snap = build_coop_snapshot(GameState())
        snap["wave_in_progress"] = wave
        snap["enemies"] = list(own)
        if other is not None:
            snap["enemy_view"] = _serialize_field_view(GameState())
            snap["enemy_view"]["enemies"] = list(other)
        return json.loads(json.dumps(snap))

    def apply(self, own=(), other=(), tick=100, versus=False, wave=True):
        snap = self.snapshot(own, other, wave)
        with patch("game.core.net_sync.pygame.time.get_ticks", return_value=tick):
            if versus:
                apply_versus_snapshot(self.state, snap)
            else:
                apply_coop_snapshot(self.state, snap)
        return snap

    def test_every_boss_type_is_detected_in_both_apply_paths(self):
        for versus in (False, True):
            for key in sorted(BOSS_TYPES):
                with self.subTest(versus=versus, key=key):
                    self.state = GameState()
                    self.apply([self.enemy(key)], versus=versus)
                    self.assertEqual(self.state.boss_intro, (key, 100))

    def test_repeated_snapshot_and_enemy_movement_keep_original_intro(self):
        for versus in (False, True):
            with self.subTest(versus=versus):
                self.state = GameState()
                snap = self.apply([self.enemy()], versus=versus)
                intro = self.state.boss_intro
                apply = apply_versus_snapshot if versus else apply_coop_snapshot
                with patch("game.core.net_sync.pygame.time.get_ticks", return_value=2000) as ticks:
                    for _ in range(3):
                        apply(self.state, snap)
                    snap["enemies"][0].update(x=200, hp=50)
                    apply(self.state, snap)
                    ticks.assert_not_called()
                self.assertIs(self.state.boss_intro, intro)

    def test_growth_restarts_and_decrease_preserves_timer_for_each_field(self):
        for versus in (False, True):
            for enemy_field in ((False, True) if versus else (False,)):
                with self.subTest(versus=versus, enemy_field=enemy_field):
                    self.state = GameState()
                    def apply_count(count, tick):
                        bosses = [self.enemy() for _ in range(count)]
                        self.apply(() if enemy_field else bosses,
                                   bosses if enemy_field else (), tick, versus)
                        return (self.state.enemy_field_view["boss_intro"] if enemy_field
                                else self.state.boss_intro)
                    self.assertEqual(apply_count(1, 100), (self.boss, 100))
                    self.assertEqual(apply_count(2, 200), (self.boss, 200))
                    self.assertEqual(apply_count(2, 300), (self.boss, 200))
                    self.assertEqual(apply_count(1, 400), (self.boss, 200))
                    self.assertIsNone(apply_count(0, 500))
                    self.assertEqual(apply_count(1, 600), (self.boss, 600))

    def test_counts_are_per_type_even_if_total_count_does_not_increase(self):
        self.apply([self.enemy(), self.enemy()], tick=100)
        self.apply([self.enemy(), self.enemy(self.other)], tick=200)
        self.assertEqual(self.state.boss_intro, (self.other, 200))
        self.apply([self.enemy()], tick=300)
        self.assertIsNone(self.state.boss_intro)  # The introduced type disappeared.
        self.apply([self.enemy()], tick=400)
        self.assertIsNone(self.state.boss_intro)  # A surviving type is not a new spawn.

    def test_dead_zero_hp_and_non_boss_enemies_do_not_start_intro(self):
        enemies = [self.enemy(alive=False), self.enemy(hp=0),
                   self.enemy(hp=-1), self.enemy("draugr")]
        for versus in (False, True):
            self.state = GameState()
            self.apply(enemies, enemies, versus=versus)
            self.assertIsNone(self.state.boss_intro)
            if versus:
                self.assertIsNone(self.state.enemy_field_view["boss_intro"])

    def test_missing_alive_flag_uses_existing_legacy_default(self):
        boss = self.enemy()
        del boss["al"]
        self.apply([boss], [boss], versus=True)
        self.assertEqual(self.state.boss_intro, (self.boss, 100))
        self.assertEqual(self.state.enemy_field_view["boss_intro"], (self.boss, 100))
        self.apply([boss], [boss], tick=200, versus=True)
        self.assertEqual(self.state.boss_intro, (self.boss, 100))
        self.assertEqual(self.state.enemy_field_view["boss_intro"], (self.boss, 100))

    def test_death_animation_clears_intro_and_live_reappearance_restarts(self):
        self.apply([self.enemy()], [self.enemy(self.other)], versus=True)
        for dead in (self.enemy(alive=False), self.enemy(hp=0)):
            self.apply([dead], [dict(dead, t=self.other)], tick=200, versus=True)
            self.assertIsNone(self.state.boss_intro)
            self.assertIsNone(self.state.enemy_field_view["boss_intro"])
        self.apply([self.enemy()], [self.enemy(self.other)], tick=300, versus=True)
        self.assertEqual(self.state.boss_intro, (self.boss, 300))
        self.assertEqual(self.state.enemy_field_view["boss_intro"], (self.other, 300))

    def test_own_and_opponent_intro_remain_independent_across_view_switch(self):
        self.apply([self.enemy()], (), versus=True)
        self.state.mp_view_enemy_field = True
        self.apply([self.enemy()], [self.enemy(self.other)], tick=200, versus=True)
        foreign_intro = self.state.enemy_field_view["boss_intro"]
        self.assertEqual(self.state.boss_intro, (self.boss, 100))
        self.assertEqual(foreign_intro, (self.other, 200))
        self.state.mp_view_enemy_field = False
        self.apply([self.enemy(), self.enemy()], [self.enemy(self.other)], tick=300, versus=True)
        self.assertEqual(self.state.boss_intro, (self.boss, 300))
        self.assertIs(self.state.enemy_field_view["boss_intro"], foreign_intro)
        self.apply((), [self.enemy(self.other)], tick=400, versus=True)
        self.assertIsNone(self.state.boss_intro)
        self.assertIs(self.state.enemy_field_view["boss_intro"], foreign_intro)

    def test_hidden_or_finished_enemy_field_clears_its_intro(self):
        for wave, other in ((True, None), (False, [self.enemy(self.other)])):
            with self.subTest(wave=wave):
                self.state = GameState()
                self.apply([self.enemy()], [self.enemy(self.other)], versus=True)
                self.state.mp_view_enemy_field = True
                self.apply([self.enemy()], other, tick=200, versus=True, wave=wave)
                self.assertIsNone(self.state.enemy_field_view)
                self.assertFalse(self.state.mp_view_enemy_field)
                self.assertEqual(self.state.boss_intro, (self.boss, 100))
                self.apply([self.enemy()], [self.enemy(self.other)], tick=300, versus=True)
                self.assertEqual(self.state.enemy_field_view["boss_intro"], (self.other, 300))

    def test_simultaneous_types_use_snapshot_order_and_repeat_keeps_choice(self):
        bosses = [self.enemy(self.other), self.enemy()]
        self.apply(bosses, bosses, versus=True)
        self.assertEqual(self.state.boss_intro, (self.other, 100))
        self.assertEqual(self.state.enemy_field_view["boss_intro"], (self.other, 100))
        self.apply(list(reversed(bosses)), list(reversed(bosses)), tick=200, versus=True)
        self.assertEqual(self.state.boss_intro, (self.other, 100))
        self.assertEqual(self.state.enemy_field_view["boss_intro"], (self.other, 100))

    def test_same_count_replacement_is_not_reported_as_new_spawn(self):
        self.apply([self.enemy()], [self.enemy()], versus=True)
        replacement = dict(self.enemy(), x=800, hp=100)
        self.apply([replacement], [replacement], tick=200, versus=True)
        self.assertEqual(self.state.boss_intro, (self.boss, 100))
        self.assertEqual(self.state.enemy_field_view["boss_intro"], (self.boss, 100))

    def test_local_intro_is_not_added_to_wire_or_incoming_snapshot(self):
        snap = self.snapshot([self.enemy()], [self.enemy(self.other)])
        before = copy.deepcopy(snap)
        with patch("game.core.net_sync.pygame.time.get_ticks", return_value=123):
            apply_versus_snapshot(self.state, snap)
        self.assertEqual(snap, before)
        own = build_coop_snapshot(self.state)
        opponent = _serialize_field_view(self.state)
        versus = build_versus_snapshot(GameState(), self.state)
        for snapshot in (own, opponent, versus, versus["enemy_view"]):
            self.assertNotIn("boss_intro", snapshot)
            self.assertTrue(all("boss_intro" not in enemy for enemy in snapshot["enemies"]))


if __name__ == "__main__":
    unittest.main()
