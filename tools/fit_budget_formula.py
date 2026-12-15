"""Fit an exploratory, regularized win model and invert its load coefficient.

No numerical dependencies. Coefficients describe the supplied policies and layout.
"""
import argparse
import json
import math
import statistics as st
from pathlib import Path
from check_port import constant


def crowd3_metric(inventory):
    # Same explicit three-target objective as the resource search.
    if not hasattr(crowd3_metric,'catalog'):
        crowd3_metric.catalog=(constant('RUNES_CONFIG'),constant('RECIPES'))
    runes,recipes=crowd3_metric.catalog
    result=0.0
    for item in inventory:
        cfg=recipes[item['recipe']] if 'recipe' in item else runes[item['type']]
        s=cfg if 'recipe' in item else cfg['levels'][item['level']]
        mode=cfg.get('attack_mode','projectile')
        damage=float(s.get('damage',0))
        if mode=='aura':
            result+=damage*3
            continue
        effects=s.get('effects',s.get('effect',[]))
        if isinstance(effects,str):effects=[effects]
        chain=sum(float(s.get('chain_decay',.65))**i for i in range(1,min(2,int(s.get('chain_count',0)))+1)) if 'chain_lightning' in effects else 0
        splash=2*float(s.get('splash_factor',.5)) if 'splash' in effects else 0
        crit=1+float(s.get('crit_chance',0))*(float(s.get('crit_mult',2))-1)
        result+=damage*float(s.get('attack_speed',0))*crit*(min(3,int(s.get('projectile_count',1)))+chain+splash)
    return result


def sigmoid(x):
    return 1/(1+math.exp(-max(-35,min(35,x))))


def logit(p):
    return math.log(p/(1-p))


def solve_linear(matrix, rhs):
    n=len(rhs)
    a=[list(row)+[value] for row,value in zip(matrix,rhs)]
    for k in range(n):
        pivot=max(range(k,n),key=lambda j:abs(a[j][k]))
        a[k],a[pivot]=a[pivot],a[k]
        scale=a[k][k]
        if abs(scale)<1e-12:raise ValueError('Singular fit Hessian')
        a[k]=[x/scale for x in a[k]]
        for j in range(n):
            if j==k:continue
            factor=a[j][k]
            a[j]=[x-factor*y for x,y in zip(a[j],a[k])]
    return [row[-1] for row in a]


def fit(rows, references, iterations=40):
    # One intercept per wave; common elasticity for direct DPS and load.
    weights = [0.0]*42
    rate = (sum(r['passed'] for r in rows)+0.5)/(len(rows)+1)
    center = logit(rate)
    for i in range(40):
        weights[i] = center
    features=[([r['wave']-1,40,41],[1.0,math.log(max(r['nominal_dps'],.01)/references[r['wave']]),math.log(r['multiplier'])],int(r['passed'])) for r in rows]
    def loss(w):
        answer=sum(.25*(w[j]-center)**2 if j<40 else w[j]**2 for j in range(42))
        for indices,values,y in features:
            z=sum(w[i]*x for i,x in zip(indices,values))
            answer+=max(0,z)+math.log1p(math.exp(-abs(z)))-y*z
        return answer
    for _ in range(iterations):
        gradient=[.5*(weights[j]-center) if j<40 else 2*weights[j] for j in range(42)]
        hessian=[[0.0]*42 for j in range(42)]
        for j in range(42):hessian[j][j]=.5 if j<40 else 2.0
        for indices,values,y in features:
            p=sigmoid(sum(weights[i]*x for i,x in zip(indices,values)))
            for i,x in zip(indices,values):
                gradient[i]+=(p-y)*x
                for j,v in zip(indices,values):hessian[i][j]+=p*(1-p)*x*v
        if max(map(abs,gradient))<1e-8:break
        step=solve_linear(hessian,gradient)
        rate=1.0
        before=loss(weights)
        while rate>1e-7:
            candidate=[w-rate*d for w,d in zip(weights,step)]
            if loss(candidate)<=before:
                weights=candidate
                break
            rate*=.5
    return weights


