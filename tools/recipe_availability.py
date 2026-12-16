"""Per-recipe resource feasibility across actual hands; no combat simulation.

Each recipe is planned separately, so its counts cannot be added to other rows.
Temporary board storage and spatial arrangement are relaxed.
"""
from collections import Counter
import json
from pathlib import Path
from check_port import constant


def leaves(key, recipes):
    recipe=recipes[key]
    result=[]
    for r in recipe.get('ingredients',[['rune',x,recipe.get('rune_level',1)] for x in recipe['rune_types']]):
        result.extend(leaves(r[1],recipes) if r[0]=='recipe' else [(r[1],r[2])])
    return result


def standard(sequence, required):
    names=sorted({n for n,l in required})
    levels={n:next(l for name,l in required if name==n) for n in names}
    count=Counter(n for n,l in required)
    unit={n:2**(levels[n]-1) for n in names}
    cap=tuple((25//len(required))*count[n]*unit[n] for n in names)
    states={tuple(0 for n in names)}
    answers=[]
    for hand in sequence:
        options={r['type']:min(2**(r['level']-1),unit[r['type']]) for r in hand if r['type'] in unit}
        following=set(states)
        for state in states:
            for i,n in enumerate(names):
                if n in options:
                    s=list(state);s[i]=min(cap[i],s[i]+options[n]);following.add(tuple(s))
        states=following
        answers.append(max(min(s[i]//(count[n]*unit[n]) for i,n in enumerate(names)) for s in states))
    return answers


def ragnarok(sequence):
    answers=[0]*len(sequence)
    # Each candidate k reserves 3*k I leaves and 16*k I-equivalent for V,
    # independently for Uruz and Sovelo; a placement goes to only one reserve.
    for k in range(1,4):
        goals=(3*k,16*k,3*k,16*k)
        max_total=sum(max(2**(r['level']-1) for r in hand if r['type'] in ['Уруз','Совело']) for hand in sequence)
        if max_total < 38*k: continue
        states={(0,0,0,0)}
        for w,hand in enumerate(sequence,1):
            opts=[(0 if r['type']=='Уруз' else 2,2**(r['level']-1)) for r in hand if r['type'] in ['Уруз','Совело']]
            following=set(states)
            for s in states:
                for i,weight in opts:
                    for j,amount in [(i,1),(i+1,weight)]:
                        if s[j]<goals[j]:
                            t=list(s);t[j]=min(goals[j],t[j]+amount);following.add(tuple(t))
            states=following
            if goals in states: answers[w-1]=k
    return answers


def main():
    recipes=constant('RECIPES')
    hands=json.loads(Path('docs/research/available-hands.json').read_text(encoding='utf-8'))['hands']
    records=[]
    for seed,sequence in hands.items():
        counts={key:(ragnarok(sequence) if key=='ragnarok' else standard(sequence,leaves(key,recipes))) for key in recipes}
        rune_counts={f'{name}:{level}':standard(sequence,[(name,level)]) for name in constant('RUNES_CONFIG') if name not in constant('UNLOCKABLE_RUNES') for level in range(1,6)}
        for w in range(1,len(sequence)+1):
            records.append(dict(seed=int(seed),wave=w,recipe_max_counts={key:(0 if key=='skadi_bow' and w<7 else values[w-1]) for key,values in counts.items()},
                rune_max_counts={key:min(16,values[w-1]) for key,values in rune_counts.items()}))
        print('AVAIL seed',seed,flush=True)
    Path('docs/research/recipe-availability.json').write_text(json.dumps(dict(rows=records,
        mode='per_recipe_resource_feasibility',simultaneously_additive=False,
        assumptions=['Actual hands, one rune chosen per wave, exact-level leaves with merges/downgrades.',
            'Each recipe planned independently; counts across recipes cannot be added.',
            'Temporary 16-slot storage, layout, survival, reroll and gifts excluded.',
            'Skadi available from wave7; Turisaz remains locked in exported hands.']),ensure_ascii=False,indent=2),encoding='utf-8')


if __name__=='__main__': main()
