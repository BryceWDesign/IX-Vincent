"""Controlled cumulative acquisition campaign with an independent fixture evaluator."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import random
from vincent.capability import CapabilityLibrary

HERE = Path(__file__).parent
PROTOCOL = HERE / "capability_protocol.json"

def oracle(program, v):
    """Independent evaluator; task expressions never enter learner envelopes."""
    v = list(v)
    for op in program:
        if op == "abs": v = [abs(x) for x in v]
        elif op == "add1": v = [1 + x for x in v]
        elif op == "double": v = [x * 2 for x in v]
        elif op == "neg": v = [-x for x in v]
        elif op == "reverse": v = list(reversed(v))
        elif op == "rotate": v = v[1:] + [v[0]]
        elif op == "sort": v = sorted(v)
        elif op == "diff": v = [v[i] - (v[i-1] if i else 0) for i in range(len(v))]
        elif op == "prefix": v = [sum(v[:i+1]) for i in range(len(v))]
        elif op == "mix": v = [v[i] + v[(i+1) % len(v)] for i in range(len(v))]
        else: raise ValueError(op)
        if any(abs(x) > 1_000_000 for x in v): raise ValueError("oracle fixture overflow")
    return v

def expand(f):
    a = f["first"]
    b = [v for t in f["second"] for v in (a if t == "A" else [t])]
    c = [v for t in f["third"] for v in (a if t == "A" else b if t == "B" else [t])]
    return [a,b,c]

def vectors(rng, count, seen, positive=False, negative=False):
    out=[]
    while len(out)<count:
        n=rng.randint(3,7)
        x=tuple(rng.randint(1,9) if positive else rng.randint(-9,-1) if negative else rng.randint(-9,9) for _ in range(n))
        if x not in seen:
            seen.add(x);out.append(list(x))
    return out

def task(fn, rng, seen, protocol, positive=False, audit_negative=False, query_negative=False):
    tr=vectors(rng,protocol["train"],seen,positive)
    au=vectors(rng,protocol["audit"],seen,positive and not audit_negative,audit_negative)
    qu=vectors(rng,protocol["queries"],seen,positive and not query_negative,query_negative)
    return {"train":[{"input":x,"output":fn(x)} for x in tr],
            "audit":[{"input":x,"output":fn(x)} for x in au],"queries":qu},[fn(x) for x in qu]

def score(report, labels):
    out={}
    for mode in ("full","preferred"):
        counts=Counter()
        for p,y in zip(report["predictions"],labels):
            v=p[mode]
            counts["withheld" if v is None else "correct" if list(v)==y else "wrong"]+=1
        out[mode]=dict(counts)
    return out

def wrap(report, labels):
    return {"report":report,"score":score(report,labels)}

def summaries(records):
    sums={}
    for row in records:
        k=str(row["stage"])
        for name,a in row["arms"].items():
            slot=sums.setdefault(k,{}).setdefault(name,{"full":Counter(),"preferred":Counter(),"work":Counter(),"statuses":Counter(),"generations":Counter()})
            for mode in ("full","preferred"):slot[mode].update(a["score"][mode])
            r=a["report"];slot["work"].update(r["work"]);slot["statuses"][r["status"]]+=1
            if r["issued"]:slot["generations"][r["issued"]["generation"]]+=1
    return sums

def campaign(protocol, seeds, deep=True):
    records=[]
    for f in protocol["families"]:
        for seed in seeds:
            rng=random.Random(seed*137+sum(ord(c) for c in f["name"]))
            seen=set();library=CapabilityLibrary();first=set()
            for i,program in enumerate(expand(f),1):
                stage,labels=task(lambda v:oracle(program,v),rng,seen,protocol)
                a=library.learn(stage)
                if i==1:first={c.id for c in library.active}
                arms={"cumulative":wrap(a,labels),
                      "fresh_two":wrap(CapabilityLibrary().learn(stage,promote=False),labels)}
                if i>1:
                    arms["frozen_first"]=wrap(library.learn(stage,promote=False,allowed=first),labels)
                    if deep:arms["fresh_four"]=wrap(CapabilityLibrary().learn(stage,depth=4,promote=False),labels)
                records.append({"family":f["name"],"seed":seed,"stage":i,"evaluator_program":program,
                                "observations":stage,"heldout_outputs":labels,"arms":arms,"library":library.snapshot()})
    return {"records":records,"summary":summaries(records)}

def negatives(protocol):
    records=[]
    for seed in protocol["counterexample_seeds"]:
        rng=random.Random(seed);seen=set()
        for profile in ("audited_contradiction","coherent_prefix","unrelated","challenge_cascade"):
            lib=CapabilityLibrary()
            a=["prefix","add1"]
            b=a+a
            ra,ya=task(lambda v:oracle(a,v),rng,seen,protocol)
            r1=lib.learn(ra)
            rb,yb=task(lambda v:oracle(b,v),rng,seen,protocol)
            r2=lib.learn(rb)
            if profile=="unrelated":
                st,ys=task(lambda v:oracle(["rotate","abs"],v),rng,seen,protocol)
            elif profile=="challenge_cascade":
                # New evidence invalidates an existing source capability; descendants cannot be reused.
                rc,yc=task(lambda v:oracle(b+b,v),rng,seen,protocol)
                r3=lib.learn(rc)
                independent,yind=task(lambda v:oracle(["rotate","abs"],v),rng,seen,protocol)
                ri=lib.learn(independent)
                old=lib.snapshot()
                if r1["issued"]:
                    x=vectors(rng,1,seen)[0]
                    wrong=oracle(a,x);wrong[0]+=1
                    result=lib.challenge({"capability":r1["issued"]["id"],"receipt":{"input":x,"output":wrong}})
                else:result=None
                st,ys=task(lambda v:oracle(b+b,v),rng,seen,protocol)
                records.append({"profile":profile,"seed":seed,"source_reports":[r1,r2,r3,ri],"source_observations":[ra,rb,rc,independent],
                                "pre_challenge":old,"challenge":result,"challenge_receipt_input":x if result else None,
                                "post_challenge":lib.snapshot(),"observations":st,"labels":ys,
                                "arms":{"cumulative":wrap(lib.learn(st,promote=False),ys),"fresh_two":wrap(CapabilityLibrary().learn(st,promote=False),ys)}})
                continue
            else:
                # Agree with a primitive law on positive inputs; the hidden sign branch is outside the authored grammar for this fixture.
                fn=lambda v: oracle(a,v) if min(v)>0 else [q+55 for q in oracle(a,v)]
                st,ys=task(fn,rng,seen,protocol,positive=True,audit_negative=profile=="audited_contradiction",query_negative=True)
            records.append({"profile":profile,"seed":seed,"source_reports":[r1,r2],"source_observations":[ra,rb],
                            "observations":st,"labels":ys,"arms":{"cumulative":wrap(lib.learn(st),ys),
                            "fresh_two":wrap(CapabilityLibrary().learn(st,promote=False),ys)}})
    return {"records":records,"summary":summaries([{**x,"stage":x["profile"]} for x in records])}

def run(protocol, development_only=False):
    r={"protocol_sha256":hashlib.sha256(PROTOCOL.read_bytes()).hexdigest(),
       "development":campaign(protocol,protocol["development_seeds"],deep=False)}
    if not development_only:
        r["validation"]=campaign(protocol,protocol["validation_seeds"])
        r["negative"]=negatives(protocol)
    return r

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--out",type=Path,default=HERE/"capability-results.json");p.add_argument("--development-only",action="store_true")
    args=p.parse_args();r=run(json.loads(PROTOCOL.read_text()),args.development_only)
    args.out.write_text(json.dumps(r,indent=2,sort_keys=True)+"\n",encoding="utf-8")
    for k,v in r.items():
        if isinstance(v,dict):print(k,json.dumps(v["summary"],sort_keys=True))
