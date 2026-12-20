"""Evaluator-owned opaque laws, held-out queries, equal-cost interactive receipts."""
import argparse,copy,hashlib,json,random
from collections import Counter
from pathlib import Path
from vincent.world import World
HERE=Path(__file__).parent

def generate(rng,fields,token,large=False,force=None):
    n=rng.randrange(4,7) if large else rng.randrange(3,5)
    names=[f"p{rng.randrange(1000000):06d}_{i}" for i in range(n)]
    lim=75 if large else 18
    s={name:{f:rng.randint(-lim,lim) for f in fields} for name in names}
    a,b=rng.sample(names,2)
    if force=="false":
        s[a][fields[1]]=max(s[a][fields[1]],s[b][fields[1]])
    elif force=="true":s[a][fields[1]]=s[b][fields[1]]-1
    return {"state":s,"action":[a,token,b]}

def oracle(q,fs,kind,hidden=0):
    s=q["state"];a,t,b=q["action"];x,y=fs;v=s[a];w=s[b];out=copy.deepcopy(s)
    if kind=="copy":out[b][x]=v[x]
    elif kind=="swap":out[a][y]=w[y];out[b][y]=v[y]
    elif kind=="difference":out[b][x]=v[x]-w[x]
    elif kind=="conditional_copy":
        if v[y]<w[y]:out[b][x]=v[x]
    elif kind=="conditional_add":
        if v[y]<w[y]:out[b][x]=v[x]+w[x]
    elif kind=="guarded_swap":
        if v[y]<w[y]:out[a][x],out[b][x]=w[x],v[x]
    elif kind=="minimum":out[b][x]=min(v[x],w[x])
    elif kind=="increment":out[b][x]=w[x]+1
    elif kind=="two_effects":out[a][y]=v[y]-1;out[b][x]=v[x]+w[x]
    elif kind=="clamp":
        if w[x]>0:out[b][x]=0
    elif kind=="conditional_reverse":
        if v[y]>=w[y]:out[b][x]=v[x]
    elif kind=="absolute_difference":out[b][x]=abs(v[x]-w[x])
    elif kind=="third_object":
        n=next(n for n in sorted(s) if n not in (a,b));out[n][x]=v[x]+1
    elif kind=="multiplication":out[b][x]=v[x]*w[x]
    elif kind=="hidden_context":out[b][x]=v[x] if hidden else w[x]-v[x]
    else:raise ValueError(kind)
    return out

def record(q,fs,f,hidden=0):
    return {**copy.deepcopy(q),"observed":oracle(q,fs,f,hidden)}
def scores(w,rows):
    detail=[];count={"full":Counter(),"preferred":Counter()}
    for r in rows:
        q={k:r[k] for k in ("state","action")};p={k:w.predict(q,k) for k in count}
        for k,value in p.items():count[k]["withheld" if value is None else "correct" if value==r["observed"] else "wrong"]+=1
        detail.append({"receipt":r,"predictions":p})
    return {"summary":count,"details":detail}
def add(w,rows):
    results=[]
    for r in rows:results.append(w.observe(r))
    return results
def select(w,pool,n,mode,rng):
    pool=list(pool);picked=[];observations=[]
    for _ in range(n):
        if mode=="active":
            s=w.inquiry([{k:r[k] for k in ("state","action")} for r in pool]);i=s["index"] if s else 0
        else:s=None;i=rng.randrange(len(pool))
        r=pool.pop(i);observations.append(w.observe(r));picked.append({"receipt":r,"inquiry":s})
    return picked,observations
def sum_scores(records,arms):
    return {arm:{policy:dict(sum((Counter(r[arm]["score"]["summary"][policy]) for r in records),Counter())) for policy in ("full","preferred")} for arm in arms}

def stable(seed,f,cfg):
    rng=random.Random(f"{seed}|{f}")
    fs=tuple(sorted(rng.sample(["mav","ul","zic","ker","fom","zal","orp","tek"],2)))
    token="q"+str(rng.randrange(100000))
    force="false" if f in ("conditional_copy","conditional_add","guarded_swap") else None
    train=[record(generate(rng,fs,token,force=force),fs,f) for _ in range(cfg["initial_examples"])]
    pool=[record(generate(rng,fs,token,force=("true" if i%3==0 else None) if force else None),fs,f) for i in range(cfg["pool_examples"])]
    test=[record(generate(rng,fs,token,True),fs,f) for _ in range(cfg["query_examples"])]
    w=World(train);before={"score":scores(w,test),"model":w.summary()}
    active=World(train);randomized=World(train)
    chosen,events=select(active,pool,cfg["additional_observations"],"active",rng)
    rnd,events2=select(randomized,pool,cfg["additional_observations"],"random",random.Random(f"random|{seed}|{f}"))
    return {"seed":seed,"family":f,"fields":fs,"token":token,"train":train,"pool":pool,"test":test,"initial":before,
            "active":{"score":scores(active,test),"model":active.summary(),"chosen":chosen,"events":events},
            "random":{"score":scores(randomized,test),"model":randomized.summary(),"chosen":rnd,"events":events2}}

