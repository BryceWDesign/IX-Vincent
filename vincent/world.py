"""Opaque relational transition induction with a monitored per-action evidence epoch.

The environment owns observations. The learner neither executes external actions
nor knows a simulator rule. It induces sparse guarded assignments in a finite
grammar and retains all matching alternatives, with distinct preferred output.
"""
from collections import Counter,deque
from dataclasses import dataclass
from itertools import combinations, permutations
import copy
import json
import re

MAX=1_000_000
MAX_FIELDS=4
MAX_ENTITIES=12
MAX_RECEIPTS=80
MIN_RECEIPTS=3
ID=re.compile(r"^[A-Za-z0-9_.:-]{1,64}$")

def identifier(x):
    if not isinstance(x,str) or not ID.fullmatch(x):raise ValueError("invalid opaque identifier")
    return x

def number(x):
    if type(x) is not int or abs(x)>MAX:raise ValueError("bounded integer required")
    return x

def state(s):
    if not isinstance(s,dict) or not 2<=len(s)<=MAX_ENTITIES:raise ValueError("2..12 entities required")
    out={};fields=None
    for k,v in sorted(s.items()):
        identifier(k)
        if not isinstance(v,dict) or not 1<=len(v)<=MAX_FIELDS:raise ValueError("1..4 fields required")
        current=tuple(sorted(v))
        if fields is None:fields=current
        if fields!=current:raise ValueError("same fields required for every entity")
        out[k]={identifier(f):number(v[f]) for f in current}
    return out

def query(q):
    if not isinstance(q,dict) or set(q)!={"state","action"}:raise ValueError("query requires state and action")
    s=state(q["state"]);a=q["action"]
    if not isinstance(a,list) or len(a)!=3:raise ValueError("action is [actor, token, target]")
    x,t,y=map(identifier,a)
    if x not in s or y not in s or x==y:raise ValueError("two distinct existing entities required")
    return {"state":s,"action":[x,t,y]}

def receipt(r):
    if not isinstance(r,dict) or set(r)!={"state","action","observed"}:raise ValueError("receipt requires state, action and observed")
    q=query({k:r[k] for k in ("state","action")});after=state(r["observed"])
    if set(after)!=set(q["state"]) or any(set(after[k])!=set(q["state"][k]) for k in after):
        raise ValueError("receipt cannot change entity or field inventory")
    return {**q,"observed":after}

def fields(q):return tuple(next(iter(q["state"].values())))
def vector(q):
    s=q["state"];x,t,y=q["action"]
    return tuple(s[n][f] for n in (x,y) for f in fields(q))
def observed_vector(r):
    return vector({"state":r["observed"],"action":r["action"]})
def outside_changed(r):
    x,t,y=r["action"];s=r["state"];o=r["observed"]
    return any(s[k]!=o[k] for k in s if k not in (x,y))

def expressions(n):
    e=[("v",i) for i in range(n)]+[("literal",v) for v in (-1,0,1)]
    for i in range(n):
        e.extend((("neg",i),("increment",i),("decrement",i)))
    for i in range(n):
        for j in range(i,n):
            e.append(("sum",i,j))
            if i!=j:
                e.extend((("min",i,j),("max",i,j),("distance",i,j),("difference",i,j),("difference",j,i)))
    return tuple(e)

def guards(n):
    g=[("always",)]
    for i,j in combinations(range(n),2):
        g.extend((("lt",i,j),("lt",j,i),("le",i,j),("le",j,i),("eq",i,j),("ne",i,j)))
    for i in range(n):g.extend((("positive",i),("nonpositive",i),("zero",i),("nonzero",i)))
    return tuple(g)

def expr_value(e,v):
    op,i,*rest=e
    if op=="literal":return i
    x=v[i]
    if op=="v":return x
    if op=="neg":return -x
    if op=="increment":return x+1
    if op=="decrement":return x-1
    y=v[rest[0]]
    if op=="sum":return x+y
    if op=="difference":return x-y
    if op=="min":return min(x,y)
    if op=="max":return max(x,y)
    if op=="distance":return abs(x-y)
    raise ValueError("unknown expression")

