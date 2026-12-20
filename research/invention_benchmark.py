"""Synthetic analogical transfer and goal-preserving assumption review.

The exhaustive matcher and forward planner are independent references, not
claims of real-world cross-domain generalization. All scenarios are fictional.
"""
import argparse, json, random, copy
from collections import Counter
from itertools import permutations, combinations
from pathlib import Path
from vincent.core import Problem, solve, replay
from vincent.examples import action
from vincent.invention import transfer, review_assumptions, mappings, scene


def exhaustive(src,tgt):
    sn,se=src; tn,te=tgt
    found=[]; examined=0
    for seq in permutations(tn,len(sn)):
        examined+=1; m=dict(zip(sn,seq))
        if all((m[a],p,m[b]) in te for a,p,b in se): found.append(m)
    return found,examined


def scenario(rng,i,family):
    # Opaque independently randomized names. Shared predicate meanings supplied.
    source=[f's{rng.randrange(10**8)}_{j}' for j in range(3)]
    target=[f't{rng.randrange(10**8)}_{j}' for j in range(5)]
    a,b,c=source; x,y,z,u,v=target
    source_rel=[[a,'fits',b],[b,'feeds',c]]
    target_rel=[[x,'fits',y],[y,'feeds',z],[u,'near',v]]
    if family=='ambiguous': target_rel += [[u,'fits',v],[v,'feeds',z]]
    if family=='missing': target_rel.remove([y,'feeds',z])
    # All original actions omit the transferred transition(s).
    before=[['ready',a],['empty',b]]; after=[['ready',a],['filled',b]]
    ep=dict(id='first',scene=dict(entities=source,relations=source_rel),before=before,after=after,target_cost=rng.randint(5,20))
    goal=f'filled:{y}'; initial=[f'ready:{x}',f'empty:{y}']; episodes=[ep]
    if family=='composition':
        goal=f'done:{z}'
        episodes.append(dict(id='second',scene=copy.deepcopy(ep['scene']),before=[['filled',b]],after=[['filled',b],['done',c]],target_cost=rng.randint(5,20)))
    actions=[action('Conventional purchase',[],[goal],[],90)]
    if family=='excluded': actions.append(action('Excluded transfer',initial,[f'filled:{y}'],[f'empty:{y}'],1,False,'excluded'))
    rng.shuffle(target);rng.shuffle(source);rng.shuffle(target_rel);rng.shuffle(source_rel)
    envelope=dict(transfer=dict(problem=dict(initial=initial,goal=[goal],actions=actions),target=dict(entities=target,relations=target_rel),episodes=episodes))
    return envelope, x,y,z


