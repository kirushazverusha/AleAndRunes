"""Bounded forward search over actual Godot hands and exact crafting resources.

Per-wave optima are resource plans, not proof of optimal spatial gameplay.
"""
import argparse
from collections import Counter
import json
from pathlib import Path
from check_port import constant


def run(width):
    runes, recipes = constant('RUNES_CONFIG'), constant('RECIPES')
    locked = constant('UNLOCKABLE_RECIPES')
    hands = json.loads(Path('docs/research/available-hands.json').read_text(encoding='utf-8'))['hands']
    stats = {}
    for name,cfg in runes.items():
        for level,s in cfg['levels'].items():
            stats[f'rune:{name}:{level}'] = (s,cfg.get('attack_mode','projectile'))
    for key,cfg in recipes.items(): stats['recipe:'+key]=(cfg,cfg.get('attack_mode','projectile'))
    nominal = {}
    crowd = {}
    for key,(s,mode) in stats.items():
        d=float(s.get('damage',0))*(1 if mode=='aura' else float(s.get('attack_speed',0)))
        nominal[key]=d
        crit=1+float(s.get('crit_chance',0))*(float(s.get('crit_mult',2))-1)
        effects=s.get('effects',s.get('effect',[]))
        if isinstance(effects,str): effects=[effects]
        if mode=='aura': crowd[key]=d*3
        else:
            targets=min(3,int(s.get('projectile_count',1)))
            chain=sum(float(s.get('chain_decay',.65))**i for i in range(1,min(2,int(s.get('chain_count',0)))+1)) if 'chain_lightning' in effects else 0
            splash=2*float(s.get('splash_factor',.5)) if 'splash' in effects else 0
            crowd[key]=d*crit*(targets+chain+splash)

    requirements=[]
    for key,recipe in recipes.items():
        req=recipe.get('ingredients',[['rune',r,recipe.get('rune_level',1)] for r in recipe['rune_types']])
        requirements.append(('recipe:'+key,Counter('recipe:'+x[1] if x[0]=='recipe' else f'rune:{x[1]}:{x[2]}' for x in req)))

    def closure(state):
        found={state}; pending=[state]
        while pending:
            s=pending.pop(); counts=Counter(s)
            moves=[]
            for key,n in counts.items():
                if key.startswith('rune:') and n>=2 and int(key.rsplit(':',1)[1])<5:
                    base,l=key.rsplit(':',1)
                    moves.append((base+':'+str(int(l)+1),Counter({key:2})))
            for key,req in requirements:
                if key=='recipe:ragnarok' and wave < 24: continue
                if key.split(':')[1] in locked and wave < 7: continue
                if all(counts[k]>=n for k,n in req.items()): moves.append((key,req))
            # Downgrades are available in the game and can satisfy exact recipes.
            for key,n in counts.items():
                if key.startswith('rune:') and int(key.rsplit(':',1)[1])>1:
                    base,l=key.rsplit(':',1)
                    moves.append((base+':'+str(int(l)-1),Counter({key:1})))
            for key,req in moves:
                c=counts.copy(); c.subtract(req); c[key]+=1
                new=tuple(sorted(c.elements()))
                if new not in found:
                    found.add(new); pending.append(new)
            # Bound expensive combinatorial closures; deterministic best resource states.
            if len(found)>2000:
                return sorted(found,key=lambda x:(sum(crowd[k] for k in x),x),reverse=True)[:500]
        return found

    records=[]
    for seed,sequence in hands.items():
        beam=[()]
        for wave,hand in enumerate(sequence,1):
            candidates=set()
            for state in beam:
                # Actions before placement can create temporary room at the cap.
                bases=closure(state) if len(state)>=16 else [state]
                for base in bases:
                    for rune in hand:
                        if len(base)<16:
                            starts=[tuple(sorted(base+(f'rune:{rune["type"]}:{rune["level"]}',)))]
                        else:
                            starts=[tuple(sorted(base[:i]+base[i+1:]+(f'rune:{rune["type"]}:{rune["level"]}',))) for i in range(len(base))]
                        for start in starts: candidates.update(closure(start))
            # Keep high DPS plus resource diversity needed for future composite recipes.
            ranking=lambda s:(sum(crowd[k] for k in s),sum(nominal[k] for k in s),s)
            ordered=sorted(candidates,key=ranking,reverse=True)
            beam=ordered[:max(1,width//2)]
            primary_order=sorted(candidates,key=lambda s:(sum(nominal[k] for k in s),s),reverse=True)
            for s in primary_order[:max(1,width//4)]:
                if s not in beam: beam.append(s)
            signatures=set()
            for s in ordered:
                sig=tuple((name,sum(2**(int(k.rsplit(':',1)[1])-1) for k in s if k.startswith('rune:'+name+':'))) for name in runes)
                if sig not in signatures:
                    signatures.add(sig)
                    if s not in beam: beam.append(s)
                if len(beam)>=width: break
            best=ordered[0]
            primary_best=primary_order[0]
            inventory=[{'recipe':k.split(':')[1]} if k.startswith('recipe:') else {'type':k.split(':')[1],'level':int(k.split(':')[2])} for k in best]
            records.append(dict(seed=int(seed),wave=wave,inventory=inventory,counts=dict(Counter(best)),
                tower_count=len(best),nominal_dps=sum(nominal[k] for k in best),
                crowd3_dps=sum(crowd[k] for k in best),searched_states=len(candidates),
                max_primary_dps=sum(nominal[k] for k in primary_best),primary_counts=dict(Counter(primary_best)),
                primary_inventory=[{'recipe':k.split(':')[1]} if k.startswith('recipe:') else {'type':k.split(':')[1],'level':int(k.split(':')[2])} for k in primary_best],
                available_max_counts_seen={key:max(s.count(key) for s in candidates) for key in sorted({k for s in candidates for k in s})}))
            print(f'OPT seed={seed} wave={wave} towers={len(best)} primary={records[-1]["nominal_dps"]:.2f} crowd3={records[-1]["crowd3_dps"]:.2f}',flush=True)
    return dict(rows=records,beam_width=width,global_optimum_claim=False,
        objective='Nominal expected direct DPS against 3 packed targets, including multishot, critical expectation, chain and two splash neighbors; excludes poison, support auras, range and defensive utility.',
        assumptions=['Actual five-card Godot hands; one placement per wave; at most 16 towers before/after placement.',
            'Exact recipe multiplicities, merges and downgrades; no gifts, meta upgrades, patrons or reroll.',
            'Base profile; Skadi unlocks after completing wave 6, available before wave 7. Best states at different waves may have different past choices.',
            'Beam and closure caps approximate the optimum; no legal spatial-history or global combat maximum claim.'])


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--width',type=int,default=80)
    args=parser.parse_args()
    result=run(args.width)
    Path('docs/research/available-towers.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