def guard_value(g,v):
    op,*args=g
    if op=="always":return True
    x=v[args[0]]
    if op=="positive":return x>0
    if op=="nonpositive":return x<=0
    if op=="zero":return x==0
    if op=="nonzero":return x!=0
    y=v[args[1]]
    if op=="lt":return x<y
    if op=="le":return x<=y
    if op=="eq":return x==y
    if op=="ne":return x!=y
    raise ValueError("unknown guard")

def complexity(e,g,j):
    c=0 if e==("v",j) else 1 if e[0]=="v" else 2 if len(e)==2 else 3
    return c+(0 if g==("always",) else 3)

@dataclass(frozen=True)
class Rule:
    e:int
    g:int
    cost:int

class Relation:
    """Independent factorization per destination field; synchronous pre-state updates."""
    def __init__(self,rows):
        self.rows=rows;self.fs=fields(rows[0]) if rows else ()
        self.n=2*len(self.fs)
        self.es=expressions(self.n);self.gs=guards(self.n)
        self.banks=[];self.preferred=[];self.status="no_evidence";self.attempts=0
        if not rows:return
        if any(fields(r)!=self.fs or outside_changed(r) for r in rows):
            self.status="outside_contract";return
        vs=[vector(r) for r in rows];ys=[observed_vector(r) for r in rows]
        full=(1<<len(rows))-1
        ev=[tuple(expr_value(e,v) for v in vs) for e in self.es]
        masks=[sum(1<<i for i,v in enumerate(vs) if guard_value(g,v)) for g in self.gs]
        for j in range(self.n):
            must=sum(1<<i for i,(v,y) in enumerate(zip(vs,ys)) if v[j]!=y[j])
            good=[sum(1<<i for i,(v,y) in enumerate(zip(vals,ys)) if v==y[j]) for vals in ev]
            bank=[]
            for k,m in enumerate(masks):
                if must&~m:continue
                for i,b in enumerate(good):
                    self.attempts+=1
                    if m&~b:continue
                    e,g=self.es[i],self.gs[k]
                    # Guarded self-assignment is exactly identical to unguarded identity.
                    if e==("v",j) and k!=0:continue
                    bank.append(Rule(i,k,complexity(e,g,j)))
            bank.sort(key=lambda r:(r.cost,r.e,r.g))
            self.banks.append(tuple(bank))
            self.preferred.append(tuple(r for r in bank if r.cost==bank[0].cost) if bank else ())
        self.status="fitted" if all(self.banks) else "no_fit"
    def _values(self,q):
        v=vector(q)
        return v,tuple(expr_value(e,v) for e in self.es),tuple(guard_value(g,v) for g in self.gs)
    @staticmethod
    def _value(j,r,v,ev,gv):
        return ev[r.e] if gv[r.g] else v[j]
    def compatible(self,r):
        if self.status!="fitted" or fields(r)!=self.fs or outside_changed(r):return False
        v,ev,gv=self._values(r);ys=observed_vector(r)
        return all(any(self._value(j,r,v,ev,gv)==ys[j] for r in bank) for j,bank in enumerate(self.banks))
    def predict(self,q,policy):
        if policy not in ("full","preferred"):raise ValueError("unknown prediction policy")
        if self.status!="fitted" or fields(q)!=self.fs:return None
        v,ev,gv=self._values(q);banks=self.banks if policy=="full" else self.preferred
        result=[]
        for j,bank in enumerate(banks):
            first=self._value(j,bank[0],v,ev,gv)
            if abs(first)>MAX or any(self._value(j,r,v,ev,gv)!=first for r in bank[1:]):return None
            result.append(first)
        out=copy.deepcopy(q["state"]);x,t,y=q["action"]
        for i,name in enumerate((x,y)):
            for j,f in enumerate(self.fs):out[name][f]=result[i*len(self.fs)+j]
        return out
    def committee(self,cap=80):
        # Exact full banks are preserved. A finite deterministic committee is only
        # for query ranking. Spread the tail over cost-sorted candidates.
        out=[]
        for bank in self.banks:
            if len(bank)<=cap:out.append(bank);continue
            head=bank[:cap//4];tail=bank[cap//4:]
            choose=tuple(tail[i*(len(tail)-1)//(cap-len(head)-1)] for i in range(cap-len(head)))
            out.append(head+choose)
        return out
    def inquiry(self,pool):
        if not pool:return None
        if self.status!="fitted":return {"index":0,"disagreement":0,"reason":"no fitting model; acquire a receipt"}
        committee=self.committee();best=None
        for i,q in enumerate(pool):
            if fields(q)!=self.fs:continue
            v,ev,gv=self._values(q);score=0;ambiguous=0
            for j,bank in enumerate(committee):
                counts=Counter(self._value(j,r,v,ev,gv) for r in bank)
                n=len(bank);score+=(n*n-sum(c*c for c in counts.values()))*1_000_000//(n*n)
                ambiguous+=len(counts)>1
            metric=(score,ambiguous,-i)
            if best is None or metric>best[0]:best=(metric,i)
        if best is None:return None
        metric,i=best
        return {"index":i,"disagreement":metric[0],"ambiguous_fields":metric[1],"reason":"sampled committee disagreement; not calibrated"}

    def summary(self):
        out=[]
        for j,bank in enumerate(self.banks):
            out.append({"role":("actor" if j<len(self.fs) else "target"),"field":self.fs[j%len(self.fs)],
                        "alternatives":len(bank),"preferred":[{"expr":self.es[r.e],"guard":self.gs[r.g],"cost":r.cost} for r in self.preferred[j][:8]]})
        return {"status":self.status,"receipts":len(self.rows),"fields":list(self.fs),"candidate_checks":self.attempts,"effects":out}

class World:
    """Observation-ledger learner. No oracle calls, no explicit hidden-state labels."""
    def __init__(self,events=()):
        self.events=[];self.active={};self.history={};self.relations={};self.suspicions=[]
        for r in events:self.observe(r)
    def observe(self,r):
        r=receipt(r);t=r["action"][1]
        current=self.active.get(t,[]);model=self.relations.get(t)
        if model and model.fs and fields(r)!=model.fs:raise ValueError("field schema changed; use a new world model")
        duplicate=any(row==r for row in current)
        if duplicate:return {"token":t,"duplicate":True,"epoch":len(self.history.get(t,[]))}
        if len(self.events)>=MAX_RECEIPTS*12:raise ValueError("ledger limit reached")
        if len(current)>=MAX_RECEIPTS:raise ValueError("epoch receipt limit reached")
        shift=bool(model and model.status=="fitted" and len(current)>=MIN_RECEIPTS and not model.compatible(r))
        if shift:
            self.history.setdefault(t,[]).append(copy.deepcopy(current))
            self.suspicions.append({"event":len(self.events),"token":t,"reason":"new receipt incompatible with entire fitting model; cause not verified","previous_receipts":len(current)})
            current=[]
        current=current+[r];self.active[t]=current;self.events.append(r)
        self.relations[t]=Relation(current)
        return {"token":t,"duplicate":False,"epoch":len(self.history.get(t,[])),"suspected_change":shift,"active_receipts":len(current),"status":self.relations[t].status}
    def predict(self,q,policy="full"):
        q=query(q);t=q["action"][1];model=self.relations.get(t)
        if model is None or len(self.active[t])<MIN_RECEIPTS:return None
        return model.predict(q,policy)
    def inquiry(self,pool):
        if not isinstance(pool,list) or len(pool)>192:raise ValueError("pool maximum 192")
        qs=[query(q) for q in pool]
        if not qs:return None
        token=qs[0]["action"][1]
        if any(q["action"][1]!=token for q in qs):raise ValueError("single-token inquiry pool required")
        m=self.relations.get(token)
        if m is None:return {"index":0,"reason":"new action"}
        return m.inquiry(qs)
    def summary(self):
        return {"actions":{t:{**m.summary(),"epoch":len(self.history.get(t,[])),"prediction_gate":len(self.active[t])>=MIN_RECEIPTS,"retired_receipt_counts":[len(e) for e in self.history.get(t,[])]} for t,m in sorted(self.relations.items())},
                "suspected_changes":copy.deepcopy(self.suspicions),"ledger_receipts":len(self.events)}
    def plan(self,start,goal,policy="full",max_depth=3,state_budget=6000):
        if policy not in ("full","preferred"):raise ValueError("unknown policy")
        s=state(start)
        if type(max_depth) is not int or not 0<=max_depth<=4 or type(state_budget) is not int or not 1<=state_budget<=20000:raise ValueError("invalid search limit")
        if not isinstance(goal,dict) or not goal:raise ValueError("nonempty partial goal required")
        for n,fs in goal.items():
            if n not in s or not isinstance(fs,dict) or not fs:raise ValueError("invalid goal entity")
            for f,v in fs.items():
                if f not in s[n]:raise ValueError("unknown goal field")
                number(v)
        def achieved(x):return all(x[n][f]==v for n,fs in goal.items() for f,v in fs.items())
        key=lambda v:tuple(v[n][f] for n in sorted(v) for f in sorted(v[n]))
        q=deque([(s,[])]);seen={key(s)};attempts=0
        actions=[(a,t,b) for t in sorted(self.active) for a,b in permutations(sorted(s),2)]
        while q:
            current,path=q.popleft()
            if achieved(current):return {"status":"conditional_plan","actions":path,"final":current,"expanded_actions":attempts,"policy":policy}
            if len(path)>=max_depth:continue
            for a in actions:
                if attempts>=state_budget:return {"status":"limit","actions":None,"expanded_actions":attempts,"policy":policy}
                attempts+=1
                new=self.predict({"state":current,"action":list(a)},policy)
                if new is None:continue
                k=key(new)
                if k not in seen:seen.add(k);q.append((new,path+[list(a)]))
        return {"status":"no_plan_in_model","actions":None,"expanded_actions":attempts,"policy":policy}

class CorroboratedWorld(World):
    """Optional quarantine with competing old/young evidence, not source authentication."""
    def __init__(self,events=()):
        self.pending={};self.decisions=[]
        super().__init__(events)

    def observe(self,r):
        r=receipt(r);t=r["action"][1];current=self.active.get(t,[]);model=self.relations.get(t)
        if model and model.fs and fields(r)!=model.fs:raise ValueError("field schema changed; use a new world model")
        pending=self.pending.get(t)
        if pending is None and not (model and model.status=="fitted" and len(current)>=MIN_RECEIPTS and not model.compatible(r)):
            return super().observe(r)
        if pending is None:
            pending=[];self.pending[t]=pending
            self.suspicions.append({"event":len(self.events),"token":t,"reason":"incompatible receipt; old law quarantined pending corroboration","previous_receipts":len(current)})
        if r in current or any(r==x[0] for x in pending):return {"token":t,"duplicate":True,"epoch":len(self.history.get(t,[]))}
        if len(self.events)>=MAX_RECEIPTS*12 or len(pending)>=16:raise ValueError("pending ledger limit reached")
        compatible=bool(model and model.compatible(r));pending.append((r,compatible));self.events.append(r)
        def input_key(x):
            return json.dumps({"state":x["state"],"action":x["action"]},sort_keys=True,separators=(",",":"))
        bad={input_key(x) for x,c in pending if not c};good={input_key(x) for x,c in pending if c}
        event={"token":t,"duplicate":False,"epoch":len(self.history.get(t,[])),"suspected_change":len(pending)==1,
               "pending_compatible":len(good),"pending_incompatible":len(bad),"status":"quarantined_pending"}
        if bad&good:return event # incompatible reports for same input: not independent support
        good_rows=[x for x,c in pending if c]
        shadow_rows=[x for x,c in pending]
        decision=None
        if len(bad)==1 and len(good)>=3 and len(current)+len(good_rows)<=MAX_RECEIPTS:
            joined=Relation(current+good_rows)
            if joined.status=="fitted":
                self.active[t]=current+good_rows;self.relations[t]=joined
                decision="restore_old_after_isolated_conflict"
        elif len(bad)>=2 and len(bad|good)>=3:
            shadow=Relation(shadow_rows)
            if shadow.status=="fitted":
                self.history.setdefault(t,[]).append(copy.deepcopy(current))
                self.active[t]=shadow_rows;self.relations[t]=shadow
                decision="adopt_corroborated_new_epoch"
        if decision:
            self.decisions.append({"event":len(self.events)-1,"token":t,"decision":decision,"incompatible_inputs":len(bad),"compatible_inputs":len(good),"source_truth_verified":False})
            del self.pending[t];event.update(status="fitted",decision=decision,epoch=len(self.history.get(t,[])))
        return event

    def predict(self,q,policy="full"):
        q=query(q)
        if q["action"][1] in self.pending:return None
        return super().predict(q,policy)

    def summary(self):
        result=super().summary()
        for t,pending in self.pending.items():
            result["actions"][t]["prediction_gate"]=False
            result["actions"][t]["pending_receipts"]=len(pending)
        result["corroboration"]={"pending_tokens":sorted(self.pending),"decisions":copy.deepcopy(self.decisions),"source_truth_verified":False}
        return result

def investigate_world(model):
    m=model.get("world") if isinstance(model,dict) else None
    if not isinstance(m,dict) or set(m)-{"receipts","queries","eligible","plan","change_policy"}:raise ValueError("invalid world envelope")
    rs=m.get("receipts",[]);qs=m.get("queries",[])
    if not isinstance(rs,list) or len(rs)>MAX_RECEIPTS*12 or not isinstance(qs,list) or len(qs)>64:raise ValueError("world input limit")
    policy=m.get("change_policy","immediate")
    if policy not in ("immediate","corroborated"):raise ValueError("unknown change policy")
    w=(CorroboratedWorld if policy=="corroborated" else World)(rs)
    result={"learner":w.summary(),"predictions":[{"query":query(q),"full":w.predict(q),"preferred":w.predict(q,"preferred")} for q in qs],
            "inquiry":w.inquiry(m.get("eligible",[])),
            "scope":"Bounded guarded synchronous relational assignments, unknown causes of suspected changes, predictions conditional on modeled grammar."}
    if "plan" in m:
        p=m["plan"]
        if not isinstance(p,dict) or set(p)-{"start","goal","policy","max_depth","state_budget"}:raise ValueError("invalid plan")
        result["plan"]=w.plan(**p)
    return result

def add_receipt(model,r):
    r=receipt(r);out=copy.deepcopy(model);out["world"].setdefault("receipts",[]).append(r)
    return out

def lab():
    examples=[]
    for i,(a,b) in enumerate(((3,9),(-5,2),(7,-3),(12,4))):
        s={"a":{"x":a,"y":i},"b":{"x":b,"y":i+5},"c":{"x":0,"y":0}}
        after=copy.deepcopy(s);after["b"]["x"]=a
        examples.append({"state":s,"action":["a","nex","b"],"observed":after})
    q={"state":{"u":{"x":5,"y":3},"v":{"x":-2,"y":8}},"action":["u","nex","v"]}
    return {"world":{"receipts":examples,"queries":[q],"eligible":[]}}
