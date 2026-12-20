"""Fresh recombination of two separately acquired source operations."""
import argparse
import hashlib
import json
from pathlib import Path
import random
from research.capability_benchmark import oracle, task, vectors, wrap, summaries
from vincent.capability import CapabilityLibrary

HERE=Path(__file__).parent
PROTOCOL=HERE/"capability_recombination_protocol.json"

def run():
    p=json.loads(PROTOCOL.read_text());records=[];challenges=[]
    for f in p["families"]:
        a,b=f["a"],f["b"]
        c=[op for t in f["c"] for op in (a if t=="A" else b)]
        d=[op for t in f["d"] for op in (a if t=="A" else b if t=="B" else c)]
        for seed in p["seeds"]:
            rng=random.Random(seed*719+sum(map(ord,f["name"])));seen=set();lib=CapabilityLibrary();ids=[];source_records=[]
            for i,program in enumerate((a,b,c,d),1):
                st,ys=task(lambda v:oracle(program,v),rng,seen,p)
                # Save prior ids, then learn. Ablations must never see current target's promotion.
                prior=set(ids)
                r=lib.learn(st)
                arms={"cumulative":wrap(r,ys),"fresh_two":wrap(CapabilityLibrary().learn(st,promote=False),ys)}
                if i>=3:
                    arms["fresh_four"]=wrap(CapabilityLibrary().learn(st,depth=4,promote=False),ys)
                    if i==3:
                        arms["only_a"]=wrap(lib.learn(st,promote=False,allowed={ids[0]}-{None}),ys)
                        arms["only_b"]=wrap(lib.learn(st,promote=False,allowed={ids[1]}-{None}),ys)
                    else:
                        arms["without_combination"]=wrap(lib.learn(st,promote=False,allowed=set(ids[:2])-{None}),ys)
                issued=r["issued"];ids.append(issued["id"] if issued else None)
                record={"family":f["name"],"seed":seed,"stage":i,"evaluator_program":program,
                        "prior_ids":sorted(prior-{None}),"source_ids":list(ids),"observations":st,
                        "heldout_outputs":ys,"arms":arms,"library":lib.snapshot()}
                records.append(record);source_records.append(record)
            old=lib.snapshot();x=vectors(rng,1,seen)[0];y=oracle(a,x);y[0]+=77
            response=lib.challenge({"capability":ids[0],"receipt":{"input":x,"output":y}}) if ids[0] else None
            challenges.append({"family":f["name"],"seed":seed,"source_ids":ids,"before":old,"receipt":{"input":x,"output":y},"response":response,"after":lib.snapshot()})
    return {"protocol_sha256":hashlib.sha256(PROTOCOL.read_bytes()).hexdigest(),"summary":summaries(records),
            "records":records,"challenges":challenges}

if __name__=="__main__":
    ap=argparse.ArgumentParser();ap.add_argument("--out",type=Path,default=HERE/"capability-recombination-results.json");args=ap.parse_args()
    r=run();args.out.write_text(json.dumps(r,indent=2,sort_keys=True)+"\n",encoding="utf-8");print(json.dumps(r["summary"],sort_keys=True))
