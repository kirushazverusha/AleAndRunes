"""Merge disjoint seed shards and reject incomplete/duplicate experimental cells."""
import argparse
import hashlib
import json
from pathlib import Path


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('inputs', nargs='+', type=Path)
    parser.add_argument('--output', type=Path, default=Path('docs/research/budget-results-all.json'))
    parser.add_argument('--last', type=int, default=40)
    args = parser.parse_args()
    rows = {}
    failures = []
    plan_hashes = set()
    for path in args.inputs:
        data = json.loads(path.read_text(encoding='utf-8-sig'))
        failures.extend(data['failures'])
        if data.get('plan_sha256'): plan_hashes.add(data['plan_sha256'])
        for r in data['rows']:
            key = (r['seed'], r['strategy'], r['wave'], r['multiplier'])
            if key in rows and rows[key] != r:
                raise ValueError(f'Conflicting duplicate {key}')
            rows[key] = r
    seeds = sorted({k[0] for k in rows})
    strategies = sorted({k[1] for k in rows})
    expected = {(seed, strategy, w, m) for seed in seeds for strategy in strategies for w in range(1,args.last+1) for m in [.5,.75,1,1.25,1.5]}
    if set(rows) != expected or failures:
        raise ValueError(f'Incomplete experiment: missing {len(expected-set(rows))}, failures {failures[:10]}')
    # Paired inputs must have exactly the same inventory and pre-battle DPS.
    for seed in seeds:
        for strategy in strategies:
            for wave in range(1,args.last+1):
                sample=[rows[seed,strategy,wave,m] for m in [.5,.75,1,1.25,1.5]]
                assert all(r['inventory']==sample[0]['inventory'] and r['nominal_dps']==sample[0]['nominal_dps'] for r in sample)
    if plan_hashes:
        assert len(plan_hashes)==1, 'Different availability plans used across shards'
        assert next(iter(plan_hashes))==hashlib.sha256(Path('docs/research/available-towers.json').read_bytes()).hexdigest()
        assert all(not any(x.get('recipe')=='ragnarok' for x in r['inventory']) for r in rows.values() if r['wave']<24)
    sources = ['autoload/GameData.gd','scripts/battle/RuneManager.gd','scripts/battle/WaveBuilder.gd',
        'scripts/combat/Enemy.gd','scripts/combat/Tower.gd','scripts/combat/Projectile.gd',
        'tests/godot/BudgetResearch.gd','tests/godot/BudgetResearchBattle.gd']
    result=dict(mode='independent_wave_inventory_snapshot',seeds=seeds,strategies=strategies,plan_sha256=next(iter(plan_hashes)) if plan_hashes else None,
        rows=[rows[k] for k in sorted(rows)],failures=failures,
        sources_sha256={s:hashlib.sha256(Path(s).read_bytes()).hexdigest() for s in sources})
    args.output.write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
    print(f'Merged and verified {len(rows)} trials, {len(seeds)} seeds, {len(strategies)} strategies; 0 failures')


if __name__=='__main__':
    main()
