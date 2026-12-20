"""Controlled transfer and inquiry experiments; no external AI or real actions.
The hidden oracle is separate from the learner, but shares the chosen rule class.
Training, inquiry pool and held-out contexts are disjoint.
"""
import argparse
import json
import random
from itertools import product
from pathlib import Path
from collections import Counter
from vincent.discovery import version_space, verdict, votes, discover, add_observation
from vincent.discovery_examples import resource_lab

FEATURES=['source.a','source.b','source.c','target.d','target.e']
ROWS=list(product((False,True),repeat=len(FEATURES)))


def obs(row, label):
    return {'features':dict(zip(FEATURES,row)),'success':label}


def oracle(row, rule):
    return all(row[i] == b for i,b in rule)


def reference(features, observations):
    # Independent enumeration via ternary patterns; no learner helpers.
    n=len(features)
    observed=[(tuple(o['features'][f] for f in features),o['success']) for o in observations]
    out=[]
    for pattern in product((-1,0,1),repeat=n):
        if sum(x!=-1 for x in pattern)>3: continue
        outcomes=tuple(all(k==-1 or k==int(v) for k,v in zip(pattern,row)) for row in product((False,True),repeat=n))
        if all(all(k==-1 or k==int(v) for k,v in zip(pattern,row))==label for row,label in observed):
            out.append(outcomes)
    if not any(label for _,label in observed): out.append((False,)*(2**n))
    return out


def score(rules, test, true_rule):
    counts=Counter()
    for row in test:
        v=verdict(rules,row)
        if v in ('ambiguous','inconsistent'): counts['abstained']+=1
        elif (v=='supported')==oracle(row,true_rule): counts['correct']+=1
        else: counts['wrong']+=1
    return {k:counts[k] for k in ('correct','wrong','abstained')}


def run(seed=61719,worlds=160,budget=4):
    rng=random.Random(seed); records=[]
    for i in range(worlds):
        # Balanced width choices; negative literals are permitted.
        width=1+i%3
        rule=tuple((j,rng.choice((False,True))) for j in sorted(rng.sample(range(5),width)))
        shuffled=ROWS.copy();rng.shuffle(shuffled)
        train,pool,test=shuffled[:6],shuffled[6:18],shuffled[18:]
        initial=[obs(row,oracle(row,rule)) for row in train]
        rules=version_space(FEATURES,initial)
        ref=reference(FEATURES,initial)
        assert len(ref)==len(rules)
        assert all(votes(rules,row)==sum(r[j] for r in ref) for j,row in enumerate(ROWS))
        before=score(rules,test,rule)
        strategies={}
        for method in ('active','random'):
            available=pool.copy();seen=initial.copy();chosen=[]
            for _ in range(budget):
                current=version_space(FEATURES,seen)
                if method=='active':
                    uncertain=[row for row in available if 0<votes(current,row)<len(current)]
                    if not uncertain: break
                    selected=max(uncertain,key=lambda row:(min(votes(current,row),len(current)-votes(current,row)),row))
                else:
                    selected=rng.choice(available)
                available.remove(selected)
                y=oracle(selected,rule);seen.append(obs(selected,y));chosen.append({'row':selected,'success':y})
            final=version_space(FEATURES,seen)
            strategies[method]={'score':score(final,test,rule),'queries':chosen,'remaining_rules':len(final)}
        # Same-data majority-class predictor is a weak baseline, not an intelligence comparator.
        label=sum(o['success'] for o in initial)*2>=len(initial)
        majority=sum(oracle(row,rule)==label for row in test)
        records.append({'world':i,'hidden_rule':rule,'train':initial,'pool':pool,'test':[obs(row,oracle(row,rule)) for row in test],
                        'before':before,'strategies':strategies,'majority':{'correct':majority,'wrong':len(test)-majority,'abstained':0}})
    def aggregate(key):
        values=[r[key] if key in ('before','majority') else r['strategies'][key]['score'] for r in records]
        return {k:sum(v[k] for v in values) for k in ('correct','wrong','abstained')}
    summary={k:aggregate(k) for k in ('before','active','random','majority')}
    for k in ('active','random'):
        summary[k]['queries']=sum(len(r['strategies'][k]['queries']) for r in records)
        summary[k]['remaining_rules']=sum(r['strategies'][k]['remaining_rules'] for r in records)
    # End-to-end generated actions absent from original problem. Query evidence
    # is simulated, not physically measured. A contradictory observation retracts.
    lab=resource_lab(); first=discover(lab)
    updated=discover(add_observation(lab,'reuse','strip','drawer',False))
    contradiction=discover(add_observation(lab,'reuse','board','drawer',False))
    assert first['original']['hypothesis'] is None and first['augmented']['hypothesis']['cost']==17
    assert first['augmented']['vincent']['cost']==90
    assert updated['schemas'][0]['surviving_rules']==1 and updated['next_inquiry'] is None
    assert contradiction['schemas'][0]['state']=='inconsistent' and contradiction['augmented']['hypothesis'] is None
    # Out-of-class XOR: two partial observations cannot identify true model.
    f=['a','b']; partial=[{'features':{'a':False,'b':False},'success':False},{'features':{'a':False,'b':True},'success':True},{'features':{'a':True,'b':False},'success':True}]
    full=partial+[{'features':{'a':True,'b':True},'success':False}]
    # Three observations already rule out all conjunctions; show earlier two can mislead.
    early=version_space(f,partial[:2]); after=version_space(f,full)
    misleading=version_space(f,partial[1:]); false_agreement=verdict(misleading,(False,False))
    assert false_agreement=='supported' and not version_space(f,partial)
    return {'protocol':'160 synthetic rule worlds; 6 training, 12 inquiry pool, 14 disjoint held-out contexts per world; exact independent version-space reference; 4-query maximum. No pretrained models.','seed':seed,'worlds':worlds,'budget':budget,'features':FEATURES,'summary':summary,'records':records,
            'end_to_end':{'initial':first,'after_negative':updated,'after_contradiction':contradiction},
            'out_of_class':{'early_rules':len(early),'early_verdict_true_true':verdict(early,(True,True)),'true_true_label':False,'full_rules':len(after),'two_positive_observations':partial[1:],'false_agreement_on_false_false':false_agreement,'false_false_actual':False,'rules_after_counterexample':len(version_space(f,partial))}}

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--out',type=Path,default=Path('research/discovery-results.json'));a=p.parse_args()
    r=run();a.out.write_text(json.dumps(r,indent=2,sort_keys=True)+'\n',encoding='utf-8');print(json.dumps(r['summary'],indent=2))
