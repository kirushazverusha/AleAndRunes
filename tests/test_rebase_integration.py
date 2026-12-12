"""Exercise the real controller and renderer with SDL's headless drivers."""
import ast
import os
from pathlib import Path
import unittest
from unittest.mock import patch, Mock

import pygame

ROOT = Path(__file__).resolve().parents[1]


class RebaseIntegrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.environment = patch.dict(os.environ, SDL_VIDEODRIVER="dummy", SDL_AUDIODRIVER="dummy")
        cls.environment.start()
        cls.mouse_position = pygame.mouse.get_pos
        tree = ast.parse((ROOT / "main.py").read_text(encoding="utf-8"))
        loop_index = next(i for i, node in enumerate(tree.body) if isinstance(node, ast.While))
        cls.scope = {"__name__": "integration_game", "__file__": str(ROOT / "main.py")}
        from game.progression import save
        with patch.object(save, "load_save", side_effect=save.make_empty_save), \
                patch("game.media.discord_rpc.DiscordRPC"):
            exec(compile(ast.Module(tree.body[:loop_index], []), "main.py", "exec"), cls.scope)
        frame = ast.For(target=ast.Name(id="_frame", ctx=ast.Store()),
                        iter=ast.Tuple(elts=[ast.Constant(0)], ctx=ast.Load()),
                        body=tree.body[loop_index].body, orelse=[])
        cls.frame_code = compile(ast.fix_missing_locations(ast.Module([frame], [])), "main.py", "exec")

    @classmethod
    def tearDownClass(cls):
        pygame.mouse.get_pos = cls.mouse_position
        pygame.quit()
        cls.environment.stop()

    def setUp(self):
        self.scope["state"] = self.scope["make_initial_state"]()
        self.state = self.scope["state"]

    def frame(self, events=()):
        with patch.object(pygame.event, "get", return_value=list(events)):
            exec(self.frame_code, self.scope)

    def stationary_enemy(self, kind="draugr", weather=None, distance=0):
        from game.enemies.enemy import Enemy
        from game.core.config import FIELD_X, FIELD_Y, CELL
        self.state.active_weather = weather
        enemy = Enemy(kind, {}, 1)
        enemy.hp = enemy.max_hp = 10000
        enemy.x = FIELD_X + 3 * CELL + CELL // 2 + distance
        enemy.y = FIELD_Y + 3 * CELL + CELL // 2
        enemy.update = Mock(return_value=True)
        self.state.enemies = [enemy]
        return enemy

    def test_fog_aura_damage_matches_health_and_statistics(self):
        self.state.placed_runes[(3, 3)] = {"type": "recipe_tower", "recipe": "fire_shield"}
        enemy = self.stationary_enemy(weather="dense_fog")
        expected = self.state.recipe_stats["fire_shield"]["damage"] * 1.3
        self.scope["update_logic"](60)
        self.assertAlmostEqual(10000 - enemy.hp, expected)
        self.assertAlmostEqual(self.state.total_damage, expected)
        self.assertAlmostEqual(self.state.damage_records[(3, 3)]["waves"][1]["total"], expected)

    def test_poison_ignores_armor_and_gets_fog_bonus(self):
        for weather, expected in ((None, 100), ("dense_fog", 130)):
            with self.subTest(weather=weather):
                self.setUp()
                enemy = self.stationary_enemy("troll", weather)
                enemy.get_poison_tick = Mock(return_value=100)
                self.scope["update_logic"](1)
                self.assertAlmostEqual(10000 - enemy.hp, expected)
                self.assertAlmostEqual(self.state.total_damage, expected)

    def test_weather_reduces_damage_and_support_aura_ranges(self):
        from game.core.combat_helpers import get_aura_bonus
        for weather, multiplier in (("blizzard", 0.85), ("dense_fog", 0.8)):
            with self.subTest(weather=weather):
                self.setUp()
                data = {"type": "recipe_tower", "recipe": "fire_shield"}
                self.state.placed_runes[(3, 3)] = data
                radius = self.state.recipe_stats["fire_shield"]["range"] * self.scope["CELL"]
                enemy = self.stationary_enemy(weather=weather, distance=radius * 0.9)
                self.scope["update_logic"](60)
                self.assertEqual(enemy.hp, 10000)
                self.assertAlmostEqual(self.scope["get_effective_tower_stats"](self.state, data)["range"],
                                       radius / self.scope["CELL"] * multiplier)
                algiz = "Альгиз"
                self.state.rune_stats[algiz][1]["range"] = 2.2
                self.state.placed_runes = {(3, 3): {"type": "tower", "rune": algiz, "level": 1},
                                          (5, 3): data}
                self.assertEqual(get_aura_bonus(self.state, (5, 3), self.state.placed_runes), 0)

    def test_berserker_boost_applies_to_aura_damage(self):
        self.state.placed_runes[(3, 3)] = {"type": "recipe_tower", "recipe": "fire_shield"}
        self.state.desperation_damage_bonus = 0.4
        self.state.tavern_hp = self.state.max_tavern_hp / 2
        enemy = self.stationary_enemy()
        self.scope["update_logic"](60)
        self.assertAlmostEqual(10000 - enemy.hp, self.state.recipe_stats["fire_shield"]["damage"] * 1.2)

    def test_recipe_tooltip_and_preview_use_modified_stats(self):
        from game.progression.cards_logic import apply_damage_boost, apply_range_boost
        ui = self.scope["ui"]
        apply_damage_boost(self.state, 20)
        apply_range_boost(self.state, 0.25)
        data = {"type": "recipe_tower", "recipe": "ragnarok"}
        stats = self.scope["get_effective_tower_stats"](self.state, data)
        with patch.object(ui, "font_small", wraps=ui.font_small) as font:
            ui.draw_tower_tooltip(self.scope["screen"], data, self.state.rune_stats, 500, 500, stats)
            texts = [call.args[0] for call in font.render.call_args_list]
            self.assertIn("Урон: 504", texts)
            self.assertIn("Радиус: 3.85", texts)
        with patch.object(pygame.draw, "circle", wraps=pygame.draw.circle) as circle:
            ui.draw_range_preview(self.scope["screen"], (3, 3), data, self.state.rune_stats, stats)
            self.assertEqual(circle.call_args_list[0].args[3], int(3.85 * self.scope["CELL"]))

    def test_discord_status_is_updated_by_frame(self):
        self.scope["discord_rpc"].update.reset_mock()
        self.frame()
        self.scope["discord_rpc"].update.assert_called_once_with(self.state)

    def test_capped_damage_is_not_truncated_by_float_roundoff(self):
        from game.progression.cards_logic import apply_damage_boost
        data = {"type": "recipe_tower", "recipe": "ragnarok"}
        self.state.recipe_stats["ragnarok"]["damage"] = 1000
        for _ in range(6):
            apply_damage_boost(self.state, 5)
        self.assertEqual(self.scope["get_effective_tower_stats"](self.state, data)["damage"], 1300)

    def test_all_screens_and_recipe_details_render(self):
        from game.progression.cards_logic import show_cards
        for mode in ("MODE_PREPARE", "MODE_SHOP", "MODE_SETTINGS", "MODE_PLAYING",
                     "MODE_PAUSE", "MODE_WIN", "MODE_LOSE"):
            with self.subTest(mode=mode):
                self.state.game_mode = self.scope[mode]
                self.frame()
        self.state.game_mode = self.scope["MODE_BESTIARY"]
        for button in self.scope["menu_screens"].get_bestiary_tab_buttons():
            self.state.bestiary_tab = button["tab"]
            self.frame()
        show_cards(self.state)
        self.frame()
        self.state.game_mode = self.scope["MODE_RECIPES"]
        for key in self.scope["RECIPES"]:
            with self.subTest(recipe=key):
                self.state.recipe_book_selected = key
                self.frame()

    def test_recipe_selection_scrolling_and_keyboard_close(self):
        from game.core.input_router import handle_click, handle_keydown
        ui = self.scope["ui"]
        self.state.game_mode = self.scope["MODE_RECIPES"]
        center = ui.RECIPE_BOOK_LIST_RECT.move(0, ui.RECIPE_BOOK_ROW_H).topleft
        event = pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=(center[0] + 10, center[1] + 10))
        handle_click(event, self.state, self.scope["APP_CONTEXT"])
        self.assertEqual(self.state.recipe_book_selected, list(self.scope["RECIPES"])[1])
        with patch.object(pygame.mouse, "get_pos", return_value=ui.RECIPE_BOOK_LIST_RECT.center):
            self.frame([pygame.event.Event(pygame.MOUSEWHEEL, y=-100)])
        self.assertEqual(self.state.recipe_book_scroll, ui.get_recipe_book_scroll_max())
        handle_keydown(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_r), self.state, self.scope["APP_CONTEXT"])
        self.assertEqual(self.state.game_mode, self.scope["MODE_PLAYING"])

    def test_skeleton_projectile_damage_statistics_and_render(self):
        from game.enemies.enemy import Enemy
        from game.core.config import FIELD_X, FIELD_Y, CELL
        self.state.game_mode = self.scope["MODE_PLAYING"]
        self.state.wave_number = 3
        self.state.wave_in_progress = True
        self.state.placed_runes[(3, 3)] = {"type": "tower", "rune": "Уруз", "level": 1}
        self.state.tower_cooldowns[(3, 3)] = 9999
        enemy = Enemy("skeleton", {}, 3)
        enemy.x, enemy.y = FIELD_X + CELL * 3, FIELD_Y + CELL * 3
        self.state.enemies = [enemy]
        initial_hp = enemy.hp
        self.state.projectiles = [self.scope["Projectile"](
            enemy.x, enemy.y, enemy, (255, 255, 255), 10, "rune", "Уруз",
            source_cell=(3, 3), combat_stats={})]
        self.scope["update_logic"](1)
        self.assertAlmostEqual(initial_hp - enemy.hp, 6)
        self.assertAlmostEqual(self.state.total_damage, 6)
        self.assertAlmostEqual(self.state.damage_records[(3, 3)]["waves"][3]["total"], 6)
        self.frame()
        self.state.game_mode = self.scope["MODE_BESTIARY"]
        self.state.bestiary_tab = "monsters"
        self.state.bestiary_selected = "skeleton"
        self.frame()

    def test_all_waves_and_tower_combat(self):
        from game.core.config import ENEMY_TYPES, FIELD_X, FIELD_Y, CELL
        from game.enemies.enemy import Enemy
        from game.towers.tower_effects import process_aura_tick
        from game.waves.wave_manager import build_wave_queue
        for wave in range(1, 42):
            queue = build_wave_queue(wave)
            self.assertTrue(queue, wave)
            self.assertTrue(set(queue) <= set(ENEMY_TYPES), wave)
        self.assertEqual(build_wave_queue(1), ["small_rat"] * 6)
        self.scope["start_new_run"]()
        self.state = self.scope["state"]
        self.state.tower_placed = True
        self.scope["start_wave"]()
        self.assertEqual(self.state.enemies_to_spawn, 6)
        self.frame()
        for source_type, registry in (("recipe", self.state.recipe_stats), ("rune", self.state.rune_stats)):
            for key, levels in registry.items():
                entries = [levels] if source_type == "recipe" else levels.values()
                for stats in entries:
                    with self.subTest(kind=source_type, key=key, stats=stats):
                        enemy = Enemy("wolf", {}, 1)
                        enemy.x, enemy.y = FIELD_X + CELL * 2, FIELD_Y + CELL * 2
                        enemy.hp = enemy.max_hp = 100000
                        self.state.enemies = [enemy]
                        if stats.get("attack_mode") == "aura" or (
                                source_type == "rune" and self.scope["RUNE_COMBAT_PROPS"][key]["attack_mode"] == "aura"):
                            process_aura_tick(enemy.x, enemy.y, source_type, key, (2, 2), stats,
                                              [enemy], lambda *args: None, 1)
                        else:
                            projectile = self.scope["Projectile"](enemy.x, enemy.y, enemy, (255, 255, 255),
                                                                  10, source_type, key, combat_stats=stats)
                            self.state.projectiles = [projectile]
                            self.scope["update_logic"](1)
                            self.assertFalse(projectile.alive)
        self.assertGreater(self.state.total_damage, 0)


if __name__ == "__main__":
    unittest.main()