def predict(r, weights, references):
    return sigmoid(weights[r['wave']-1]+weights[40]*math.log(max(r['nominal_dps'],0.01)/references[r['wave']])+weights[41]*math.log(r['multiplier']))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('input',type=Path)
    parser.add_argument('--output',type=Path,default=Path('docs/research/budget-formula.json'))
    parser.add_argument('--load-axis',choices=['multiplier','cost_ratio'],default='multiplier')
    parser.add_argument('--dps-metric',choices=['nominal','crowd3'],default='nominal')
    args = parser.parse_args()
    rows = json.loads(args.input.read_text(encoding='utf-8-sig'))['rows']
    if args.dps_metric=='crowd3':
        rows=[dict(r,nominal_dps=crowd3_metric(r['inventory'])) for r in rows]
    if args.load_axis=='cost_ratio':
        baselines={(r['seed'],r['strategy'],r['wave']):r['cost'] for r in rows if r['multiplier']==1.0}
        rows=[dict(r,multiplier=r['cost']/max(1,baselines[r['seed'],r['strategy'],r['wave']])) for r in rows]
    references = {w: max(0.01,st.median(r['nominal_dps'] for r in rows if r['wave']==w)) for w in sorted({r['wave'] for r in rows})}
    weights = fit(rows,references)
    heldout = sorted({r['seed'] for r in rows})[::5]
    train = [r for r in rows if r['seed'] not in heldout]
    test = [r for r in rows if r['seed'] in heldout]
    validation = None
    if train and test:
        validation_references={w:max(.01,st.median(r['nominal_dps'] for r in train if r['wave']==w)) for w in references}
        vw = fit(train,validation_references)
        base = {w: (sum(r['passed'] for r in train if r['wave']==w)+0.5)/(sum(r['wave']==w for r in train)+1) for w in references}
        validation = dict(heldout_seeds=heldout,n=len(test),
            brier=st.mean((predict(r,vw,validation_references)-int(r['passed']))**2 for r in test),
            wave_only_brier=st.mean((base[r['wave']]-int(r['passed']))**2 for r in test))
        validation['by_strategy'] = {s:st.mean((predict(r,vw,validation_references)-int(r['passed']))**2 for r in test if r['strategy']==s) for s in sorted({r['strategy'] for r in test})}
        validation['by_stage'] = {label:st.mean((predict(r,vw,validation_references)-int(r['passed']))**2 for r in test if lo<=r['wave']<=hi) for label,lo,hi in [('early',1,9),('mid',10,20),('late',21,40)] if any(lo<=r['wave']<=hi for r in test)}
        validation['normalization']='Training seeds only; held-out features do not set reference DPS.'
    recommendations=[]
    for w in references:
        sample=[r for r in rows if r['wave']==w]
        empirical={str(m):st.mean(int(r['passed']) for r in sample if r['multiplier']==m) for m in sorted({r['multiplier'] for r in sample})}
        bounds=(min(empirical.values()),max(empirical.values()))
        targets=[]
        for p in [0.6,0.75,0.85,0.9]:
            factor=math.exp(max(-20,min(20,(logit(p)-weights[w-1])/weights[41]))) if weights[41]<-0.01 else None
            targets.append(dict(target=p,load_factor=factor,
                within_tested_ranges=factor is not None and min(r['multiplier'] for r in sample)<=factor<=max(r['multiplier'] for r in sample) and bounds[0]<=p<=bounds[1],
                interpolation_supported=False))
        recommendations.append(dict(wave=w,dps_reference=references[w],alpha=weights[w-1],empirical=empirical,targets=targets))
    result=dict(formula='p = sigmoid(alpha_wave + beta_dps*ln(DPS/DPS_ref_wave) + beta_load*ln(load_factor))',
        inverse='load_factor = exp((logit(p_target) - alpha_wave - beta_dps*ln(DPS/DPS_ref_wave))/beta_load)',
        load_axis=args.load_axis,dps_metric=args.dps_metric,beta_dps=weights[40],beta_load=weights[41],validation=validation,waves=recommendations,
        limitations=['Exploratory ridge fit; not a global maximum or a player win probability.',
            'Recommendations outside tested load range or empirical win range are unsupported extrapolation.',
            'Wave intercepts absorb HP scaling, composition, geometry and unmodelled abilities.',
            'Early monetary budget and late regular-enemy-count multiplier are different interventions.'])
    args.output.write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps({k:v for k,v in result.items() if k!='waves'},ensure_ascii=False,indent=2))


if __name__=='__main__':
    main()
