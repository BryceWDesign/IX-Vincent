"""Bounded representation reconstruction and reusable Boolean instruments.

No arbitrary code execution, oracle access, or automatic real-world action.
All channels and the expression grammar are declared; labels arrive as observations.
"""
from functools import lru_cache
from itertools import product
import re

OPS = ('and', 'or', 'xor')
NAME = re.compile(r'[A-Za-z][A-Za-z0-9_]{0,31}\Z')


def domain(n):
    return tuple(product((0, 1), repeat=n))


def evaluate(expr, row):
    """Evaluate a validated expression tuple, without Python eval."""
    op = expr[0]
    if op == 'var': return row[expr[1]]
    if op == 'const': return expr[1]
    if op == 'not': return 1 ^ evaluate(expr[1], row)
    a, b = evaluate(expr[1], row), evaluate(expr[2], row)
    return {'and': a & b, 'or': a | b, 'xor': a ^ b}[op]


def validate_expr(expr, n, budget=3):
    if not isinstance(expr, (tuple, list)) or not expr or budget < 0:
        raise ValueError('Invalid or oversized instrument expression.')
    op = expr[0]
    if op in ('var', 'const') and len(expr) == 2 and type(expr[1]) is int:
        if 0 <= expr[1] < (n if op == 'var' else 2): return (op, expr[1]), 0
    if op == 'not' and len(expr) == 2 and budget >= 1:
        a, ca = validate_expr(expr[1], n, budget-1)
        return (op, a), ca+1
    if op in OPS and len(expr) == 3 and budget >= 1:
        a, ca = validate_expr(expr[1], n, budget-1)
        b, cb = validate_expr(expr[2], n, budget-1-ca)
        return (op, a, b), ca+cb+1
    raise ValueError('Invalid instrument expression.')


@lru_cache(maxsize=8)
def grammar(n, max_ops=3):
    """Enumerate truth functions with shortest expression witnesses by operator count.

    Semantic deduplication is exact on the complete declared binary input domain.
    """
    if not 1 <= n <= 4 or not 0 <= max_ops <= 3: raise ValueError('Grammar bounds exceeded.')
    rows = domain(n)
    full = (1 << len(rows))-1
    seen = {0: (('const', 0), 0), full: (('const', 1), 0)}
    for i in range(n):
        m = sum(r[i] << j for j, r in enumerate(rows))
        seen[m] = (('var', i), 0)
    levels = [list(seen)]
    for cost in range(1, max_ops+1):
        added = []
        def put(mask, expr):
            if mask not in seen:
                seen[mask] = (expr, cost)
                added.append(mask)
        for a in levels[cost-1]: put(full ^ a, ('not', seen[a][0]))
        for k in range(cost):
            for a in levels[k]:
                for b in levels[cost-1-k]:
                    for op, mask in zip(OPS, (a & b, a | b, a ^ b)):
                        put(mask, (op, seen[a][0], seen[b][0]))
        levels.append(added)
    return tuple((mask, expr, cost) for mask, (expr, cost) in sorted(seen.items()))


def _channels(xs):
    if not isinstance(xs, list) or not 1 <= len(xs) <= 4 or any(not isinstance(x, str) or not NAME.fullmatch(x) for x in xs) or len(set(xs)) != len(xs):
        raise ValueError('Provide 1–4 distinct channel identifiers.')
    return tuple(xs)


def _rows(xs, n):
    if not isinstance(xs, list) or len(xs) > 16: raise ValueError('Expected at most 16 binary rows.')
    out = []
    for x in xs:
        if not isinstance(x, (list, tuple)) or len(x) != n or any(type(v) is not int or v not in (0, 1) for v in x):
            raise ValueError('Rows must contain exactly one binary integer per channel.')
        out.append(tuple(x))
    if len(set(out)) != len(out): raise ValueError('Duplicate rows.')
    return out


def _observations(xs, n):
    if not isinstance(xs, list) or len(xs) > 16 or any(not isinstance(x, dict) or set(x) != {'x', 'y'} or type(x['y']) is not int or x['y'] not in (0, 1) for x in xs):
        raise ValueError('Expected at most 16 observations with x and binary y.')
    rows = _rows([x['x'] for x in xs], n)
    return dict(zip(rows, (x['y'] for x in xs)))


