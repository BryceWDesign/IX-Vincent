"""Learn a finite latent-state transducer by constrained quotient of a prefix tree.

No hidden states supplied: each observed reset trace constrains a partial
deterministic transducer. Search canonical assignments in increasing state count.
"""
from collections import defaultdict,Counter,deque
import copy
from .world import identifier,number

MAX_TRACE=24
MAX_TRACES=32
MAX_NODES=256

def actions(v):
    if not isinstance(v,list) or not 1<=len(v)<=MAX_TRACE:raise ValueError("action sequence length 1..24")
    return [identifier(x) for x in v]

def trace(r):
    if not isinstance(r,dict) or set(r)!={"actions","outputs"}:raise ValueError("trace needs actions and outputs")
    a=actions(r["actions"]);o=r["outputs"]
    if not isinstance(o,list) or len(o)!=len(a):raise ValueError("one observed output per action required")
    return {"actions":a,"outputs":[number(x) for x in o]}

def prefix_tree(traces):
    edges={};children=defaultdict(dict);nodes=1
    for r in traces:
        current=0
        for a,o in zip(r["actions"],r["outputs"]):
            key=(current,a)
            if key in edges:
                dest,seen=edges[key]
                if seen!=o:return None
            else:
                if nodes>=MAX_NODES:raise ValueError("prefix tree node limit")
                dest=nodes;nodes+=1;edges[key]=(dest,o);children[current][a]=(dest,o)
            current=dest
    order=[];q=deque([0])
    while q:
        p=q.popleft()
        for a,(c,o) in sorted(children[p].items()):order.append((p,a,c,o));q.append(c)
    return nodes,order

def infer(traces,max_states=4,search_limit=60000):
    if type(max_states) is not int or not 1<=max_states<=5:raise ValueError("state limit 1..5")
    if type(search_limit) is not int or not 1<=search_limit<=300000:raise ValueError("search limit 1..300000")
    if not isinstance(traces,list) or len(traces)>MAX_TRACES:raise ValueError("trace count limit")
    rows=[trace(r) for r in traces]
    if not rows:return {"status":"no_evidence","nodes":1,"states":None,"steps":0,"models":[]}
    tree=prefix_tree(rows)
    if tree is None:return {"status":"conflicting_reset_traces","nodes":None,"states":None,"steps":0,"models":[]}
    nodes,edges=tree;steps=0
    for k in range(1,max_states+1):
        assigned=[None]*nodes;assigned[0]=0;table={};models=set();exhausted=False
        def visit(i,used):
            nonlocal steps,exhausted
            if exhausted:return
            if steps>=search_limit or len(models)>=4096:exhausted=True;return
            steps+=1
            if i==len(edges):
                models.add(tuple((q,a,d,o) for (q,a),(d,o) in sorted(table.items())))
                return
            p,a,c,o=edges[i];origin=assigned[p];key=(origin,a)
            assert origin is not None
            if key in table:
                dest,out=table[key]
                if out!=o:return
                assigned[c]=dest;visit(i+1,used);assigned[c]=None
                return
            # First-seen canonical state IDs remove arbitrary renaming.
            for dest in range(min(used+1,k)):
                table[key]=(dest,o);assigned[c]=dest
                visit(i+1,max(used,dest+1))
                assigned[c]=None;del table[key]
                if exhausted:break
        visit(0,1)
        if exhausted:return {"status":"search_limit","nodes":nodes,"states":None,"steps":steps,"models":[],"partial_model_count":len(models)}
        if models:return {"status":"fitted_minimum","nodes":nodes,"states":k,"steps":steps,"models":sorted(models)}
    return {"status":"no_fit_within_state_limit","nodes":nodes,"states":None,"steps":steps,"models":[]}

def simulate(model,sequence):
    table={(q,a):(d,o) for q,a,d,o in model};current=0;outputs=[]
    for a in sequence:
        if (current,a) not in table:return None
        current,o=table[(current,a)];outputs.append(o)
    return outputs

