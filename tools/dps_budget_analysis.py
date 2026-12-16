"""Static, additive nominal DPS resource relaxations; Python standard library only.

Run: D:/python/python.exe tools/dps_budget_analysis.py
No gameplay execution, save access, or global attainability claim. See output metadata.
"""
import argparse
import ast
from collections import Counter
from fractions import Fraction
from functools import lru_cache
import hashlib
import json
from pathlib import Path
import random
import re
import statistics

# Reuse the migration check's safe AST literal reader, without running its tests.
from check_port import constant as existing_constant

ROOT = Path(__file__).resolve().parents[1]


def constant(name):
    text = (ROOT / "autoload/GameData.gd").read_text(encoding="utf-8")
    typed = re.search(rf"^const {re.escape(name)}:\s*int\s*=\s*(\d+)\s*$", text, re.M)
    return ast.literal_eval(typed[1]) if typed else existing_constant(name)


def nominal(stats, mode):
    damage = Fraction(str(stats.get("damage", 0)))
    return damage if mode == "aura" else damage * Fraction(str(stats.get("attack_speed", 0)))


def requirements(recipe):
    return recipe.get("ingredients", [
        ["rune", name, recipe.get("rune_level", 1)] for name in recipe["rune_types"]
    ])


def solve(items, budget, slots):
    """Exact unbounded integer knapsack for the RELAXED item catalog only."""
    @lru_cache(None)
    def best(left, room):
        answer = (Fraction(0), ())
        if room:
            for key, cost, dps in items:
                if cost <= left:
                    value, build = best(left - cost, room - 1)
                    candidate = (value + dps, tuple(sorted(build + (key,))))
                    if candidate[0] > answer[0]:
                        answer = candidate
        return answer
    value, build = best(budget, slots)
    costs = {key: cost for key, cost, _ in items}
    return {"dps": float(value), "dps_exact": str(value),
            "build": dict(sorted(Counter(build).items())),
            "placements_charged": sum(costs[key] for key in build), "slots": len(build)}


