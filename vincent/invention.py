"""Relational analogy and explicit assumption review for finite, benign models.

No world actions are executed. Source transitions are observations supplied by a
user; transferred transitions are hypotheses, not observations or permissions.
"""
from itertools import combinations
from .core import Problem, analyze, solve, facts, MAX_ACTIONS
from .discovery import require, exact, KEY

MAX_ENTITIES = 8
MAX_EPISODES = 6
MAX_MATCH_NODES = 60000


def identifiers(values, maximum=MAX_ENTITIES):
    require(isinstance(values, list) and 1 <= len(values) <= maximum and
            all(isinstance(v, str) and KEY.fullmatch(v) for v in values) and
            len(set(values)) == len(values), 'Invalid entity identifiers.')
    return tuple(sorted(values))


def scene(obj):
    exact(obj, ('entities', 'relations'), 'scene')
    entities = identifiers(obj['entities'])
    raw = obj['relations']
    require(isinstance(raw, list) and len(raw) <= 64, 'Invalid relations.')
    edges = set()
    for edge in raw:
        require(isinstance(edge, list) and len(edge) == 3 and
                all(isinstance(x, str) for x in edge) and
                edge[0] in entities and edge[2] in entities and KEY.fullmatch(edge[1]), 'Invalid relation triple.')
        edges.add(tuple(edge))
    require(len(edges) == len(raw), 'Duplicate relation.')
    return entities, frozenset(edges)


def local_state(raw, entities):
    require(isinstance(raw, list) and len(raw) <= 32, 'Invalid episode snapshot.')
    rows = set()
    for row in raw:
        require(isinstance(row, list) and len(row) == 2 and
                all(isinstance(x, str) for x in row) and KEY.fullmatch(row[0]) and row[1] in entities,
                'Invalid predicate/entity snapshot pair.')
        rows.add(tuple(row))
    require(len(rows) == len(raw), 'Duplicate snapshot pair.')
    return frozenset(rows)


def mappings(source, target, limit=MAX_MATCH_NODES):
    """Enumerate injective positive-relation-preserving maps, pruning partial maps.

    A limit is never treated as exhaustive. Names are ignored, predicates shared.
    """
    require(type(limit) is int and 0 <= limit <= MAX_MATCH_NODES, 'Invalid mapping limit.')
    sn, se = source; tn, te = target
    if len(sn) > len(tn):
        return [], True, 0
    # Candidate domains use relation incidence, not names or supplied answer maps.
    def signature(node, edges):
        return {(p, 'out') for a,p,b in edges if a == node} | {(p, 'in') for a,p,b in edges if b == node}
    domains = {s: tuple(t for t in tn if signature(s,se) <= signature(t,te)) for s in sn}
    order = sorted(sn, key=lambda s:(len(domains[s]),-len(signature(s,se)),s))
    results=[]; expanded=0; complete=True
    def visit(partial, used):
        nonlocal expanded, complete
        if expanded >= limit:
            complete=False; return
        expanded+=1
        if len(partial)==len(order):
            results.append(dict(sorted(partial.items()))); return
        s=order[len(partial)]
        for t in domains[s]:
            if t in used: continue
            partial[s]=t
            if all((partial[a],p,partial[b]) in te for a,p,b in se if a in partial and b in partial):
                visit(partial,used|{t})
            del partial[s]
            if not complete: return
    visit({},set())
    return results, complete, expanded


def transition(before, after, mapping):
    def ground(rows):
        return tuple(sorted(f'{p}:{mapping[e]}' for p,e in rows))
    return ground(before), ground(after-before), ground(before-after)


