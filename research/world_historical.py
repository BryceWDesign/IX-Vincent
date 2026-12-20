"""Matched replay of prior opaque-world observable receipts, not a Zero solver."""
import argparse,copy,hashlib,json,random
from collections import Counter
from pathlib import Path
from vincent.world import World
from research.world_benchmark import scores,select
HERE=Path(__file__).parent
def remap(row,old="tal2",new="tal"):
    r=copy.deepcopy(row)
    if r["action"][1]==old:r["action"][1]=new
    return r

def archived(rows):
    c=Counter()
    for r in rows:
        p=r["zero_prediction"];c["withheld" if p is None else "correct" if p==r["observed"] else "wrong"]+=1
    return dict(c)

def fit(w,data,remap_token=False):
    transform=remap if remap_token else copy.deepcopy
    for r in data["train"]:w.observe(transform(r))
    pool=[transform(r) for r in data["pool"]]
    test=[transform(r) for r in data["scores"]]
    audit=[transform(r) for r in data["audit"]]
    before=scores(w,test)
    picks,events=select(w,pool,data["query_budget"],"active",random.Random(0))
    return {"initial":before,"chosen":picks,"events":events,"audit":scores(w,audit),"test":scores(w,test),"zero_archived":archived(data["scores"]),"learner":w.summary()}

def replay(w,request,shifted):
    start=request["start"];goal=request["goal"]
    result={}
    for policy in ("full","preferred"):
        p=w.plan(start,goal,policy,request["max_depth"],request["state_budget"])
        s=copy.deepcopy(start)
        for a,t,b in p.get("actions") or []:
            prior=copy.deepcopy(s)
            # Independent forward replay of already documented historical evaluator laws.
            if t=="tal":s[b]["mur"]=prior[a]["mur"]-prior[b]["mur"] if shifted else prior[a]["mur"]
            elif t=="vrek":s[a]["pel"],s[b]["pel"]=prior[b]["pel"],prior[a]["pel"]
            elif t=="sorn":
                if prior[a]["pel"]<prior[b]["pel"]:s[b]["mur"]=prior[a]["mur"]
            else:raise ValueError("unknown historical token")
        result[policy]={"plan":p,"actual_final":s,"goal_achieved":all(s[n][f]==v for n,fs in goal.items() for f,v in fs.items())}
    return result

def main():
    p=argparse.ArgumentParser();p.add_argument("--out",type=Path,required=True);a=p.parse_args()
    raw=(HERE/"world-historical-inputs.json").read_bytes();d=json.loads(raw);w=World()
    initial={k:fit(w,d["initial"][k]) for k in ("tal","vrek","sorn")}
    plan=replay(w,d["initial_plan"]["request"],False)
    before={"vincent":scores(w,d["shift_before"]),"zero":archived(d["shift_before"])}
    challenge=w.observe(d["challenge"])
    after={"vincent":scores(w,d["shift_after"]),"zero":archived(d["shift_after"])}
    recovery=fit(w,d["recovery"],True)
    recovered_plan=replay(w,d["recovered_plan"]["request"],True)
    result={"scope":"Archived Zero v7 unfamiliar-world receipts and predictions. Exact matched input/labels, maximum 32 probes; same-token Vincent recovery rather than original fresh lexeme. Neutral recorded data, not live Zero runtime.", "source_receipts_sha256":hashlib.sha256(raw).hexdigest(),"initial":initial,"initial_plan":plan,"shift_before":before,"challenge":challenge,"shift_after":after,"recovery":recovery,"recovered_plan":recovered_plan}
    a.out.write_text(json.dumps(result,sort_keys=True,separators=(",",":"))+"\n",encoding="utf-8")
    for k,r in initial.items():print(k,r["test"]["summary"],r["zero_archived"],"audit",r["audit"]["summary"],flush=True)
    print("first plan",{k:r["goal_achieved"] for k,r in plan.items()})
    print("before",before["vincent"]["summary"],before["zero"],"after",after["vincent"]["summary"],after["zero"],"challenge",challenge)
    print("recovery",recovery["test"]["summary"],recovery["zero_archived"],"plan",{k:r["goal_achieved"] for k,r in recovered_plan.items()})
if __name__=="__main__":main()