def run():
    rng=random.Random(781029); records=[]; assumption_rows=[]; matcher_rows=[]
    families=['unique','ambiguous','missing','excluded','composition','hidden_mismatch']
    expect={'unique':'hypothesis','ambiguous':'ambiguous','missing':'no_analogy','excluded':'excluded','composition':'hypothesis','hidden_mismatch':'hypothesis'}
    for i in range(240):
        family=families[i%len(families)]; envelope,x,y,z=scenario(rng,i,family)
        report=transfer(envelope); d=envelope['transfer']; tgt=scene(d['target'])
        oracle=[]; oracle_work=0
        for ep,r in zip(d['episodes'],report['episodes']):
            m,work=exhaustive(scene(ep['scene']),tgt); oracle_work+=work
            oracle.append(len(m)); assert len(m)==r['mapping_count'] and r['complete']
        status=[r['status'] for r in report['episodes']]; expected=[expect[family]]*len(d['episodes'])
        assert status==expected
        aug=Problem.parse(report['augmented_model']); ref=solve(aug,reverse=False,conditional=True)
        proposed=report['augmented']['hypothesis']; cost=proposed['cost'] if proposed else None
        want=sum(ep['target_cost'] for ep in d['episodes']) if family in ('unique','composition','hidden_mismatch') else None
        assert cost==want
        assert ref.cost==(want if want is not None else 90)
        assert report['augmented']['vincent']['cost']==90
        if proposed: assert replay(aug,proposed['steps'],conditional=True)[0]==want
        # Hidden oracle rejects otherwise structurally identical transitions.
        # They remain hypotheses. Reveal an exclusion and re-run to test withdrawal.
        withdrawal=None
        if family=='hidden_mismatch':
            changed=copy.deepcopy(envelope)
            changed['transfer']['problem']['actions'].append(action('Observed incompatible transition',d['problem']['initial'],[f'filled:{y}'],[f'empty:{y}'],1,False,'excluded'))
            withdrawn=transfer(changed); withdrawal=withdrawn['episodes'][0]['status']=='excluded' and withdrawn['augmented']['hypothesis'] is None
            assert withdrawal
        # Same-name mapping is a deliberately weak negative control, not a strong comparator.
        lexical=all(set(ep['scene']['entities'])<=set(d['target']['entities']) for ep in d['episodes'])
        records.append(dict(case=i,family=family,input=envelope,status=status,expected=expected,oracle_mapping_counts=oracle,
            matcher_expanded=sum(r['expanded'] for r in report['episodes']),oracle_permutations=oracle_work,
            lexical_baseline_mapping=lexical,conditional_cost=cost,available_cost=report['augmented']['vincent']['cost'],
            reference_conditional_cost=ref.cost,hidden_world_compatible=family!='hidden_mismatch' if proposed else None,withdrawn_after_exclusion=withdrawal))
    for i in range(150):
        n=rng.randint(2,5); m=rng.randint(n,7)
        sn=[f'a{j}' for j in range(n)];tn=[f'b{j}' for j in range(m)]
        se=[[a,p,b] for a in sn for b in sn for p in ('r','s') if rng.random()<.13]
        te=[[a,p,b] for a in tn for b in tn for p in ('r','s') if rng.random()<.22]
        src=scene(dict(entities=sn,relations=se));tgt=scene(dict(entities=tn,relations=te))
        actual,complete,expanded=mappings(src,tgt);expected,work=exhaustive(src,tgt)
        normalize=lambda ms:{tuple(sorted(x.items())) for x in ms}
        assert complete and normalize(actual)==normalize(expected)
        matcher_rows.append(dict(case=i,source=dict(entities=sn,relations=se),target=dict(entities=tn,relations=te),mappings=len(actual),expanded=expanded,oracle_permutations=work))
    for i in range(80):
        soft=[f'preference{j}' for j in range(3)]
        acts=[action(f'Method{j}',['start'],['goal']+[s for s in soft if rng.random()<.5],[],rng.randint(1,60),bool(j%2)) for j in range(5)]
        if i%4==0: acts=[action('Excluded method',['start'],['goal']+soft,[],1,False,'excluded')]
        env={'assumption_review':{'problem':dict(initial=['start'],goal=['goal'],actions=acts),'soft_goals':soft}}
        report=review_assumptions(env); assert report['complete']
        options=[]
        for k in range(4):
            for removed in combinations(soft,k):
                raw=copy.deepcopy(env['assumption_review']['problem']);raw['goal']=['goal']+sorted(set(soft)-set(removed))
                res=solve(Problem.parse(raw),reverse=False)
                if res.status=='solved':options.append((frozenset(removed),res.cost))
        expected={(r,c) for r,c in options if not any(a<=r and b<=c and (a!=r or b<c) for a,b in options)}
        actual={(frozenset(r['relaxed']),r['plan']['cost']) for r in report['frontier']}
        assert actual==expected and report['original_goal']==['goal']
        assumption_rows.append(dict(case=i,input=env,frontier=report['frontier'],matched_reference=True))
    summary=dict(transfer_cases=len(records),family_counts=dict(Counter(r['family'] for r in records)),
        conditional_proposals=sum(r['conditional_cost'] is not None for r in records),
        compatible_proposals=sum(r['hidden_world_compatible'] is True for r in records),
        misleading_proposals=sum(r['hidden_world_compatible'] is False for r in records),
        misleading_withdrawn=sum(r['withdrawn_after_exclusion'] is True for r in records),
        lexical_mappings=sum(r['lexical_baseline_mapping'] for r in records),
        available_promotions=sum(r['available_cost']!=90 for r in records),
        composed_plans=sum(r['family']=='composition' and r['conditional_cost'] is not None for r in records),
        reference_agreements=len(records),random_matcher_agreements=len(matcher_rows),assumption_frontier_agreements=len(assumption_rows),
        transfer_search_nodes=sum(r['matcher_expanded'] for r in records),transfer_oracle_permutations=sum(r['oracle_permutations'] for r in records),
        random_search_nodes=sum(r['expanded'] for r in matcher_rows),random_oracle_permutations=sum(r['oracle_permutations'] for r in matcher_rows))
    return dict(scope='Synthetic structural transfer with shared vocabulary, supplied source snapshots and target cost estimates; no external model or real-world experiments. Hidden mismatch labels are counterexamples, not known to the learner.',summary=summary,records=records,random_matcher_cases=matcher_rows,assumption_cases=assumption_rows)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--out',required=True);args=p.parse_args();r=run();Path(args.out).write_text(json.dumps(r,indent=2,sort_keys=True)+'\n',encoding='utf-8');print(json.dumps(r['summary'],indent=2))
