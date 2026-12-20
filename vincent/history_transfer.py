"""Transfer a learned partial transducer by inferred symbol conjugacy.

All mappings are conditional hypotheses; a target state-transition change can
defeat source transfer even when the short observed traces agree.
"""
from collections import Counter
from itertools import permutations
import copy
from .history import infer,trace,actions,MAX_TRACES
from .world import identifier

MAX_ALPHABET=5
MAX_BINDINGS=100000

def traces(v):
    if not isinstance(v,list) or len(v)>MAX_TRACES:raise ValueError("trace count bound")
    return [trace(r) for r in v]

def alphabet(rows):
    return tuple(sorted({a for row in rows for a in row}))

def simulate_table(table,sequence,work,phase):
    s=0;outputs=[]
    for action in sequence:
        work[phase+"_transition_attempts"]+=1
        if (s,action) not in table:return None
        s,o=table[s,action];outputs.append(o)
    return outputs

def table_from(model):return {(s,a):(d,o) for s,a,d,o in model}

class HistoryInstrument:
    def __init__(self,source):
        self.source=traces(source)
        if not self.source:raise ValueError("source traces required")
        self.symbols=alphabet([r["actions"] for r in self.source])
        if len(self.symbols)>MAX_ALPHABET:raise ValueError("source alphabet maximum five")
        self.inference=infer(self.source)
        self.models=self.inference["models"]
        self.work={"source_search_visits":self.inference["steps"],"source_models":len(self.models),"source_trace_symbols":sum(len(r["actions"]) for r in self.source)}

def fit_bindings(inst,train,symbols,work):
    if len(symbols)!=len(inst.symbols):return [],"alphabet_mismatch"
    fits=[]
    for model in inst.models:
        table=table_from(model)
        for order in permutations(inst.symbols):
            if work["binding_attempts"]>=MAX_BINDINGS:return [],"binding_limit"
            work["binding_attempts"]+=1
            mapping=dict(zip(symbols,order));forward={};reverse={};valid=True
            for row in train:
                seq=[mapping[a] for a in row["actions"]]
                output=simulate_table(table,seq,work,"binding_fit")
                if output is None:valid=False;break
                for src,tgt in zip(output,row["outputs"]):
                    if (src in forward and forward[src]!=tgt) or (tgt in reverse and reverse[tgt]!=src):
                        valid=False;break
                    forward[src]=tgt;reverse[tgt]=src
                if not valid:break
            if valid:fits.append((model,tuple(sorted(mapping.items())),tuple(sorted(forward.items()))))
    return fits,"fitted" if fits else "no_prior_fit"

def agree(v):
    return v[0] if v and v[0] is not None and all(x==v[0] for x in v) else None

def transfer_forecast(fits,queries,work):
    tables=[(table_from(model),dict(m),dict(recoding)) for model,m,recoding in fits]
    outputs=[]
    for q in queries:
        preds=[]
        for table,mapping,recoding in tables:
            seq=[mapping[a] for a in q]
            v=simulate_table(table,seq,work,"forecast")
            preds.append(None if v is None or any(o not in recoding for o in v) else [recoding[o] for o in v])
        outputs.append(agree(preds))
    return outputs

def fresh_forecast(train,queries,work):
    r=infer(train);work["fresh_search_visits"]+=r["steps"]
    tables=[table_from(model) for model in r["models"]]
    pred=[agree([simulate_table(t,q,work,"fresh_forecast") for t in tables]) for q in queries]
    return pred,r["status"],len(tables)

def run_history_target(inst,target,queries,mode="abstract",fallback=False):
    if mode not in ("abstract","exact","fresh"):raise ValueError("invalid history transfer mode")
    train=traces(target)
    if not isinstance(queries,list) or len(queries)>32:raise ValueError("query count bound")
    queries=[actions(x) for x in queries]
    symbols=alphabet([r["actions"] for r in train]+queries)
    if len(symbols)>MAX_ALPHABET:raise ValueError("target alphabet maximum five")
    work=Counter();fits=[];adapted=False
    if mode=="fresh":
        pred,status,n=fresh_forecast(train,queries,work)
    else:
        if inst is None:raise ValueError("source instrument required")
        if mode=="exact" and symbols!=inst.symbols:status="alphabet_mismatch"
        else:fits,status=fit_bindings(inst,train,symbols,work)
        if mode=="exact" and fits:
            fits=[f for f in fits if all(a==b for a,b in f[1])]
            status="fitted" if fits else "no_prior_fit"
        n=len(fits)
        if not fits and fallback:
            adapted=True;pred,status,n=fresh_forecast(train,queries,work)
        else:pred=transfer_forecast(fits,queries,work)
    return {"mode":mode,"status":status,"adapted":adapted,"candidate_count":n,"symbols":symbols,"predictions":pred,
            "example_bindings":[{"actions":dict(x[1]),"responses":dict(x[2])} for x in fits[:4]],"work":dict(work)}

def investigate_history_transfer(model):
    m=model.get("history_transfer") if isinstance(model,dict) else None
    if not isinstance(m,dict) or set(m)-{"source","target","queries","fallback"}:raise ValueError("invalid history transfer envelope")
    inst=HistoryInstrument(m.get("source",[]));target=m.get("target",[]);q=m.get("queries",[]);fallback=m.get("fallback",True)
    if type(fallback) is not bool:raise ValueError("fallback must be boolean")
    return {"source":{"status":inst.inference["status"],"states":inst.inference["states"],"work":inst.work,"symbols":inst.symbols},
            "transfer":run_history_target(inst,target,q,"abstract",fallback),
            "fresh":run_history_target(None,target,q,"fresh"),
            "scope":"Partial minimal-state transducer with inferred bijective action mapping and injective response mapping. A short compatible history does not establish identical latent dynamics."}

def lab():
    from .history import lab as h
    source=h()["history"]["traces"]
    target=[{"actions":["g" if a=="t" else "f" for a in r["actions"]],"outputs":[11 if x==0 else 19 for x in r["outputs"]]} for r in source[:2]]
    return {"history_transfer":{"source":copy.deepcopy(source),"target":target,"queries":[["g","g","g","f"],["f","f"]]}}
