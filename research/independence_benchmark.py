"""Reproducible synthetic campaign. Oracle labels never enter synthesis except queried rows."""
import argparse,json,random
from pathlib import Path
from itertools import permutations
from vincent.independence import domain, investigate, experiment, observe, transfer_instrument, grammar, evaluate


def model(n, observations, eligible, audit=(), prefix='x'):
    return {'independence':{'channels':[f'{prefix}{i}' for i in range(n)], 'primary':[f'{prefix}0'],
      'observations':[{'x':list(r),'y':y} for r,y in observations], 'eligible':[list(r) for r in eligible],
      'audit':[{'x':list(r),'y':y} for r,y in audit]}}


def score(report, rows, truth):
    pred={tuple(p['x']):p['y'] for p in report['predictions']}
    out={'correct':0,'incorrect':0,'abstained':0}
    for r in rows:
        v=pred[r]; out['abstained' if v is None else 'correct' if v==truth(r) else 'incorrect']+=1
    return out


def run():
    rng=random.Random(831709)
    totals={k:{'correct':0,'incorrect':0,'abstained':0,'inquiries':0} for k in ('initial','random','targeted','objective_focused')}
    families=(('xor',lambda a,b,c,d:a^b),('gated',lambda a,b,c,d:(a&b)^c),('three_way',lambda a,b,c,d:a^b^c),('conditional',lambda a,b,c,d:(a|b)&(c^d)),('negated',lambda a,b,c,d:1^(a&b)),('four_way',lambda a,b,c,d:a^b^c^d))
    records=[]; reconstruction=0
    for family,f in families:
        for seed in range(40):
            perm=rng.sample(range(4),4); truth=lambda r:f(*(r[i] for i in perm))
            rows=list(domain(4)); rng.shuffle(rows); train,eligible,test=rows[:3],rows[3:10],rows[10:]
            m=model(4,[(r,truth(r)) for r in train],eligible)
            ini=investigate(m); targeted=experiment(m,truth,4)
            import copy
            focused_model=copy.deepcopy(m); focused_model['independence']['focus']=[list(r) for r in test]
            focused=experiment(focused_model,truth,4)
            rnd=m; trace=[]
            order=list(eligible); rng.shuffle(order)
            for row in order[:4]:
                rnd=observe(rnd,row,truth(row)); trace.append({'x':list(row),'y':truth(row)})
            rr=investigate(rnd)
            scores={k:score(r,test,truth) for k,r in [('initial',ini),('random',rr),('targeted',targeted['report']),('objective_focused',focused['report'])]}
            for k,s in scores.items():
                for metric,value in s.items(): totals[k][metric]+=value
            totals['random']['inquiries']+=len(trace);totals['targeted']['inquiries']+=len(targeted['trace'])
            totals['objective_focused']['inquiries']+=len(focused['trace'])
            if targeted['report']['stage']=='reconstruct_primary': reconstruction+=1
            records.append({'family':family,'seed':seed,'permutation':perm,'initial':m,'held_out':[{'x':list(r),'y':truth(r)} for r in test], 'random_trace':trace,'targeted_trace':targeted['trace'],'focused_trace':focused['trace'],'scores':scores,'final_stage':targeted['report']['stage'],'final_candidate':targeted['report']['candidate']})
    # Separate acquisition campaign: source worlds with a predeclared held-out audit point.
    acquired=0; transfers=[]; acquisition=[]; target_totals={'stable':{'verified':0,'rejected':0,'early_prior_wrong':0},'changed':{'verified':0,'rejected':0,'early_prior_wrong':0}}
    funcs=(lambda a,b,c:a^b,lambda a,b,c:a&b,lambda a,b,c:(a|b)^c,lambda a,b,c:a^b^c,lambda a,b,c:1^(a|b))
    for i in range(100):
        f=funcs[i%len(funcs)]; p=rng.sample(range(3),3); truth=lambda r:f(*(r[j] for j in p))
        rows=list(domain(3)); rng.shuffle(rows); hold=rows[-1]; available=rows[:-1]
        m=model(3,[(r,truth(r)) for r in available[:2]],available[2:])
        e=experiment(m,truth,5); m2=e['model']; observed={tuple(x['x']) for x in m2['independence']['observations']}
        m2['independence']['audit']=[{'x':list(r),'y':truth(r)} for r in domain(3) if r not in observed]
        report=investigate(m2); inst=report['instrument']
        acquisition.append({'case':i,'model':m2,'trace':e['trace'],'candidate':report['candidate'],'audit':report['audit'],'instrument':inst})
        if not inst: continue
        acquired+=1
        # New domain with renamed/reordered channels and an extra nuisance channel.
        # Initial evidence never certifies a transferred prior; later full target evidence tests it.
        perm=rng.sample(range(4),3); mapping={f'x{j}':f't{perm[j]}' for j in range(3)}
        for kind in ('stable','changed'):
            target_truth=lambda r:truth(tuple(r[j] for j in perm)) ^ (r[next(j for j in range(4) if j not in perm)] if kind=='changed' else 0)
            ds=list(domain(4)); nuisance=next(j for j in range(4) if j not in perm)
            initial=next(r for r in ds if r[nuisance]==0)
            tm=model(4,[(initial,target_truth(initial))], [r for r in ds if r!=initial],prefix='t')
            early=transfer_instrument(inst,tm,mapping)
            early_wrong=sum(p['y']!=target_truth(tuple(p['x'])) for p in early['prior_predictions'])
            target_totals[kind]['early_prior_wrong']+=early_wrong
            # Full target evidence: disjoint audit reserved; no reuse as ground truth.
            # Train on all remaining rows except one, so the target can be independently verified if unique.
            hold=ds[-1]; tr=[r for r in ds if r!=hold]
            full=model(4,[(r,target_truth(r)) for r in tr],[],[(hold,target_truth(hold))],prefix='t')
            final=transfer_instrument(inst,full,mapping)
            target_totals[kind]['verified']+=final['prior_status']=='verified_within_target_domain'
            target_totals[kind]['rejected']+=final['prior_status']=='rejected'
            transfers.append({'case':i,'kind':kind,'mapping':mapping,'initial':tm,'final':full,'early_status':early['prior_status'],'early_wrong':early_wrong,'final_status':final['prior_status'],'target_audit':final['target']['audit']})
    # Full evidence for random truth functions outside the declared grammar.
    masks={x[0] for x in grammar(4)}; outside=[]
    for i in range(40):
        while True:
            mask=rng.randrange(1<<16)
            if mask not in masks: break
        rows=domain(4); m=model(4,[(r,(mask>>j)&1) for j,r in enumerate(rows)],[])
        rep=investigate(m); assert rep['stage']=='inconsistent_full_grammar' and not rep['instrument']
        outside.append({'mask':mask,'stage':rep['stage']})
    # Partial evidence from out-of-class laws can produce unanimous but false predictions.
    partial=[]; partial_totals={'correct':0,'incorrect':0,'abstained':0,'audit_withdrawals':0}
    for i in range(80):
        while True:
            mask=rng.randrange(1<<16)
            if mask not in masks:break
        rows=list(domain(4));rng.shuffle(rows);index={r:j for j,r in enumerate(domain(4))};truth=lambda r:(mask>>index[r])&1
        train,test=rows[:9],rows[9:];m=model(4,[(r,truth(r)) for r in train],[])
        before=investigate(m);scores=score(before,test,truth)
        for k,v in scores.items():partial_totals[k]+=v
        m['independence']['audit']=[{'x':list(r),'y':truth(r)} for r in test];after=investigate(m)
        partial_totals['audit_withdrawals']+=after['stage']=='audit_contradiction'
        assert after['instrument'] is None
        if scores['incorrect']:assert after['stage']=='audit_contradiction' and all(p['y'] is None for p in after['predictions'] if tuple(p['x']) in test)
        partial.append({'mask':mask,'model':m,'before_scores':scores,'after_stage':after['stage']})
    return {'summary':{'worlds':len(records),'held_out':len(records)*6,'scores':totals,'primary_refuted_after_inquiry':reconstruction,'acquisition_cases':len(acquisition),'acquired':acquired,'transfer_cases':len(transfers),'transfer':target_totals,'out_of_grammar_rejected':len(outside),'partial_out_of_grammar':partial_totals},'records':records,'acquisition':acquisition,'transfers':transfers,'outside':outside,'partial_outside':partial}

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);a=p.parse_args(); result=run();a.out.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8');print(json.dumps(result['summary'],indent=2))
