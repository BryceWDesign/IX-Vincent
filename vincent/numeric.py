"""Evidence-driven bounded numerical abstraction; pure integer data, no eval.

A learner works backward from a desired observed label vector. It constructs
candidate representations with sequence lenses/reductions and binary
compositions, then solves for a small integer affine residual from evidence.
All fitting behaviors are retained on the declared interrogation domain.
No source code generation, external inference or automatic action execution.
"""
from collections import Counter, defaultdict
from dataclasses import dataclass
from functools import reduce
from math import gcd, lcm, prod
import copy

MAX_INPUT=10_000
MAX_VALUE=1_000_000_000
MAX_LENGTH=16
MAX_OBSERVATIONS=64
MAX_ROWS=160
SCALES=(-4,-3,-2,-1,1,2,3,4)
OFFSET=64
SCOPE=('Finite integer grammar and supplied evidence only; conditional forecasts, not proven universal laws. '
       'Preferred forecasts use the shortest witnesses; full-consensus forecasts require all fitting behaviors to agree. '
       'No external tool or physical action is performed.')

def integer(v,limit=MAX_VALUE):
    if type(v) is not int or abs(v)>limit:raise ValueError('Expected a bounded integer.')
    return v

def sequence(xs):
    if not isinstance(xs,(list,tuple)) or not 1<=len(xs)<=MAX_LENGTH:raise ValueError('Expected 1–16 integers.')
    return tuple(integer(x,MAX_INPUT) for x in xs)

def points(xs):
    if not isinstance(xs,list) or len(xs)>MAX_OBSERVATIONS:raise ValueError('Expected at most 64 input rows.')
    result=[sequence(x) for x in xs]
    if len(set(result))!=len(result):raise ValueError('Duplicate input rows.')
    return result

def labels(xs):
    if not isinstance(xs,list) or len(xs)>MAX_OBSERVATIONS:raise ValueError('Expected at most 64 observations.')
    out={};conflicts=[]
    for o in xs:
        if not isinstance(o,dict) or set(o)!={'x','y'}:raise ValueError('Each observation requires x and y.')
        x,y=sequence(o['x']),integer(o['y'])
        if x in out and out[x]!=y:conflicts.append(x)
        else:out[x]=y
    return out,sorted(set(conflicts))

def bounded(v):
    return v if type(v) is int and abs(v)<=MAX_VALUE else None

def reduce_row(x,r):
    if r=='length':return len(x)
    if not x:return None
    if r=='first':return x[0]
    if r=='last':return x[-1]
    if r=='second':return x[1] if len(x)>1 else None
    if r=='third':return x[2] if len(x)>2 else None
    if r=='sum':return bounded(sum(x))
    if r=='product':return bounded(prod(x))
    if r=='minimum':return min(x)
    if r=='maximum':return max(x)
    if r=='gcd':return reduce(gcd,x)
    if r=='lcm':return bounded(reduce(lcm,x))
    if r=='zeros':return x.count(0)
    if r=='positive':return sum(v>0 for v in x)
    if r=='negative':return sum(v<0 for v in x)
    if r=='even':return sum(v%2==0 for v in x)
    raise ValueError('Unknown reduction.')

def lens(x,name):
    if name=='raw':return x
    if name=='unique':return tuple(dict.fromkeys(x))
    if name=='abs':return tuple(map(abs,x))
    if name=='gaps':return tuple(b-a for a,b in zip(x,x[1:]))
    if name=='abs_gaps':return tuple(abs(b-a) for a,b in zip(x,x[1:]))
    if name=='runs':return tuple(v for i,v in enumerate(x) if i==0 or v!=x[i-1])
    if name=='sorted':return tuple(sorted(x))
    raise ValueError('Unknown lens.')

# A declared vocabulary. These are ingredients, not complete per-task rules.
REDUCTIONS={
    'raw':('first','last','second','third','length','sum','product','minimum','maximum','gcd','lcm','zeros','positive','negative','even'),
    'unique':('length','sum','product'),
    'abs':('sum','minimum','maximum'),
    'gaps':('first','last','sum','minimum','maximum','zeros','positive','negative','gcd'),
    'abs_gaps':('sum','maximum','gcd'),
    'runs':('length','sum'),
    'sorted':('second','third'),
}
OPS=('add','sub','multiply','min','max','gcd','mod','floor_div','lt','eq','abs_diff')
COMMUTATIVE={'add','multiply','min','max','gcd','eq','abs_diff'}

def combine(op,a,b):
    if a is None or b is None:return None
    if op=='add':return bounded(a+b)
    if op=='sub':return bounded(a-b)
    if op=='multiply':return bounded(a*b)
    if op=='min':return min(a,b)
    if op=='max':return max(a,b)
    if op=='gcd':return gcd(a,b)
    if op=='mod':return a%b if b else None
    if op=='floor_div':return a//b if b else None
    if op=='lt':return int(a<b)
    if op=='eq':return int(a==b)
    if op=='abs_diff':return bounded(abs(a-b))
    raise ValueError('Unknown operation.')