def _render(e, channels):
    if e[0] == 'var': return channels[e[1]]
    if e[0] == 'const': return str(e[1])
    if e[0] == 'not': return f'NOT({_render(e[1], channels)})'
    return f'({_render(e[1], channels)} {e[0].upper()} {_render(e[2], channels)})'


def _survivors(g, obs, index):
    return [h for h in g if all((h[0] >> index[r]) & 1 == y for r, y in obs.items())]


def investigate(model):
    """Infer expressions, diagnose narrow representation, request informative evidence.

    Predictions use all surviving functions, never only the simplest class.
    Audit labels are NOT used in synthesis or inquiry selection.
    """
    if not isinstance(model, dict) or not isinstance(model.get('independence'), dict): raise ValueError('Expected independence model.')
    m = model['independence']; channels = _channels(m.get('channels')); n = len(channels)
    primary = m.get('primary', [channels[0]])
    if not isinstance(primary, list) or not primary or any(x not in channels for x in primary) or len(set(primary)) != len(primary): raise ValueError('Invalid primary channels.')
    obs = _observations(m.get('observations', []), n)
    audit = _observations(m.get('audit', []), n)
    if set(obs) & set(audit): raise ValueError('Audit must be disjoint from training observations.')
    rows = domain(n); idx = {r:i for i,r in enumerate(rows)}
    pool = _rows(m.get('eligible', [list(r) for r in rows]), n)
    # Audit rows are held out even if eligible was supplied incorrectly.
    pool = [r for r in pool if r not in obs and r not in audit]
    g = grammar(n)
    surviving = _survivors(g, obs, idx)
    # Narrow representation: all Boolean functions of primary channels, not just literals.
    # Check if projected evidence conflicts even with an unrestricted primary-only table.
    pidx = [channels.index(x) for x in primary]
    groups = {}
    narrow_conflicts = []
    for r, y in obs.items():
        key = tuple(r[i] for i in pidx)
        if key in groups and groups[key] != y: narrow_conflicts.append(list(key))
        groups[key] = y
    stage = ('inconsistent_full_grammar' if not surviving else
             'reconstruct_primary' if narrow_conflicts else 'primary_not_falsified')
    pred = []
    for r in rows:
        votes = {((h[0] >> idx[r]) & 1) for h in surviving}
        pred.append({'x':list(r),'y': next(iter(votes)) if len(votes)==1 else None})
    focus = _rows(m.get('focus', []), n)
    inquiry = None
    if surviving:
        choices = []
        for r in pool:
            ones = sum((h[0] >> idx[r]) & 1 for h in surviving)
            gain = min(ones, len(surviving)-ones)
            if gain:
                # Objective-focused expected resolution, under a uniform *hypothesis* weighting.
                # Unlabeled focus rows are supplied; their outcomes are not accessible.
                utility = 0
                if focus:
                    for bit in (0,1):
                        part=[h for h in surviving if (h[0] >> idx[r]) & 1 == bit]
                        resolved=sum(len({(h[0] >> idx[f]) & 1 for h in part})==1 for f in focus)
                        utility+=len(part)*resolved
                choices.append((utility, gain, r, ones))
        if choices:
            utility, gain, r, ones = min(choices, key=lambda x:(-x[0],-x[1],x[2]))
            inquiry = {'x':list(r),'worst_case_eliminated':gain,'yes':ones,'no':len(surviving)-ones}
            if focus: inquiry['expected_resolved_focus_numerator']=utility; inquiry['expected_resolved_focus_denominator']=len(surviving)
    unique = surviving[0] if len(surviving)==1 else None
    candidate = {'expression':unique[1], 'text':_render(unique[1],channels), 'operator_count':unique[2]} if unique else None
    audit_report = {'count':len(audit),'correct':0,'incorrect':0,'abstained':0}
    predictions = {tuple(p['x']):p['y'] for p in pred}
    for r,y in audit.items():
        v = predictions[r]
        audit_report['abstained' if v is None else 'correct' if v==y else 'incorrect'] += 1
    # Contradictory external audit withdraws ALL inferred predictions until reviewed.
    # Observed labels remain evidence, but no learned instrument is issued.
    contradicted = audit_report['incorrect'] > 0
    if contradicted:
        stage = 'audit_contradiction'
        for p in pred:
            if tuple(p['x']) not in obs: p['y'] = None
        candidate = None; inquiry = None
    instrument = None
    # Require complete independently supplied audit of all unobserved domain points.
    if unique and not contradicted and audit and len(obs)+len(audit)==len(rows):
        instrument = {'channels':list(channels),'expression':unique[1], 'scope':'complete declared finite domain audit; not a real-world guarantee'}
    return {'stage':stage,'narrow_conflicts':narrow_conflicts,'grammar_functions':len(g), 'surviving_functions':len(surviving),'candidate':candidate,'predictions':pred,'next_inquiry':inquiry,'audit':audit_report,'instrument':instrument,'scope':'Only declared binary channels and expressions of at most three Boolean operators; missing variables, noise and changing laws may invalidate predictions.'}


