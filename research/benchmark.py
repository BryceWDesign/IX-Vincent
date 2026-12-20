"""Deterministic synthetic comparison. No external model or API.
Run from repository root: python -m research.benchmark
"""
import argparse
import json
import random
from collections import Counter
from pathlib import Path
from vincent.core import Problem, solve, replay
from vincent.examples import action


def make_case(family, mode, rng):
    # Vary the structure, costs, and missing facts rather than the names only.
    status = {'available':'available','unconfirmed':'unconfirmed','excluded':'excluded'}.get(mode,'available')
    standard = rng.randint(18,40)
    alt = standard+rng.randint(1,10) if mode=='worse' else rng.randint(3,standard-3)
    initial=['start','resource']; goal=['done']; acts=[]
    def add(*a,**kw): acts.append(action(*a,**kw))
    if family=='routes':
        n=rng.randint(2,6)
        chain=['start']+[f'road_{i}' for i in range(n-1)]+['done']
        for i,(a,b) in enumerate(zip(chain,chain[1:])):
            add(f'road{i}',[a],[b],[a],standard//n+(standard%n if i==0 else 0))
        add('trail',['start','resource'],['done'],['start'],alt,False,status)
        # Distractors and cycles.
        for i in range(rng.randint(2,6)):
            add(f'detour{i}',['start'],[f'detour_{i}'],['start'],rng.randint(1,8))
            add(f'return{i}',[f'detour_{i}'],['start'],[f'detour_{i}'],1)
    elif family=='composition':
        add('purchase',['start'],['done'],[],standard)
        n=rng.randint(2,5); alt=max(n,alt)
        chain=['resource']+[f'part_{i}' for i in range(n-1)]+['done']
        for i,(a,b) in enumerate(zip(chain,chain[1:])):
            add(f'fabricate{i}',[a],[b],[a],alt//n+(alt%n if i==0 else 0),False,status if i==0 else 'available')
        add('wrong_part',['resource'],['scrap'],['resource'],1,False)
    elif family=='multi_goal':
        goal=['done','intact'];initial+=['intact']
        add('standard',['start'],['done'],[],standard)
        add('fast_but_destructive',['start'],['done'],['intact'],1,False)
        add('repurpose',['resource'],['done'],[],alt,False,status)
        add('repair',['scrap'],['intact'],[],2,False)
        if rng.choice([True,False]):
            add('get_scrap',['resource'],['scrap'],['resource'],standard+3,False)
    elif family=='resource_tradeoff':
        goal=['done','reserve'];initial+=['reserve']
        add('standard',['start'],['done'],[],standard)
        add('consume_reserve',['reserve'],['done'],['reserve'],1,False)
        add('replace_reserve',['resource'],['reserve'],['resource'],standard+5,False)
        add('adapt_resource',['resource'],['adapter'],['resource'],1,False,status)
        add('use_adapter',['adapter'],['done'],['adapter'],alt-1,False)
    elif family=='unreachable':
        add('standard',['missing'],['done'],[],standard)
        add('excluded_shortcut',['start'],['done'],[],1,False,'excluded')
        if mode!='worse': add('possible',['resource'],['done'],[],alt,False,status)
    else: raise ValueError(family)
    if mode=='missing': initial.remove('resource')
    rng.shuffle(acts)
    return Problem.parse({'initial':initial,'goal':goal,'actions':acts,'unit':'abstract units'})


def run(seeds):
    rows=[]
    families=['routes','composition','multi_goal','resource_tradeoff','unreachable']
    modes=['available','worse','unconfirmed','excluded','missing']
    for seed in seeds:
        rng=random.Random(seed)
        for family in families:
            for mode in modes:
                p=make_case(family,mode,rng)
                base=solve(p,reverse=False,conventional=True)
                v=solve(p); oracle=solve(p,reverse=False)
                hyp=solve(p,conditional=True); hyp_oracle=solve(p,reverse=False,conditional=True)
                assert (v.cost,v.status)==(oracle.cost,oracle.status),(family,mode,seed)
                # Conditional tie can differ in use of unknowns; compare cost and reachability.
                assert hyp.cost==hyp_oracle.cost and (hyp.cost is not None or hyp.status==hyp_oracle.status)
                if v.cost is not None: assert replay(p,v.steps)[0]==v.cost
                if hyp.cost is not None: assert replay(p,hyp.steps,conditional=True)[0]==hyp.cost
                rows.append({'seed':seed,'family':family,'mode':mode,'problem':p.to_dict(),
                    'baseline':base.to_dict(),'vincent':v.to_dict(),'full_forward':oracle.to_dict(),
                    'conditional':hyp.to_dict(),'conditional_forward':hyp_oracle.to_dict()})
    def stats(rs):
        c=Counter()
        for r in rs:
            b,v,o,h=(r[k] for k in ('baseline','vincent','full_forward','conditional'))
            c['cases']+=1;c['baseline_solved']+=b['cost'] is not None;c['vincent_solved']+=v['cost'] is not None
            c['improved_cost']+=b['cost'] is not None and v['cost'] is not None and v['cost']<b['cost']
            c['newly_reachable']+=b['cost'] is None and v['cost'] is not None
            c['equal_cost']+=b['cost'] is not None and v['cost']==b['cost']
            c['both_unsolved']+=b['cost'] is None and v['cost'] is None
            c['regressed']+=b['cost'] is not None and (v['cost'] is None or v['cost']>b['cost'])
            c['conditional_improvement']+=h['status']=='conditional' and (v['cost'] is None or h['cost']<v['cost'])
            c['reverse_expansions']+=v['expanded'];c['forward_expansions']+=o['expanded']
            c['oracle_matches']+=v['cost']==o['cost'] and v['status']==o['status']
        return dict(c)
    return {'protocol':'Synthetic parameterized families; same supplied model, conventional-only baseline vs full model; unrestricted forward reference tests regression correctness.',
            'seeds':list(seeds),'summary':stats(rows),'by_family':{f:stats([r for r in rows if r['family']==f]) for f in families},'records':rows}

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--out',type=Path,default=Path('research/results.json'))
    parser.add_argument('--seeds',type=int,nargs='+',default=[1701,1702,1703,1704,1705,1706,1707,1708,1709,1710,1711,1712])
    a=parser.parse_args();r=run(a.seeds);a.out.write_text(json.dumps(r,indent=2,sort_keys=True)+'\n',encoding='utf-8');print(json.dumps(r['summary'],indent=2))