def transfer(envelope, *, limit=MAX_MATCH_NODES):
    exact(envelope, ('transfer',), 'transfer envelope')
    obj=envelope['transfer']
    exact(obj, ('problem','target','episodes'), 'transfer')
    base=Problem.parse(obj['problem']); target=scene(obj['target'])
    episodes=obj['episodes']
    require(isinstance(episodes,list) and 1 <= len(episodes) <= MAX_EPISODES, 'Invalid episode count.')
    raw=base.to_dict(); records=[]; seen=set(); remaining=limit
    require(type(limit) is int and 0 <= limit <= MAX_MATCH_NODES, 'Invalid mapping limit.')
    for ep in episodes:
        exact(ep, ('id','scene','before','after','target_cost'), 'episode')
        eid=ep['id']
        require(isinstance(eid,str) and KEY.fullmatch(eid) and eid not in seen, 'Invalid or duplicate episode ID.')
        seen.add(eid)
        src=scene(ep['scene']); before=local_state(ep['before'],src[0]); after=local_state(ep['after'],src[0])
        require(bool(after-before), 'Episode must add a fact.')
        require(type(ep['target_cost']) is int and 1 <= ep['target_cost'] <= 1000000, 'Invalid target cost estimate.')
        # Every source entity must participate in the relational structure.
        require(len(src[0])==1 or all(any(e in (a,b) for a,_,b in src[1]) for e in src[0]), 'Source entity has no relational evidence.')
        maps,complete,expanded=mappings(src,target,remaining); remaining-=expanded
        variants={transition(before,after,m) for m in maps}
        record={'episode':eid,'complete':complete,'expanded':expanded,'mapping_count':len(maps),
                'distinct_transitions':len(variants),'example_mappings':maps[:4],
                'example_transitions':[dict(requires=list(p),adds=list(a),removes=list(d)) for p,a,d in sorted(variants)[:4]]}
        records.append(record)
        if not complete: record['status']='limit'; continue
        if not variants: record['status']='no_analogy'; continue
        if len(variants)!=1: record['status']='ambiguous'; continue
        p,a,d=next(iter(variants)); name=f'Analogy {eid}'
        if any(x.status=='excluded' and x.adds==frozenset(a) and x.removes==frozenset(d) for x in base.actions):
            record['status']='excluded'; continue
        if any(x['name']==name for x in raw['actions']): raise ValueError('Generated action name collision.')
        raw['actions'].append(dict(name=name,requires=list(p),adds=list(a),removes=list(d),cost=ep['target_cost'],conventional=False,status='unconfirmed'))
        record['status']='hypothesis'
    require(len(raw['actions'])<=MAX_ACTIONS,'Too many generated actions.')
    augmented=Problem.parse(raw)
    return dict(episodes=records,original=analyze(base),augmented=analyze(augmented),augmented_model=augmented.to_dict(),
                scope='Positive relational analogy with shared predicate meanings; effects inferred from supplied source snapshots. Transfer is not causal proof. All generated actions and target costs are hypotheses; no permission or real-world action verified.')


def review_assumptions(envelope):
    """Enumerate goal-preserving relaxations of explicitly declared soft conditions."""
    exact(envelope, ('assumption_review',), 'assumption envelope')
    obj=envelope['assumption_review']; exact(obj, ('problem','soft_goals'), 'assumption review')
    base=Problem.parse(obj['problem']); soft=obj['soft_goals']
    require(isinstance(soft,list) and len(soft)<=5,'At most five optional goal facts.')
    soft=sorted(facts(soft)); require(not base.goal & set(soft),'An original goal cannot be optional.')
    # Total work bound independent of number of candidates. Available actions only.
    rows=[]; exhausted=False
    budget=20000
    for n in range(len(soft)+1):
        for omitted in combinations(soft,n):
            raw=base.to_dict(); raw['goal']=sorted(base.goal | (set(soft)-set(omitted)))
            result=solve(Problem.parse(raw),limit=min(2000,budget)); budget-=result.expanded
            if result.status=='limit': exhausted=True
            rows.append(dict(relaxed=list(omitted),retained=sorted(set(soft)-set(omitted)),plan=result.to_dict()))
    feasible=[r for r in rows if r['plan']['status']=='solved']
    # Pareto relation: retain a superset of the preferences at no greater cost.
    frontier=[r for r in feasible if not any(set(q['relaxed'])<=set(r['relaxed']) and q['plan']['cost']<=r['plan']['cost'] and (q['relaxed']!=r['relaxed'] or q['plan']['cost']<r['plan']['cost']) for q in feasible)]
    return dict(original_goal=sorted(base.goal),all_conditions=rows[0],frontier=frontier,examined=rows,complete=not exhausted,
                scope='Only explicitly optional endpoint conditions are relaxed. Required goal, action prerequisites and exclusions stay intact. Alternatives are proposals for user review; no model is silently edited.')