def transfer_instrument(instrument, model, mapping):
    """Apply an acquired expression as a fallible prior under an explicit channel mapping.

    Never promote the prior to a verified target-domain rule; independently infer target.
    """
    src = _channels(instrument.get('channels')); m=model['independence']; dst=_channels(m.get('channels'))
    expr,_ = validate_expr(instrument.get('expression'),len(src))
    if not isinstance(mapping,dict) or set(mapping)!=set(src) or any(v not in dst for v in mapping.values()) or len(set(mapping.values()))!=len(src): raise ValueError('Mapping must be explicit and injective.')
    order=[dst.index(mapping[c]) for c in src]
    def guess(row): return evaluate(expr,tuple(row[i] for i in order))
    obs=_observations(m.get('observations',[]),len(dst)); audit=_observations(m.get('audit',[]),len(dst))
    report=investigate(model)
    conflicts=[list(r) for r,y in sorted({**obs,**audit}.items()) if guess(r)!=y]
    inferred=report['predictions']
    disagreements=[p['x'] for p in inferred if p['y'] is not None and p['y']!=guess(p['x'])]
    state='rejected' if conflicts or disagreements else 'consistent_not_verified'
    if state!='rejected' and report['instrument'] is not None and all(guess(p['x'])==p['y'] for p in inferred): state='verified_within_target_domain'
    return {'prior_status':state,'conflicts':conflicts,'inferred_disagreements':disagreements,'prior_predictions':[{'x':list(r),'y':guess(r)} for r in domain(len(dst))] if state!='rejected' else [],'target':report}


def lab():
    return {'independence':{'channels':['fit','dry','load'],'primary':['fit'], 'observations':[{'x':[0,0,0],'y':0},{'x':[1,0,0],'y':0},{'x':[1,1,0],'y':1}], 'eligible': [list(r) for r in domain(3)], 'audit':[]}}


def observe(model, row, label):
    import copy
    obj=copy.deepcopy(model)
    m=obj['independence']; n=len(_channels(m.get('channels')))
    r=_rows([row],n)[0]
    if type(label) is not int or label not in (0,1): raise ValueError('Label must be 0 or 1.')
    obs=_observations(m.get('observations',[]),n)
    if r in obs: raise ValueError('Existing observation; edit the original evidence explicitly.')
    if r in _observations(m.get('audit',[]),n): raise ValueError('Audit row cannot be added to training.')
    m.setdefault('observations',[]).append({'x':list(r),'y':label})
    return obj


def experiment(model, observer, budget):
    """Closed-loop acquisition from an explicitly supplied observational callback.

    Observer is a trusted Python caller's test fixture, not an action generator.
    It is invoked only for declared eligible rows, and only within the budget.
    """
    import copy
    if type(budget) is not int or not 0 <= budget <= 16: raise ValueError('Budget must be 0–16.')
    obj=copy.deepcopy(model); trace=[]
    for _ in range(budget):
        report=investigate(obj); inquiry=report['next_inquiry']
        if inquiry is None: break
        row=inquiry['x']; y=observer(tuple(row))
        obj=observe(obj,row,y)
        trace.append({'inquiry':inquiry,'observed':y})
    return {'model':obj,'trace':trace,'report':investigate(obj)}
