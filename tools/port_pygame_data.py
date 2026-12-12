"""Copy declarative balance and assets from a Git revision, without executing Python.

Run with D:/python/python.exe tools/port_pygame_data.py --ref main.
The Godot runtime has no Python dependency. Use --check to detect source drift.
"""
import argparse
import ast
import json
from pathlib import Path
import re
import subprocess

ROOT = Path(__file__).resolve().parents[1]


def read_ref(ref, path):
    return subprocess.check_output(["git", "show", f"{ref}:{path}"], cwd=ROOT)


def literals(ref, path):
    result = {}
    for node in ast.parse(read_ref(ref, path).decode("utf-8-sig")).body:
        if isinstance(node, ast.Assign):
            try:
                value = ast.literal_eval(node.value)
            except (ValueError, TypeError):
                continue
            for target in node.targets:
                if isinstance(target, ast.Name):
                    result[target.id] = value
    return result


def gd(value, key="", depth=0):
    if key == "color" and isinstance(value, (tuple, list)):
        return 'Color("#%02x%02x%02x")' % tuple(value[:3])
    if isinstance(value, dict):
        rows = ["\t" * (depth + 1) + gd(k) + ": " + gd(v, str(k), depth + 1)
                for k, v in value.items()]
        return "{\n" + ",\n".join(rows) + "\n" + "\t" * depth + "}"
    if isinstance(value, (tuple, list)):
        return "[" + ", ".join(gd(v, depth=depth) for v in value) + "]"
    return json.dumps(value, ensure_ascii=False)


def build_outputs(ref):
    rules = literals(ref, "game/core/game_rules.py")
    towers = literals(ref, "game/towers/towers_setup.py")
    waves = literals(ref, "game/waves/waves_setup.py")
    pantheon = literals(ref, "game/progression/pantheon.py")
    abilities = literals(ref, "game/enemies/enemy_abilities.py")
    network = literals(ref, "game/core/net_sync.py")
    constants = {k: rules[k] for k in ("UPGRADES", "DIFFICULTY_MODES", "RESOLUTIONS", "WAVE_SPAWN_INTERVALS")}
    constants.update({k: towers[k] for k in ("RUNES_CONFIG", "RECIPES")})
    constants.update({k: pantheon[k] for k in ("PATRON_GODS", "WEATHER_EVENTS")})
    constants["WEATHER_EVENTS"]["storm"]["lightning_interval"] /= 60.0
    constants["WAVE_CONFIG"] = waves["WAVE_CONFIG"]
    constants["VERSUS_MONSTER_COSTS"] = network["VERSUS_MONSTER_COSTS"]
    constants["WAVE_STAGE_TEMPLATES"] = [
        {"min": st["range"][0], "max": st["range"][1],
         "base_count": st["base_count"], "count_per_wave": st["count_per_wave"],
         "themes": [t["weights"] for t in st["themes"]],
         "milestone_bosses": st["milestone_bosses"]}
        for st in waves["WAVE_STAGE_TEMPLATES"]
    ]
    constants["ENDLESS_WAVE_SETTINGS"] = waves["ENDLESS_WAVE_SETTINGS"]
    constants["ABILITY_SETTINGS"] = abilities["ABILITY_SETTINGS"]
    target = ROOT / "autoload/GameData.gd"
    text = target.read_text(encoding="utf-8")
    for name, value in constants.items():
        declaration = f"const {name} := {gd(value)}\n"
        pattern = rf"^const {name}(?::[^=\n]+)?\s*:?=\s*[\s\S]*?(?=\n(?:const |var |func |static func )|\Z)"
        if re.search(pattern, text, re.M):
            text = re.sub(pattern, lambda _: declaration, text, flags=re.M)
        else:
            text += "\n" + declaration
    outputs = {"autoload/GameData.gd": text.encode("utf-8"),
               "data/enemies.json": read_ref(ref, "game/enemies/enemies.json")}
    paths = subprocess.check_output(["git", "ls-tree", "-r", "--name-only", ref, "assets"], cwd=ROOT).decode().splitlines()
    for path in paths:
        if path.endswith((".png", ".wav")):
            source = read_ref(ref, path)
            if not (ROOT / path).exists() or (ROOT / path).read_bytes() != source:
                outputs[path] = source
    return outputs


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ref", default="main")
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    changed = []
    for path, content in build_outputs(args.ref).items():
        target = ROOT / path
        if target.exists() and target.read_bytes() == content:
            continue
        changed.append(path)
        if not args.check:
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(content)
    print(("Drift: " if args.check else "Updated: ") + ", ".join(changed) if changed else "Pygame data and assets match.")
    return int(args.check and bool(changed))


if __name__ == "__main__":
    raise SystemExit(main())
