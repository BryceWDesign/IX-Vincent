"""Executable structural instrument transfer through inferred role bindings.

All operators/projections are authored, bounded and pure. Programs are induced
from observations only, and target bindings are not supplied by the caller.
"""
from collections import Counter
from functools import lru_cache
from itertools import permutations,product
import copy
import math

MAX_VALUE=1_000_000_000
MAX_ITEMS=32
MAX_FEATURES=8
MAX_PROGRAMS=300_000
OPS=("add","sub","mul","floor","mod","min","max","distance")
COMM={"add","mul","min","max","distance"}

def integer(x):
    if type(x) is not int or abs(x)>MAX_VALUE:raise ValueError("bounded integer required")
    return x

def bounded(x):return x if abs(x)<=MAX_VALUE else None

def vector_values(x):
    if not isinstance(x,list) or not 1<=len(x)<=MAX_ITEMS:raise ValueError("bounded nonempty list required")
    return [integer(v) for v in x]

def atom(x):
    if type(x) is int:return integer(x)
    if isinstance(x,str) and 1<=len(x)<=64:return x
    raise ValueError("invalid record atom")

def project(x):
    """Candidate feature vocabulary, not a supplied ground-truth role map."""
    out={}
    if isinstance(x,list):
        if not 1<=len(x)<=8:raise ValueError("record field count")
        for i,v in enumerate(x):
            tag=f"field:{i}"
            if type(v) is int:out[tag]=integer(v)
            elif isinstance(v,list) and 1<=len(v)<=MAX_ITEMS:
                z=[atom(a) for a in v];out[tag+":length"]=len(z);out[tag+":distinct"]=len(set(z))
                if all(type(a) is int for a in z):
                    out[tag+":sum"]=bounded(sum(z));out[tag+":first"]=z[0];out[tag+":last"]=z[-1]
            else:raise ValueError("record must contain integers or short integer/text sequences")
    elif isinstance(x,dict):
        kind=x.get("kind")
        if kind=="grid":
            if set(x)!={"kind","cells","offset"}:raise ValueError("invalid grid envelope")
            cells=x["cells"]
            if not isinstance(cells,list) or not 1<=len(cells)<=8:raise ValueError("grid row bound")
            vals=[vector_values(row) for row in cells]
            if len(vals[0])>8 or any(len(r)!=len(vals[0]) for r in vals):raise ValueError("rectangular grid required")
            flat=[v for row in vals for v in row]
            out={"grid:height":len(vals),"grid:width":len(vals[0]),"grid:sum":bounded(sum(flat)),
                 "grid:occupied":sum(v!=0 for v in flat),"grid:distinct":len(set(flat)),"grid:maximum":max(flat),"grid:offset":integer(x["offset"])}
        elif kind=="graph":
            if set(x)!={"kind","weights","edges","offset"}:raise ValueError("invalid graph envelope")
            weights=vector_values(x["weights"]);n=len(weights)
            es=x["edges"]
            if not isinstance(es,list) or len(es)>64:raise ValueError("edge bound")
            links=set();adj=[set() for i in weights]
            for e in es:
                if not isinstance(e,list) or len(e)!=2 or any(type(v) is not int or not 0<=v<n for v in e) or e[0]==e[1]:raise ValueError("invalid undirected edge")
                k=tuple(sorted(e))
                if k in links:raise ValueError("duplicate edge")
                a,b=k;links.add(k);adj[a].add(b);adj[b].add(a)
            unseen=set(range(n));nc=0
            while unseen:
                todo=[unseen.pop()];nc+=1
                while todo:
                    for v in adj[todo.pop()]&unseen:unseen.remove(v);todo.append(v)
            out={"graph:nodes":n,"graph:edges":len(links),"graph:weight_sum":bounded(sum(weights)),
                 "graph:components":nc,"graph:max_degree":max(map(len,adj)),"graph:max_weight":max(weights),"graph:offset":integer(x["offset"])}
        elif kind=="events":
            if set(x)!={"kind","events","offset"}:raise ValueError("invalid event envelope")
            es=x["events"]
            if not isinstance(es,list) or not 1<=len(es)<=MAX_ITEMS:raise ValueError("event count bound")
            rows=[]
            for e in es:
                if not isinstance(e,dict) or set(e)!={"time","value","category"}:raise ValueError("invalid event")
                rows.append((integer(e["time"]),integer(e["value"]),atom(e["category"])))
            times=[r[0] for r in rows];values=[r[1] for r in rows]
            out={"events:count":len(rows),"events:sum":bounded(sum(values)),"events:span":bounded(max(times)-min(times)),
                 "events:distinct":len({r[2] for r in rows}),"events:max":max(values),"events:min":min(values),"events:offset":integer(x["offset"])}
        else:raise ValueError("unknown structured input kind")
    else:raise ValueError("invalid structured input")
    if not 1<=len(out)<=MAX_FEATURES:raise ValueError("projection feature bound")
    return dict(sorted(out.items()))

