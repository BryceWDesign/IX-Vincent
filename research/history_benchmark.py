"""Evaluator-only finite hidden machines and reset traces; no true state IDs exposed."""
import argparse,copy,hashlib,json,random
from collections import Counter
from pathlib import Path
from vincent.history import investigate_history
HERE=Path(__file__).parent

def machine(seed,kind):
    r=random.Random(f"{seed}|{kind}");a=r.sample(["vak","tul","mez","nib","pak","zun","dak"],3);n=3 if kind in ("cycle","random_three") else 2
    if kind=="toggle":
        table={(s,k):((1-s if i==0 else s),(s if i==1 else 0)) for s in range(n) for i,k in enumerate(a)}
    elif kind=="latch":table={(s,k):((1 if i==0 else 0 if i==1 else s),(s if i==2 else 0)) for s in range(n) for i,k in enumerate(a)}
    elif kind=="cycle":table={(s,k):(((s+1)%3 if i==0 else 0 if i==1 else s),(s if i==2 else 0)) for s in range(n) for i,k in enumerate(a)}
    elif kind=="gate":table={(s,k):((1-s if i==0 else 0 if i==2 else s),(s if i==1 else 1-s if i==2 else 0)) for s in range(n) for i,k in enumerate(a)}
    else:
        # Random complete transition law with guaranteed cycle action and state-revealing response action.
        table={(s,k):((s+1)%n if i==0 else r.randrange(n),s if i==1 else r.randrange(3)) for s in range(n) for i,k in enumerate(a)}
    return a,table

def oracle(a,table):
    s=0;out=[]
    for k in a:s,o=table[(s,k)];out.append(o)
    return {"actions":a,"outputs":out}

def run(train,pool,test,cfg):
    return investigate_history({"history":{"traces":train,"queries":[x["actions"] for x in test],"eligible":[x["actions"] for x in pool],"max_states":cfg["max_states"],"search_limit":cfg["search_limit"]}})

def scored(r,test):
    return {k:dict(Counter("withheld" if p["prediction"] is None else "correct" if p["prediction"]==t["outputs"] else "wrong" for p,t in zip(r[k],test))) for k in ("predictions","stateless")}

def world(seed,kind,cfg):
    a,table=machine(seed,kind);r=random.Random(f"traces|{seed}|{kind}")
    length=cfg["trace_length"]
    def gen(n,long=0):return [oracle([r.choice(a) for _ in range(length+long+r.randrange(3))],table) for _ in range(n)]
    train=gen(cfg["train_traces"]);pool=gen(cfg["pool_traces"]);test=gen(cfg["query_traces"],3)
    initial=run(train,pool,test,cfg)
    out={"seed":seed,"family":kind,"train":train,"pool":pool,"test":test,"initial":{"result":initial,"score":scored(initial,test)}}
    for arm in ("active","random"):
        ts=copy.deepcopy(train);ps=copy.deepcopy(pool);result=initial;chos=[];rng=random.Random(f"history-random|{seed}|{kind}")
        for i in range(cfg["extra_traces"]):
            index=(result["next_inquiry"]["index"] if result["next_inquiry"] else 0) if arm=="active" else rng.randrange(len(ps))
            chosen=ps.pop(index);ts.append(chosen);chos.append(chosen);result=run(ts,ps,test,cfg)
        out[arm]={"result":result,"score":scored(result,test),"chosen":chos}
    return out

def main():
    p=argparse.ArgumentParser();p.add_argument("--out",type=Path,required=True);a=p.parse_args();raw=(HERE/"history_protocol.json").read_bytes();cfg=json.loads(raw)
    regions={}
    for part in ("development","validation"):
        rows=[world(seed,f,cfg) for seed in cfg[part+"_seeds"] for f in cfg["families"]]
        summary={arm:{pol:dict(sum((Counter(r[arm]["score"][pol]) for r in rows),Counter())) for pol in ("predictions","stateless")} for arm in ("initial","active","random")}
        statuses={arm:dict(Counter(r[arm]["result"]["status"] for r in rows)) for arm in ("initial","active","random")}
        regions[part]={"worlds":len(rows),"summary":summary,"statuses":statuses,"records":rows}
        print(part,json.dumps(summary,sort_keys=True),"statuses",statuses,flush=True)
    # Direct controls: identical reset trace with two labels, novel action, k=1 on history dependence.
    controls={
        "contradictory_reset":investigate_history({"history":{"traces":[{"actions":["a"],"outputs":[0]},{"actions":["a"],"outputs":[1]}],"queries":[["a"]]}}),
        "novel_action":investigate_history({"history":{"traces":[{"actions":["a","a"],"outputs":[0,1]}],"queries":[["novel"]]}}),
        "beyond_bound":investigate_history({"history":{"traces":[{"actions":["a"]*5,"outputs":[0,1,2,3,4]}],"queries":[["a","a"]],"max_states":4}}),
        "forced_limit":investigate_history({"history":{"traces":[{"actions":["a","a"],"outputs":[0,1]}],"queries":[["a"]],"search_limit":1}})
    }
    print("controls",{k:v["status"] for k,v in controls.items()},flush=True)
    a.out.write_text(json.dumps({"protocol_sha256":hashlib.sha256(raw).hexdigest(),"regions":regions,"controls":controls},sort_keys=True,separators=(",",":"))+"\n",encoding="utf-8")
if __name__=="__main__":main()
