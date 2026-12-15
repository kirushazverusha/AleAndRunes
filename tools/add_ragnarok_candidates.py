"""Add explicit resource-feasible Ragnarok plans missed by bounded DPS search."""
from collections import Counter
import json
from pathlib import Path
from check_port import constant


def main():
    runes,recipes=constant('RUNES_CONFIG'),constant('RECIPES')
    hands=json.loads(Path('docs/research/available-hands.json').read_text(encoding='utf-8'))['hands']
    path=Path('docs/research/available-towers.json')
    data=json.loads(path.read_text(encoding='utf-8'))
    by={(r['seed'],r['wave']):r for r in data['rows']}
    def key(item):
        return 'recipe:'+item['recipe'] if 'recipe' in item else f'rune:{item["type"]}:{item["level"]}'
    def score(item,crowd=False):
        s=recipes[item['recipe']] if 'recipe' in item else runes[item['type']]['levels'][item['level']]
        mode=s.get('attack_mode','projectile') if 'recipe' in item else runes[item['type']]['attack_mode']
        d=float(s.get('damage',0))*(1 if mode=='aura' else float(s.get('attack_speed',0)))
        if not crowd:return d
        if mode=='aura':return d*3
        eff=s.get('effects',s.get('effect',[]))
        if isinstance(eff,str):eff=[eff]
        chain=sum(float(s.get('chain_decay',.65))**i for i in range(1,min(2,int(s.get('chain_count',0)))+1)) if 'chain_lightning' in eff else 0
        splash=2*float(s.get('splash_factor',.5)) if 'splash' in eff else 0
        return d*(1+float(s.get('crit_chance',0))*(float(s.get('crit_mult',2))-1))*(min(3,int(s.get('projectile_count',1)))+chain+splash)
    improved=0
    for seed,sequence in hands.items():
        for copies in [1,2,3]:
            goals=(3*copies,16*copies,3*copies,16*copies)
            if sum(max(2**(r['level']-1) for r in h if r['type'] in ['Уруз','Совело']) for h in sequence)<38*copies:continue
            states={(0,0,0,0):()}
            for wave,hand in enumerate(sequence,1):
                following={s:p+(None,) for s,p in states.items()}
                for s,p in states.items():
                    for rune in hand:
                        if rune['type'] not in ['Уруз','Совело']:continue
                        i=0 if rune['type']=='Уруз' else 2
                        for j,amount in [(i,1),(i+1,2**(rune['level']-1))]:
                            if s[j]>=goals[j]:continue
                            t=list(s);t[j]=min(goals[j],t[j]+amount);t=tuple(t)
                            if t not in following:following[t]=p+((j,rune['level']),)
                states=following
                if goals not in states:continue
                # Design scenario requested by the user; this is not a game rule.
                if wave < 24:continue
                witness=states[goals]
                row=by[int(seed),wave]
                for crowd in [False,True]:
                    inv=[{'recipe':'ragnarok'} for _ in range(copies)]
                    weights={'Уруз':0,'Совело':0}
                    for h,action in zip(sequence[:wave],witness):
                        if action is None:
                            inv.append(max(h,key=lambda r:score(r,crowd)).copy())
                        elif action[0]%2:
                            weights['Уруз' if action[0]<2 else 'Совело']+=2**(action[1]-1)
                    for name,weight in weights.items():
                        remainder=weight-16*copies
                        assert remainder>=0
                        for level in range(1,6):
                            if remainder & (1<<(level-1)):inv.append({'type':name,'level':level})
                    # Delete weakest surplus runes if snapshot exceeds final cap.
                    while len(inv)>16:
                        idx=min((i for i,r in enumerate(inv) if 'recipe' not in r),key=lambda i:score(inv[i],crowd))
                        inv.pop(idx)
                    value=sum(score(r,crowd) for r in inv)
                    field='crowd3_dps' if crowd else 'max_primary_dps'
                    if value>row[field]+1e-8:
                        row[field]=value
                        row['inventory' if crowd else 'primary_inventory']=inv
                        row['counts' if crowd else 'primary_counts']=dict(Counter(key(r) for r in inv))
                        if crowd:
                            row['nominal_dps']=sum(score(r) for r in inv)
                            row['tower_count']=len(inv)
                        row['ragnarok_resource_witness']=witness
                        improved+=1
    data['explicit_ragnarok_candidates']=True
    data['ragnarok_design_min_wave']=24
    path.write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf-8')
    print('Improved',improved,'wave/objective records')


if __name__=='__main__':main()
