"""Exercise the real controller and renderer with SDL's headless drivers."""
import ast
import os
from pathlib import Path
import unittest
from unittest.mock import patch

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
