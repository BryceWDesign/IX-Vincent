"""Bounded goal-preserving counterfactual resource analysis.

Only caller-declared candidate facts are considered. A counterfactual does not
acquire resources, verify availability or change the original planning model.
"""
from dataclasses import replace
from itertools import combinations
from .core import Problem, facts, solve, replay


def resource_frontier(problem, candidates, limit=2000):
    if not isinstance(problem, Problem): raise ValueError('Expected a parsed problem.')
    requested=facts(candidates)
    if len(requested)>6: raise ValueError('At most six candidate resource facts.')
    if requested & problem.goal: raise ValueError('Do not assume the required outcome as an initial resource.')
    new=sorted(requested-problem.initial)
    # No invented resource costs: first minimize number of assumed additions,
    # then report every successful plan at that cardinality and its action cost.
    attempts=0;unknown=0
    for k in range(len(new)+1):
        solutions=[]
        for subset in combinations(new,k):
            p=replace(problem,initial=problem.initial|frozenset(subset))
            result=solve(p,limit=limit);attempts+=1
            if result.status=='limit':unknown+=1
            elif result.status=='solved':
                cost,_=replay(p,result.steps)
                solutions.append({'assume':list(subset),'cost':cost,'steps':list(result.steps)})
        if solutions:
            return {'status':'conditional' if k else 'already_reachable','minimum_additions':k if not unknown else None,'solutions':sorted(solutions,key=lambda x:(x['cost'],x['assume'])),'complete':not unknown,'attempts':attempts,'unknown_searches':unknown,'scope':'Counterfactual only. Assumed resources and their acquisition costs are not established; action costs are modeled.'}
    return {'status':'undetermined' if unknown else 'no_plan','minimum_additions':None,'solutions':[],'complete':not unknown,'attempts':attempts,'unknown_searches':unknown,'scope':'Only supplied candidate facts and available actions were considered; this is not a proof about the real world.'}
