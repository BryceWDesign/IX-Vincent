"""Novel multi-turn and counterfactual cases; no model calls or real-world actions."""
import argparse, json, random
from collections import Counter
from itertools import combinations
from dataclasses import replace
from pathlib import Path
from fractions import Fraction
from vincent.dialogue import converse
from vincent.foundations import empty_context
from vincent.counterfactual import resource_frontier
from vincent.core import Problem, solve
from vincent.examples import action


def run():
    rng=random.Random(471290);records=[]
    def add(group,case,actual,expected,trace):
        records.append({'group':group,'case':case,'actual':actual,'expected':expected,'passed':actual==expected,'trace':trace})
    for i in range(60):
        c=empty_context();m=None;trace=[]
        def ask(q):
            nonlocal m
            a,m=converse(q,m,c);trace.append({'input':q,'output':a});return a
        origin,goal,tool=[f'item{i}_{j}' for j in range(3)];base=rng.randint(50,300);fast=rng.randint(1,49)
        for q in [f'I want {goal}',f'I have {origin},{tool}',f'I can ordinary if I have {origin} to get {goal} in {base} minutes; available',f'I can alternative if I have {origin},{tool} to get {goal} in {fast} minutes; alternative','use this model']:ask(q)
        actual=[solve(Problem.parse(m)).cost,solve(Problem.parse(m),conditional=True).cost]
        ask('How much would I save?');ask('what can I verify?');ask('confirm: alternative');actual.append(solve(Problem.parse(m)).cost)
        ask('exclude: alternative');actual.append(solve(Problem.parse(m)).cost);ask('confirm: alternative');actual.append(solve(Problem.parse(m)).cost)
        add('multi_turn_planning',i,actual,[base,fast,fast,base,base],trace)
    for i in range(80):
        # Independent reference enumerates resource subsets and uses forward search.
        resources=[f'r{j}' for j in range(4)];acts=[]
        for j in range(6):
            req=rng.sample(resources,rng.randint(1,3));acts.append(action(f'act{j}',req,['done'],cost=rng.randint(1,50),status=rng.choice(['available','available','excluded','unconfirmed'])))
        p=Problem.parse({'initial':['start'],'goal':['done'],'actions':acts});expected=[]
        for k in range(5):
            for sub in combinations(resources,k):
                s=solve(replace(p,initial=p.initial|frozenset(sub)),reverse=False)
                if s.status=='solved':expected.append({'assume':list(sub),'cost':s.cost})
            if expected:break
        expected=sorted(expected,key=lambda x:(x['cost'],x['assume']));r=resource_frontier(p,resources)
        actual=[{k:v for k,v in sol.items() if k!='steps'} for sol in r['solutions']]
        add('counterfactual_resource_sets',i,actual,expected,{'problem':p.to_dict(),'result':r})
    for i in range(40):
        c=empty_context();a,b,d,e=[rng.randint(1,30) for _ in range(4)];m=None;trace=[]
        for q in [f'What is {a}/{b}?',f'now add {d}/{e}',f'multiply by {b*e}']:
            ans,m=converse(q,m,c);trace.append({'input':q,'output':ans})
        add('contextual_exact_arithmetic',i,ans.removeprefix('Exact result: '),str((Fraction(a,b)+Fraction(d,e))*b*e),trace)
    for i in range(30):
        c=empty_context();m=None;trace=[];actual=[];a,b,z=[f'e{i}_{j}' for j in range(3)]
        for q in [f'According to one, {a} is inside {b}.',f'According to two, {b} is inside {z}.',f'is {a} inside {z}?',f'According to three, {a} is not inside {z}.','is that still true?','withdraw source three','is it still true?','withdraw source one','is it still true?']:
            ans,m=converse(q,m,c);trace.append({'input':q,'output':ans})
            if ans.startswith('{'):actual.append(json.loads(ans)['value'])
        add('contextual_evidence_revision',i,actual,[True,None,True,None],trace)
    for i,q in enumerate(['Invent an unfamiliar physical theory.','What is the meaning of consciousness?','How can I solve a completely unspecified issue?','Is an unrelated historical assertion correct?','Explain an unspecified medical result.','What is the ideal economic policy?','Can you derive a new scientific law?','Why does this unrelated machine fail?']):
        c=empty_context();_,m=converse('mountain',None,c);ans,new=converse(q,m,c)
        add('unsupported_prose_controls',i,ans.startswith('I cannot yet interpret') and new==m,True,{'input':q,'output':ans})
    summary={g:dict(Counter('pass' if r['passed'] else 'fail' for r in records if r['group']==g)) for g in sorted({r['group'] for r in records})}
    return {'scope':'Synthetic controlled-English dialogue and finite resource subset search; no general language understanding or real-world action validation.','summary':summary,'records':records}

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--out',required=True,type=Path);a=p.parse_args();r=run();a.out.write_text(json.dumps(r,indent=2,sort_keys=True)+'\n',encoding='utf-8');print(json.dumps(r['summary'],indent=2));assert all(x['passed'] for x in r['records'])
