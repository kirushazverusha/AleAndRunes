"""Read-only checks for the Pygame -> Godot declarative migration. No dependencies."""
import ast
import json
from pathlib import Path
import re
import unittest

from port_pygame_data import ROOT, build_outputs, literals as source_literals, read_ref


def normalize(value):
    if isinstance(value, dict):
        return {key: normalize(item) for key, item in value.items()}
    if isinstance(value, (tuple, list)):
        return [normalize(item) for item in value]
    return value


def literals(ref, path):
    return normalize(source_literals(ref, path))


class GDScriptLiteral(ast.NodeTransformer):
    def visit_Name(self, node):
        return ast.Constant({"true": True, "false": False, "null": None}[node.id])

    def visit_Call(self, node):
        if isinstance(node.func, ast.Name) and node.func.id == "Color":
            color = ast.literal_eval(node.args[0]).lstrip("#")
            return ast.Tuple([ast.Constant(int(color[i:i + 2], 16)) for i in (0, 2, 4)], ast.Load())
        raise ValueError(ast.dump(node))


def constant(name):
    text = (ROOT / "autoload/GameData.gd").read_text(encoding="utf-8")
    match = re.search(rf"^const {name}\s*:?=\s*([\s\S]*?)(?=\n(?:const |var |func |static func )|\Z)", text, re.M)
    return normalize(ast.literal_eval(GDScriptLiteral().visit(ast.parse(match[1].strip(), mode="eval"))))


class PortDataTests(unittest.TestCase):
    def test_no_drift_in_generated_data_or_assets(self):
        for path, content in build_outputs("main").items():
            self.assertEqual((ROOT / path).read_bytes(), content, path)

    def test_runes_and_recipes_match_main(self):
        source = literals("main", "game/towers/towers_setup.py")
        for key in ("RUNES_CONFIG", "RECIPES"):
            self.assertEqual(constant(key), source[key])

    def test_waves_match_main(self):
        source = literals("main", "game/waves/waves_setup.py")
        self.assertEqual(constant("WAVE_CONFIG"), source["WAVE_CONFIG"])
        self.assertEqual(constant("ENDLESS_WAVE_SETTINGS"), source["ENDLESS_WAVE_SETTINGS"])
        for actual, expected in zip(constant("WAVE_STAGE_TEMPLATES"), source["WAVE_STAGE_TEMPLATES"], strict=True):
            self.assertEqual([actual["min"], actual["max"]], expected["range"])
            self.assertEqual(actual["themes"], [theme["weights"] for theme in expected["themes"]])
            self.assertEqual(actual["milestone_bosses"], expected["milestone_bosses"])

    def test_enemies_and_abilities_match_main(self):
        self.assertEqual(json.loads((ROOT / "data/enemies.json").read_text(encoding="utf-8")), json.loads(read_ref("main", "game/enemies/enemies.json")))
        source = literals("main", "game/enemies/enemy_abilities.py")
        self.assertEqual(constant("ABILITY_SETTINGS"), source["ABILITY_SETTINGS"])

    def test_progression_and_versus_prices_match_main(self):
        source = literals("main", "game/core/game_rules.py")
        for key in ("UPGRADES", "DIFFICULTY_MODES", "WAVE_SPAWN_INTERVALS"):
            self.assertEqual(constant(key), source[key])
        network = literals("main", "game/core/net_sync.py")
        self.assertEqual(constant("VERSUS_MONSTER_COSTS"), network["VERSUS_MONSTER_COSTS"])

    def test_patron_and_weather_match_main(self):
        source = literals("main", "game/progression/pantheon.py")
        self.assertEqual(constant("PATRON_GODS"), source["PATRON_GODS"])
        source["WEATHER_EVENTS"]["storm"]["lightning_interval"] /= 60
        self.assertEqual(constant("WEATHER_EVENTS"), source["WEATHER_EVENTS"])

    def test_scene_resources_exist(self):
        for path in ROOT.rglob("*.tscn"):
            for resource in re.findall(r'path="res://([^"\n]+)"', path.read_text(encoding="utf-8")):
                self.assertTrue((ROOT / resource).is_file(), f"{path}: {resource}")

    def test_autoloads_use_portable_paths_in_dependency_order(self):
        project = (ROOT / "project.godot").read_text(encoding="utf-8")
        section = project.split("[autoload]", 1)[1].split("[", 1)[0]
        expected = ["GameData", "SaveManager", "AudioManager", "MatchState", "NetworkManager"]
        self.assertEqual(re.findall(r'^(\w+)=', section, re.M), expected)
        self.assertNotIn("uid://", section)
        for path in re.findall(r'\*res://([^"]+)', section):
            self.assertTrue((ROOT / path).is_file(), path)


if __name__ == "__main__":
    unittest.main(verbosity=2)