@dataclass(frozen=True)
class Feature:
    name:str
    cost:int
    tier:int
    vector:tuple

def make_features(domain):
    lenses={n:[lens(x,n) for x in domain] for n in REDUCTIONS}
    features=[]
    for name,rs in REDUCTIONS.items():
        for r in rs:
            # Raw positional models are the narrow diagnostic vocabulary.
            tier=0 if name=='raw' and r in ('first','last','second','third') else 1 if name=='raw' else 2
            cost=1 if tier==0 else 2 if tier==1 else 3
            features.append(Feature(f'{r}({name})',cost,tier,tuple(reduce_row(x,r) for x in lenses[name])))
    return features

def fit_scales(train,ys):
    """Solve y = scale*x + offset from observed equality constraints.
    Exact integer arithmetic; no candidate is chosen using target labels."""
    if any(x is None for x in train):return ()
    a,y=train[0],ys[0]
    j=next((i for i,b in enumerate(train) if b!=a),None)
    if j is not None:
        delta=train[j]-a; target=ys[j]-y
        if target%delta:return ()
        s=target//delta
        if s not in SCALES:return ()
        opts=(s,)
    else:
        if any(t!=y for t in ys):return ()
        opts=SCALES
    result=[]
    for scale in opts:
        shift=y-scale*a
        if abs(shift)<=OFFSET and all(scale*x+shift==t for x,t in zip(train,ys)):
            result.append((scale,shift))
    return tuple(result)

def affine_text(name,a,b):
    v=name if a==1 else f'({a} * {name})'
    return v if not b else f'({v} + {b})'

def fit(domain,train_count,ys):
    """Enumerate the finite declared hypothesis grammar, with residual solving.

    Behavior compression is valid only on this declared input set, and the
    catalog is rebuilt for any new input; the shortest witness is NOT stored
    as an unrestricted reusable law. Undefined target values remain rivals.
    """
    features=make_features(domain);fitting={};work=Counter();n=train_count
    # Keep representatives and best scores by minimum allowed tier, preserving
    # separate narrow/expanded comparisons even for equal behaviors.
    def put(vec,name,cost,tier):
        item=fitting.setdefault(vec,{})
        old=item.get(tier)
        if old is None or (cost,name)<old:item[tier]=(cost,name)
        work['fitting_expressions']+=1
    def try_expression(name,cost,tier,train,rest):
        work['base_expressions']+=1
        fits=fit_scales(train,ys)
        if not fits:return
        tail=rest()
        for a,b in fits:
            v=tuple(ys)+tuple(bounded(a*x+b) if x is not None else None for x in tail)
            put(v,affine_text(name,a,b),cost+(a!=1)+(b!=0),tier)
    if len(set(ys))==1:
        # Constant is fitted from observations, not an unrestricted guess.
        put((ys[0],)*len(domain),str(ys[0]),2,0)
    # All single-feature and two-feature integer combinations. Skip undefined
    # training operands: any composed expression would be undefined as well.
    available=[f for f in features if all(v is not None for v in f.vector[:n])]
    for f in available:
        try_expression(f.name,f.cost,f.tier,f.vector[:n],lambda f=f:f.vector[n:])
    for i,f in enumerate(available):
        for j,g in enumerate(available):
            for op in OPS:
                if op in COMMUTATIVE and j<i:continue
                tv=tuple(combine(op,x,y) for x,y in zip(f.vector[:n],g.vector[:n]))
                try_expression(f'{op}({f.name}, {g.name})',f.cost+g.cost+1,max(f.tier,g.tier),tv,
                    lambda f=f,g=g,op=op:tuple(combine(op,x,y) for x,y in zip(f.vector[n:],g.vector[n:])))
    return fitting,dict(work)

def best_witness(tiers,limit=2):
    return min((row for tier,row in tiers.items() if tier<=limit),default=None)

def behaviors(fitting,limit=2):
    return {v:w for v,ts in fitting.items() if (w:=best_witness(ts,limit)) is not None}

def agreement(values):
    s=set(values)
    return next(iter(s)) if len(s)==1 and None not in s else None

def predict(bank,idx):
    if not bank:return None,None
    minimum=min(w[0] for w in bank.values())
    return agreement(v[idx] for v in bank),agreement(v[idx] for v,w in bank.items() if w[0]==minimum)