def make(op,a,b):
    if op in COMM and a>b:a,b=b,a
    return (op,a,b)

def raw_eval(e,values):
    op=e[0]
    if op=="v":return values[e[1]]
    a=raw_eval(e[1],values);b=raw_eval(e[2],values)
    if a is None or b is None:return None
    if op=="add":return bounded(a+b)
    if op=="sub":return bounded(a-b)
    if op=="mul":return bounded(a*b)
    if op=="floor":return bounded(a//b) if b else None
    if op=="mod":return bounded(a%b) if b else None
    if op=="min":return min(a,b)
    if op=="max":return max(a,b)
    if op=="distance":return bounded(abs(a-b))
    raise ValueError("unknown operator")

@lru_cache(maxsize=400000)
def cost(e):return 0 if e[0]=="v" else 1+cost(e[1])+cost(e[2])

def leaves(e):return {e[1]} if e[0]=="v" else leaves(e[1])|leaves(e[2])

def rebind(e,mapping):
    if e[0]=="v":return ("v",mapping[e[1]])
    return make(e[0],rebind(e[1],mapping),rebind(e[2],mapping))

@lru_cache(maxsize=24)
def grammar(n,depth=2):
    if type(n) is not int or not 1<=n<=MAX_FEATURES or depth not in (1,2,3):raise ValueError("grammar bounds")
    vs=tuple(("v",i) for i in range(n))
    lv=[vs]
    for d in range(1,depth+1):
        rows=set()
        # Depth counts binary operations, restricted to single-leaf extensions.
        for a,b in product(lv[d-1],vs):
            for op in OPS:
                rows.add(make(op,a,b));rows.add(make(op,b,a))
                if len(rows)+sum(map(len,lv))>MAX_PROGRAMS:raise ValueError("grammar program bound")
        lv.append(tuple(sorted(rows)))
    return tuple(e for level in lv for e in level)

def rows(receipts):
    if not isinstance(receipts,list) or len(receipts)>64:raise ValueError("receipt count bound")
    out=[]
    for r in receipts:
        if not isinstance(r,dict) or set(r)!={"input","output"}:raise ValueError("receipt requires input and output")
        out.append((r["input"],integer(r["output"])))
    return out

def features(inputs,work):
    keys=None;values=[]
    for x in inputs:
        d=project(x);new=tuple(d);work["projection_calls"]+=1;work["projection_values"]+=len(d)
        if keys is None:keys=new
        if new!=keys:raise ValueError("inconsistent projection schema")
        values.append(tuple(d[k] for k in keys))
    return keys,values

def evaluate(e,v,work,phase):
    work[phase+"_evaluations"]+=1
    work[phase+"_node_evaluations"]+=2*cost(e)+1
    return raw_eval(e,v)

def fit(programs,vs,ys,work,phase):
    active=list(programs)
    for v,y in zip(vs,ys):
        active=[e for e in active if evaluate(e,v,work,phase)==y]
        if not active:break
    return tuple(active)

def predict(programs,queries,work):
    if not programs:return [{"full":None,"preferred":None} for q in queries]
    minimum=min(cost(e) for e in programs)
    out=[]
    for q in queries:
        r=[evaluate(e,q,work,"forecast") for e in programs]
        pref=[v for e,v in zip(programs,r) if cost(e)==minimum]
        def agree(p):return p[0] if p and p[0] is not None and all(v==p[0] for v in p) else None
        out.append({"full":agree(r),"preferred":agree(pref)})
    return out

def bound_prior(source_programs,n,work,mode="abstract",compose=False):
    prior=set()
    for e in source_programs:
        used=sorted(leaves(e))
        if mode=="exact":maps=({i:i for i in used},) if max(used)<n else ()
        elif mode=="abstract":maps=(dict(zip(used,p)) for p in permutations(range(n),len(used)))
        else:raise ValueError("unknown transfer mode")
        for mapping in maps:
            t=rebind(e,mapping);work["role_bindings"]+=1;prior.add(t)
            if len(prior)>MAX_PROGRAMS:raise ValueError("transfer candidate bound")
    if compose:
        # Apply learned instrument inside one additional operation with an unused role.
        start=tuple(sorted(prior))
        for t in start:
            used=leaves(t)
            for i in range(n):
                if i in used:continue
                v=("v",i)
                for op in OPS:
                    prior.add(make(op,t,v));prior.add(make(op,v,t));work["compositions"]+=2
                    if len(prior)>MAX_PROGRAMS:raise ValueError("transfer composition bound")
    return tuple(sorted(prior,key=lambda e:(cost(e),e)))

class Instrument:
    def __init__(self,receipts):
        source=rows(receipts)
        if not source:raise ValueError("source observations required")
        self.work=Counter();self.keys,vs=features([x for x,y in source],self.work)
        if len(self.keys)>4:raise ValueError("source feature maximum four")
        bank=grammar(len(self.keys),2);self.work["programs_considered"]+=len(bank)
        self.programs=fit(bank,vs,[y for x,y in source],self.work,"source_fit")
        self.receipts=copy.deepcopy(receipts)
    def forecast(self,queries):
        work=Counter();keys,vs=features(queries,work)
        if queries and keys!=self.keys:raise ValueError("source projection schema mismatch")
        return {"predictions":predict(self.programs,vs,work),"work":dict(work)}

def run_target(instrument,receipts,queries,mode="abstract",compose=False,fallback=False,depth=2):
    if mode not in ("abstract","exact","fresh"):raise ValueError("unknown transfer mode")
    if not isinstance(queries,list) or len(queries)>64:raise ValueError("query limit")
    evidence=rows(receipts)
    if not evidence and not queries:raise ValueError("target inputs required")
    work=Counter();keys,vals=features([x for x,y in evidence]+queries,work);vs=vals[:len(evidence)];test=vals[len(evidence):]
    if mode=="fresh":
        bank=grammar(len(keys),depth)
    else:
        if instrument is None:raise ValueError("source instrument required")
        if mode=="exact" and instrument.keys!=keys:bank=()
        else:bank=bound_prior(instrument.programs,len(keys),work,mode,compose)
    work["programs_considered"]+=len(bank)
    active=fit(bank,vs,[y for x,y in evidence],work,"target_fit");prior_count=len(active);adapted=False
    # Only if observed target receipts eliminate every prior candidate.
    if mode!="fresh" and not active and fallback:
        adapted=True;fresh=grammar(len(keys),depth);work["programs_considered"]+=len(fresh)
        active=fit(fresh,vs,[y for x,y in evidence],work,"fallback_fit")
    result=predict(active,test,work)
    return {"mode":mode,"compose":compose,"adapted":adapted,"keys":list(keys),"prior_fitting":prior_count,
            "active_count":len(active),"witnesses":[e for e in sorted(active,key=lambda e:(cost(e),e))[:6]],
            "predictions":result,"work":dict(work),
            "conditional_scope":"fresh bounded grammar" if mode=="fresh" or adapted else "source-prior conditional hypothesis"}

def challenge_probe(instrument,receipts,pool,compose=False):
    """Choose a potential counterexample using unlabeled feature novelty plus prior disagreement."""
    evidence=rows(receipts)
    if not isinstance(pool,list) or len(pool)>64:raise ValueError("eligible input limit")
    if not pool:return None
    work=Counter();keys,vs=features([x for x,y in evidence]+pool,work)
    known=vs[:len(evidence)];eligible=vs[len(evidence):]
    bank=bound_prior(instrument.programs,len(keys),work,"abstract",compose)
    work["programs_considered"]+=len(bank)
    active=fit(bank,known,[y for x,y in evidence],work,"probe_fit")
    # Exact candidates retained for receipt compatibility. Sampling only for priority.
    if len(active)>128:
        committee=tuple(active[i*(len(active)-1)//127] for i in range(128))
    else:committee=active
    signs=lambda n: None if n is None else -1 if n<0 else 1 if n>0 else 0
    best=None
    for i,v in enumerate(eligible):
        if any(pool[i]==x for x,y in evidence):continue
        unseen_sign=0;outside_range=0;distance=0
        for j,x in enumerate(v):
            vals=[r[j] for r in known if r[j] is not None]
            if x is None or not vals:continue
            unseen_sign+=signs(x) not in {signs(y) for y in vals}
            low,high=min(vals),max(vals)
            delta=max(low-x,x-high,0)
            outside_range+=delta>0
            distance+=min(100000,1000*delta//max(1,high-low))
        outputs=Counter(evaluate(e,v,work,"probe_disagreement") for e in committee)
        n=len(committee);disagree=(n*n-sum(k*k for k in outputs.values()))*1000000//(n*n) if n else 0
        rank=(unseen_sign,outside_range,disagree,distance,-i)
        if best is None or rank>best[0]:best=(rank,i)
    if best is None:return None
    rank,i=best
    return {"index":i,"input":copy.deepcopy(pool[i]),"new_sign_features":rank[0],"outside_range_features":rank[1],
            "committee_disagreement":rank[2],"scaled_distance":rank[3],"work":dict(work),
            "scope":"Novelty-first unlabeled probe; no claimed label or verification."}

def investigate_transfer_learning(model):
    m=model.get("knowledge_transfer") if isinstance(model,dict) else None
    if not isinstance(m,dict) or set(m)-{"source","target","queries","eligible","compose","fallback","depth"}:raise ValueError("invalid knowledge transfer envelope")
    src=Instrument(m.get("source",[]));receipts=m.get("target",[]);q=m.get("queries",[])
    compose=m.get("compose",False);fallback=m.get("fallback",True);depth=m.get("depth",2)
    if type(compose) is not bool or type(fallback) is not bool:raise ValueError("boolean transfer flags required")
    return {"source":{"program_count":len(src.programs),"witnesses":src.programs[:6],"work":dict(src.work),"keys":src.keys},
            "transfer":run_target(src,receipts,q,"abstract",compose,fallback,depth),
            "fresh":run_target(None,receipts,q,"fresh",False,False,depth),
            "next_probe":challenge_probe(src,receipts,m.get("eligible",[]),compose),
            "scope":"Learned executable program and inferred role bindings; source priors can be wrong. Fresh and transfer candidates use declared feature and operator vocabularies."}

def lab():
    r=[{"input":[a,b,c],"output":(a+b)//c} for a,b,c in [(8,7,3),(4,2,3),(-5,4,2),(17,-5,4),(7,11,5),(-6,-9,2),(20,1,3),(3,2,7)]]
    # Source function is learned from r. Target projected roles remain unsupplied.
    target=[{"input":[3,8,7],"output":5},{"input":[2,-5,4],"output":-1},{"input":[7,3,2],"output":0}]
    return {"knowledge_transfer":{"source":r,"target":target,"queries":[[5,7,11],[3,20,1]],"fallback":True}}