def analyze(trials, seed):
    runes, recipes = constant("RUNES_CONFIG"), constant("RECIPES")
    chances = constant("WAVE_LEVEL_CHANCES")
    slots = constant("START_MAX_TOWERS")
    waves = constant("MAX_WAVES")
    catalog = {}
    for name, cfg in runes.items():
        for level, stats in cfg["levels"].items():
            catalog[f"rune:{name}:{level}"] = nominal(stats, cfg["attack_mode"])
    for key, cfg in recipes.items():
        catalog[f"recipe:{key}"] = nominal(cfg, cfg.get("attack_mode", "projectile"))

    @lru_cache(None)
    def leaves(key):
        if key.startswith("rune:"):
            _, name, level = key.split(":")
            return ((name, int(level)),)
        result = []
        for item in requirements(recipes[key.split(":", 1)[1]]):
            child = f"recipe:{item[1]}" if item[0] == "recipe" else f"rune:{item[1]}:{item[2]}"
            result.extend(leaves(child))
        return tuple(result)

    def distribution(wave):
        index = max(1, wave - 1)
        return next(e["chances"] for e in chances if e["min"] <= index <= e["max"])

    def cost(key, highest):
        return sum(2 ** max(0, level - highest) for _, level in leaves(key))

    # A deliberately simple typical-hand comparator, not an optimized build policy.
    rng = random.Random(seed)
    samples = [[] for _ in range(waves)]
    names = [name for name in runes if name not in constant("UNLOCKABLE_RUNES")]
    for _ in range(trials):
        field = []
        for wave in range(1, waves + 1):
            pool = names.copy()
            rng.shuffle(pool)
            hand_names = pool[:5]
            while len(hand_names) < 5:
                hand_names.append(rng.choice(names))
            pairs = distribution(wave)
            hand = [(name, rng.choices([p[0] for p in pairs], [p[1] for p in pairs])[0])
                    for name in hand_names]
            if len(field) < slots:
                field.append(max(hand, key=lambda x: catalog[f"rune:{x[0]}:{x[1]}"]))
            samples[wave - 1].append(float(sum(catalog[f"rune:{n}:{l}"] for n, l in field)))

    rows = []
    for wave in range(1, waves + 1):
        highest = max(level for level, weight in distribution(wave) if weight > 0)
        conservative = [(key, cost(key, 1), value) for key, value in catalog.items()]
        lucky = [(key, cost(key, highest), value) for key, value in catalog.items()]
        sample = sorted(samples[wave - 1])
        rows.append({"wave": wave, "placement_budget": wave,
                     "hand_generation_index": max(1, wave - 1),
                     "highest_direct_hand_level": highest,
                     "tier_I_type_oracle_relaxation": solve(conservative, wave, slots),
                     "lucky_retroactive_relaxation": solve(lucky, wave, slots),
                     "random_hand_greedy_no_merge_comparator": {
                         "mean": statistics.mean(sample), "median": statistics.median(sample),
                         "p10": sample[int((trials - 1) * .1)],
                         "p90": sample[int((trials - 1) * .9)]}})
    source_paths = ["autoload/GameData.gd", "scripts/battle/RuneManager.gd",
                    "scripts/battle/Battle.gd", "scripts/combat/Tower.gd",
                    "tools/check_port.py", "tools/dps_budget_analysis.py"]
    return {
        "schema_version": 1,
        "scope": "Unmodified base GameData; additive single-target nominal direct DPS, waves 1-40",
        "global_optimum_claim": False,
        "reproduce": f"D:/python/python.exe tools/dps_budget_analysis.py --trials {trials} --seed {seed}",
        "source_sha256": {p: hashlib.sha256((ROOT / p).read_bytes()).hexdigest() for p in source_paths},
        "formulas": {
            "projectile": "damage * attack_speed (one primary projectile target)",
            "aura": "damage per second to ONE enemy; aura_speed support has zero additive DPS",
            "tier_I_cost": "sum over recursive exact-level rune leaves of 2**(level-1)",
            "lucky_cost": "sum over recursive exact-level leaves of 2**max(0,level-highest_hand_level)",
            "knapsack": "F(b,s)=max(0, max_i[dps_i+F(b-cost_i,s-1)]); b=wave,s=16",
        },
        "assumptions_and_limitations": [
            "One placement before each wave including wave 1; at most 16 final towers; optional unused budget.",
            "Merges consume two identical rune types at identical levels and yield one next level, capped at V.",
            "Recipes require exact levels and multiplicities; ingredients override legacy rune_types/rune_level.",
            "Ragnarok requires Mjoelnir + Stonebreaker + ONE Uruz V + ONE Sovelo V; recursive recipe costs included.",
            "Highest direct hand tier uses completed-wave index: tier V first possible before wave 20, not 19.",
            "A V rune from only I leaves costs 16 placements, so merges can precede the V hand unlock.",
            "Both knapsacks optimize relaxed abstract final multisets independently each wave, not a continuous legal history.",
            "Tier-I model assumes desired rune types always available; it is neither guaranteed attainable nor a typical build.",
            "Lucky model grants current highest eligible hand tier retroactively to ALL placements, with oracle types. It is an upper bound only for the defined unbuffed additive objective, not an attainable maximum.",
            "Actual random hands and temporal unlock supplies, temporary crafting slots, spatial path/range restrictions, prerequisite survival, and account unlocks are relaxed.",
            "No crit, execute, poison, chain, splash, extra projectile targets, mark, armor/resistance, support speed auras, weather, patrons, cards, upgrades, or metaprogression. This is NOT a ceiling for buffed gameplay DPS.",
            "Single-target aura damage is included as configured damage/second, without poison; projectile_count deliberately does not multiply the objective.",
            "Relaxed catalogs include all account-locked runes and recipes. Comparator instead uses baseline unlocked runes, excluding GameData.UNLOCKABLE_RUNES (Turisaz); five-card hands include each base rune once, with independently rolled levels. Best additive rune is placed until 16 slots fill, then placement is skipped. No merges, crafting, selling or rerolls. It estimates only this weak policy, not typical optimal play.",
            "Comparator uses Python random with fixed seed; it is not Godot RNG replay and is not a combat simulation. Queue HP/cost and wave clearance are outside this artifact.",
        ],
        "comparator": {"trials": trials, "seed": seed, "all_account_unlocks": False,
                       "allowed_runes": names},
        "tower_catalog": [{"id": key, "nominal_dps": float(value), "nominal_dps_exact": str(value),
                           "recursive_exact_rune_leaves": [[n, l] for n, l in leaves(key)],
                           "tier_I_placement_cost": cost(key, 1)} for key, value in catalog.items()],
        "waves": rows,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / "docs/research/dps-ceiling.json")
    parser.add_argument("--trials", type=int, default=2000)
    parser.add_argument("--seed", type=int, default=20261215)
    args = parser.parse_args()
    if args.trials < 1:
        parser.error("--trials must be positive")
    result = analyze(args.trials, args.seed)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {len(result['waves'])} waves to {args.output}")


if __name__ == "__main__":
    main()