def choose_query(bank,index,eligible,targets):
    """Objective resolution under uniform projected behaviors, then worst-case elimination.

    Equal behavior vectors on the legal inquiry/target domain get one vote,
    regardless of how many expression spellings or audit inputs distinguish them.
    Undefined hypotheses are compatible with every possible measurement and
    must not be assumed eliminated by a valid host observation.
    """
    if not bank:return None
    ordered=list(dict.fromkeys([*eligible,*targets]))
    if not ordered:return None
    projection={tuple(v[index[x]] for x in ordered) for v in bank}
    pidx={x:i for i,x in enumerate(ordered)}
    choices=[]
    for x in eligible:
        col=pidx[x]; parts=defaultdict(set);missing=set()
        for v in projection:
            if v[col] is None:missing.add(v)
            else:parts[v[col]].add(v)
        if len(parts)<2:continue
        gain=len(projection)-max(len(part|missing) for part in parts.values())
        if not gain:continue
        resolutions=[(len(part),sum(agreement(v[pidx[t]] for v in part|missing) is not None for t in targets)) for part in parts.values()]
        objective=min(n for _,n in resolutions)
        utility=sum(weight*n for weight,n in resolutions)
        choices.append((gain,objective,utility,x,len(parts),len(projection)))
    if not choices:return None
    gain,objective,utility,x,parts,count=min(choices,key=lambda r:(-r[2],-r[0],-r[1],r[3]))
    return {'x':list(x),'worst_case_eliminated':gain,'worst_case_resolved_targets':objective,'objective_utility_numerator':utility,'objective_utility_denominator':count,'distinct_defined_outputs':parts,'projected_behaviors':count}

def _investigate_numeric(model):
    if not isinstance(model,dict) or set(model)!={'numeric'} or not isinstance(model['numeric'],dict):raise ValueError('Expected a numeric model.')
    m=model['numeric']
    if set(m)-{'observations','queries','eligible','audit'}:raise ValueError('Unexpected numeric model fields.')
    obs,conflicts=labels(m.get('observations',[]));audit,audit_conflicts=labels(m.get('audit',[]))
    queries=points(m.get('queries',[]));eligible=points(m.get('eligible',[]))
    if set(obs)&set(audit) or set(eligible)&set(audit) or audit_conflicts:raise ValueError('Audit inputs must be disjoint from observations and eligible pool, with consistent labels.')
    eligible=[x for x in eligible if x not in obs and x not in queries]
    domain=list(dict.fromkeys([*obs,*queries,*eligible,*audit]))
    if len(domain)>MAX_ROWS:raise ValueError('Total input domain exceeds 160 rows.')
    index={x:i for i,x in enumerate(domain)}
    if conflicts or not obs:
        bank={};fitting={};work={}
        stage='contradictory_observations' if conflicts else 'insufficient_observations'
    else:
        fitting,work=fit(domain,len(obs),list(obs.values()))
        bank=behaviors(fitting)
        stage='no_fitting_rule' if not bank else 'representation_expanded' if not behaviors(fitting,0) else 'positional_possible'
    narrow=behaviors(fitting,0);aggregate=behaviors(fitting,1)
    rows=[]
    for x in queries:
        full,preferred=predict(bank,index[x])
        _,p0=predict(narrow,index[x]);_,p1=predict(aggregate,index[x])
        rows.append({'x':list(x),'full':full,'preferred':preferred,'positional_preferred':p0,'aggregate_preferred':p1,'observed':False})
        if x in obs and not conflicts:
            rows[-1].update(full=obs[x],preferred=obs[x],positional_preferred=obs[x],aggregate_preferred=obs[x],observed=True)
    score={method:{'correct':0,'wrong':0,'withheld':0} for method in ('full','preferred')}
    for x,y in audit.items():
        vals=predict(bank,index[x])
        for method,v in zip(score,vals):score[method]['withheld' if v is None else 'correct' if v==y else 'wrong']+=1
    contradicted=bool(score['full']['wrong'] or score['preferred']['wrong'])
    # A direct withheld challenge can refute every surviving expression even
    # when prediction consensus was absent. Do not use audit to select a winner.
    if audit and bank:
        compatible=any(all(v[index[x]]==y for x,y in audit.items()) for v in bank)
        contradicted|=not compatible
    minimum=min((w[0] for w in bank.values()),default=None)
    examples=sorted({(cost,name) for cost,name in bank.values()})[:8]
    # Keep the raw pre-audit results separate from the operational readout.
    before=[dict(r) for r in rows]
    inquiry=None
    if contradicted:
        stage='audit_contradiction'
        for r in rows:
            if not r['observed']:r.update(full=None,preferred=None,positional_preferred=None,aggregate_preferred=None)
    elif not conflicts:
        inquiry=choose_query(bank,index,eligible,[x for x in queries if x not in obs])
    return {'stage':stage,'observations':len(obs),'conflicting_inputs':[list(x) for x in conflicts],
            'distinct_behaviors':len(bank),'positional_behaviors':len(narrow),'aggregate_behaviors':len(aggregate),
            'minimum_cost':minimum,'witnesses':[{'cost':c,'expression':n} for c,n in examples],
            'predictions':rows,'pre_audit_predictions':before,'next_inquiry':inquiry,
            'audit':{'count':len(audit),'pre_audit_scores':score,'withdrawn':contradicted},
            'work':work,'scope':SCOPE}