def shift(seed,profile,cfg):
    f,g={"copy_to_difference":("copy","difference"),"conditional_reversal":("conditional_copy","conditional_reverse"),"swap_to_copy":("swap","copy")}[profile]
    rng=random.Random(f"shift|{seed}|{profile}");fs=("mav","zic");t="dax";other="zub"
    train=[record(generate(rng,fs,t),fs,f) for _ in range(9)]
    stable_train=[record(generate(rng,fs,other),fs,"increment") for _ in range(9)]
    w=World(train+stable_train)
    tests=[record(generate(rng,fs,t,True),fs,g) for _ in range(8)]
    stable_tests=[record(generate(rng,fs,other,True),fs,"increment") for _ in range(8)]
    before=scores(w,tests);other_before=scores(w,stable_tests)
    # Monitor ordinary independently obtained post-change receipts; do not use query labels.
    receipts=[record(generate(rng,fs,t),fs,g) for _ in range(cfg["shift_recovery_receipts"])]
    trail=[];first_change=None;interim=None
    for i,r in enumerate(receipts):
        event=w.observe(r);trail.append(event)
        if event.get("suspected_change") and first_change is None:
            first_change=i+1;interim=scores(w,tests)
    return {"seed":seed,"profile":profile,"train":train,"other_train":stable_train,"heldout":tests,"other_heldout":stable_tests,
            "pre_change_forecasts":before,"first_detected_after":first_change,"at_detection":interim,
            "receipts":receipts,"monitor_events":trail,"recovered":scores(w,tests),"unaffected_before":other_before,
            "unaffected_after":scores(w,stable_tests),"learner":w.summary()}

def negative(seed,kind):
    rng=random.Random(f"negative|{seed}|{kind}");fs=("mav","zic");t="zax"
    if kind=="false_change_receipt":
        train=[record(generate(rng,fs,t),fs,"copy") for _ in range(9)]
        w=World(train);test=[record(generate(rng,fs,t,True),fs,"copy") for _ in range(8)]
        before=scores(w,test)
        r=record(generate(rng,fs,t),fs,"copy");r["observed"][r["action"][2]][fs[0]]+=997
        event=w.observe(r);after=scores(w,test)
        true_rows=[record(generate(rng,fs,t),fs,"copy") for _ in range(8)];events=add(w,true_rows)
        return {"seed":seed,"profile":kind,"train":train,"test":test,"before":before,"false_receipt":r,"event":event,"after_false":after,"true_receipts":true_rows,"events":events,"after_true":scores(w,test),"learner":w.summary()}
    train=[record(generate(rng,fs,t),fs,kind,i%2) for i in range(9)]
    test=[record(generate(rng,fs,t,True),fs,kind,i%2) for i in range(8)]
    w=World(train)
    return {"seed":seed,"profile":kind,"train":train,"test":test,"result":scores(w,test),"learner":w.summary()}

def main():
    p=argparse.ArgumentParser();p.add_argument("--out",required=True,type=Path);a=p.parse_args();raw=(HERE/"world_protocol.json").read_bytes();cfg=json.loads(raw)
    stable_regions={}
    for region in ("development","validation"):
        rr=[stable(seed,f,cfg) for seed in cfg[region+"_seeds"] for f in cfg["families"]]
        summary=sum_scores(rr,("initial","active","random"));stable_regions[region]={"worlds":len(rr),"records":rr,"summary":summary}
        print(region,json.dumps(summary,sort_keys=True),flush=True)
    shifted=[shift(s,k,cfg) for s in cfg["validation_seeds"] for k in cfg["shift_families"]]
    negatives=[negative(s,k) for s in cfg["validation_seeds"] for k in cfg["negative_families"]]
    shift_summary={}
    for k in cfg["shift_families"]:
        rr=[r for r in shifted if r["profile"]==k]
        shift_summary[k]={"detected":sum(r["first_detected_after"] is not None for r in rr),"worlds":len(rr),
            "forecast":{field:{pol:dict(sum((Counter(r[field]["summary"][pol]) for r in rr),Counter())) for pol in ("full","preferred")} for field in ("pre_change_forecasts","recovered","unaffected_before","unaffected_after")}}
    negative_summary={}
    for k in cfg["negative_families"]:
        rr=[r for r in negatives if r["profile"]==k];arms=("before","after_false","after_true") if k=="false_change_receipt" else ("result",)
        negative_summary[k]={arm:{pol:dict(sum((Counter(r[arm]["summary"][pol]) for r in rr),Counter())) for pol in ("full","preferred")} for arm in arms}
    print("shift",json.dumps(shift_summary,sort_keys=True),flush=True)
    print("negative",json.dumps(negative_summary,sort_keys=True),flush=True)
    data={"protocol_sha256":hashlib.sha256(raw).hexdigest(),"stable":stable_regions,"shift":{"summary":shift_summary,"records":shifted},"negative":{"summary":negative_summary,"records":negatives}}
    a.out.write_text(json.dumps(data,sort_keys=True,separators=(",",":"))+"\n",encoding="utf-8")
if __name__=="__main__":main()