def consensus(outputs):
    if not outputs or outputs[0] is None:return None
    return outputs[0] if all(o==outputs[0] for o in outputs) else None

def investigate_history(model):
    m=model.get("history") if isinstance(model,dict) else None
    if not isinstance(m,dict) or set(m)-{"traces","queries","eligible","audit","max_states","search_limit"}:raise ValueError("invalid history envelope")
    q=m.get("queries",[]);p=m.get("eligible",[]);audit=m.get("audit",[])
    if any(not isinstance(x,list) or len(x)>32 for x in (q,p,audit)):raise ValueError("query, pool or audit limit")
    q=[actions(x) for x in q];p=[actions(x) for x in p];audit=[trace(x) for x in audit]
    raw=m.get("traces",[]);learned=infer(raw,m.get("max_states",4),m.get("search_limit",60000))
    models=learned["models"]
    predicted=[{"actions":x,"prediction":consensus([simulate(r,x) for r in models])} for x in q]
    suggestions=[]
    for i,x in enumerate(p):
        if x in q or any(x==r["actions"] for r in raw+audit):continue
        predictions=[simulate(r,x) for r in models]
        counts=Counter(tuple(v) if v is not None else None for v in predictions)
        if not predictions:score=(0,0,-i)
        else:
            unknown=counts.get(None,0);n=len(predictions)
            # Unknown complete traces can extend a partial transition table.
            diversity=n*n-sum(c*c for c in counts.values())
            score=(unknown*1_000_000//n+diversity*1_000_000//(n*n),len(counts),-i)
        suggestions.append((score,i))
    suggestion=None
    if suggestions and not audit:
        s,i=max(suggestions)
        suggestion={"index":i,"actions":p[i],"heuristic_score":s[0]}
    # Audit never fits a transition, and undefined predictions remain unknown.
    if any(r["actions"] in [x["actions"] for x in raw] for r in audit):raise ValueError("audit overlaps training trace")
    def possible(model):
        for a in audit:
            table={(q,k):(d,o) for q,k,d,o in model};current=0
            for k,expected in zip(a["actions"],a["outputs"]):
                if (current,k) not in table:break
                current,out=table[(current,k)]
                if out!=expected:return False
        return True
    compatible=sum(possible(r) for r in models)
    conflict=bool(audit and models and not compatible)
    if audit:
        for a in audit:
            v=consensus([simulate(r,a["actions"]) for r in models])
            if v is not None and v!=a["outputs"]:conflict=True
    before=copy.deepcopy(predicted) if conflict else None
    if conflict:
        for p0 in predicted:p0["prediction"]=None
    stateless=infer(raw,1,m.get("search_limit",60000))
    control=[{"actions":x,"prediction":consensus([simulate(r,x) for r in stateless["models"]])} for x in q]
    result={k:v for k,v in learned.items() if k!="models"}
    result.update({"model_count":len(models),"example_models":models[:4],"predictions":predicted,"stateless":control,
                   "next_inquiry":suggestion,"audit":{"count":len(audit),"compatible_or_unknown_models":compatible,"withdrawn":conflict},
                   "scope":"Minimum-state partial deterministic transducer among bounded exhaustive canonical assignments; no guarantee true state count or unknown transitions."})
    if before is not None:result["pre_audit_predictions"]=before
    return result

def add_trace(model,r,audit=False):
    out=copy.deepcopy(model)
    if not audit and out["history"].get("audit"):raise ValueError("audit seals trace epoch")
    out["history"].setdefault("audit" if audit else "traces",[]).append(trace(r))
    return out

def lab():
    # Only reset traces and outputs; machine is not part of the model.
    return {"history":{"traces":[{"actions":["t","r","t","r"],"outputs":[0,1,0,0]},
       {"actions":["r","t","t","r"],"outputs":[0,0,0,0]},
       {"actions":["t","r","r","t","r"],"outputs":[0,1,1,0,0]}],
       "queries":[["t","t","t","r"],["r","r"]],"eligible":[["t","t","r"],["t","r","t","t","r"]]}}