def investigate_numeric(model):
    """Optional explicitly source-scoped evidence model.

    Unlabeled observations are user assertions and remain conditional. With
    a declared source policy, use only calibrated sources that are isolated
    in the declared provenance grouping. Correlated replicas do not become
    independent calibration by duplication. This is a conservative host-
    declaration policy, not an inference of actual independence or truth.
    """
    if not isinstance(model,dict) or set(model)!={'numeric'} or not isinstance(model['numeric'],dict):
        raise ValueError('Expected a numeric model.')
    m=model['numeric']
    if 'sources' not in m:return _investigate_numeric(model)
    policy=m['sources']
    def identifier(v):
        return isinstance(v,str) and 1<=len(v)<=64 and all(c.isascii() and (c.isalnum() or c in '_-.') for c in v)
    if not isinstance(policy,dict) or not 1<=len(policy)<=16:raise ValueError('Expected 1–16 declared source policies.')
    groups=Counter()
    for name,info in policy.items():
        if not identifier(name) or not isinstance(info,dict) or set(info)!={'group','calibrated'} or not identifier(info['group']) or type(info['calibrated']) is not bool:
            raise ValueError('Each source needs a provenance group and declared calibration Boolean.')
        groups[info['group']]+=1
    admitted={name for name,p in policy.items() if p['calibrated'] and groups[p['group']]==1}
    observations=m.get('observations',[])
    if not isinstance(observations,list) or len(observations)>MAX_OBSERVATIONS:raise ValueError('Expected at most 64 observations.')
    accepted=[];ignored=[]
    for row in observations:
        if not isinstance(row,dict) or set(row)!={'x','y','source'} or not isinstance(row['source'],str) or row['source'] not in policy:raise ValueError('Each source-scoped observation needs a declared source, x and y.')
        x=sequence(row['x']);y=integer(row['y'])
        (accepted if row['source'] in admitted else ignored).append({'x':list(x),'y':y,'source':row['source']})
    normalized={k:copy.deepcopy(v) for k,v in m.items() if k!='sources'}
    normalized['observations']=[{'x':r['x'],'y':r['y']} for r in accepted]
    # Even ignored-source observations may not overlap the held-out audit.
    audit,_=labels(m.get('audit',[]))
    if any(tuple(row['x']) in audit for row in ignored):raise ValueError('Audit cannot overlap a source observation.')
    report=_investigate_numeric({'numeric':normalized})
    if not accepted:
        report['stage']='no_isolated_calibrated_observation'
        report['next_inquiry']=None
    report['source_review']={'admitted_source_ids':sorted(admitted),'accepted_observations':len(accepted),'ignored_observations':len(ignored),
        'ignored_receipts':ignored,'actual_calibration_or_independence_verified':False,
        'policy':'Only individually isolated declared-calibrated source groups admit training evidence; common-group replicas and undeclared calibration are excluded. A false isolated calibration declaration can still corrupt inference.'}
    report['scope']+=' Source calibration and groups are supplied declarations, not verified authority.'
    return report

def add_numeric_observation(model,x,y,source=None):
    x=sequence(x);y=integer(y)
    obj=copy.deepcopy(model);m=obj['numeric']
    # Audit partitions stay sealed. Contradictory observations are retained,
    # causing quarantine rather than silently overwritten.
    if m.get('audit'):raise ValueError('This training epoch is sealed by held-out audit. Start a fresh model with new observations.')
    row={'x':list(x),'y':y}
    if 'sources' in m:
        if not isinstance(source,str) or source not in m['sources']:raise ValueError('Name a declared source for this observation.')
        row['source']=source
    elif source is not None:raise ValueError('Declare a source policy in the model first.')
    m.setdefault('observations',[]).append(row)
    m['eligible']=[r for r in m.get('eligible',[]) if tuple(r)!=x]
    investigate_numeric(obj)
    return obj

def lab():
    # Synthetic demonstrations only. Two equally sized rows with different
    # repetitions motivate a non-positional representation.
    return {'numeric':{'observations':[{'x':[1,2,1],'y':2},{'x':[1,1,1],'y':1},{'x':[1,2,3],'y':3}],
                       'queries':[[8,8,2,2],[4,1,9,1],[7,7,7,7]],
                       'eligible':[[2,2],[2,3],[3,9,9,3],[8,3,8,3],[0,0,1,1,2],[1,2,3,4]]}}
