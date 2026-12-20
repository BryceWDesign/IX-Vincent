import argparse,hashlib,json,random
from pathlib import Path
from collections import Counter,defaultdict
from itertools import product
from vincent.factorization import investigate_factorization
from research.final_comparison import row,tally
HERE=Path(__file__).resolve().parent
PROTOCOL=HERE/"factorization_coverage_protocol.json"
def run(protocol=PROTOCOL):
    p=json.loads(protocol.read_text());records=[]
    for profile in p["profiles"]:
        for seed in p["seeds"]:
            rng=random.Random(f"coverage|{profile}|{seed}")
            perm=list(range(6));rng.shuffle(perm)
            order={"stable":0,"pair_shift":2,"triple_shift":3,"four_channel_shift":4,"cross_slot_pair":2,"cross_slot_triple":3}[profile]
            xs=list(product((0,1),repeat=6));rng.shuffle(xs)
            condition=tuple(perm[i] for i in (0,3)) if profile=="cross_slot_pair" else tuple(perm[i] for i in (0,3,1)) if profile=="cross_slot_triple" else tuple(perm[:order])
            def shifted(x):return bool(order) and all(x[i] for i in condition)
            def law(x):
                y=[x[i] for i in perm]
                return y[1+y[0]]^y[4+y[3]]^int(shifted(x))
            exposed=[x for x in xs if not shifted(x)]
            tr=exposed[:32];au=exposed[32:48]
            qs=[x for x in xs if x not in tr and x not in au]
            train=[row(x,law(x)) for x in tr];audit=[row(x,law(x)) for x in au];expected=[law(x) for x in qs]
            report=investigate_factorization({"factorization":{"channels":6,"coverage_order":p["coverage_order"],
                "observations":train,"audit":audit,"queries":[list(x) for x in qs]}})
            score={k:tally([r[k] for r in report["predictions"]],expected) for k in ("full","audited","coverage_audited")}
            records.append({"profile":profile,"seed":seed,"evaluator_permutation":perm,"evaluator_shift_condition":condition,
                            "train":train,"audit":audit,"queries":[list(x) for x in qs],"expected":expected,"report":report,"scores":score})
    summary=defaultdict(lambda:defaultdict(Counter))
    for r in records:
        for k,s in r["scores"].items():summary[r["profile"]][k].update(s)
    return {"protocol_sha256":hashlib.sha256(protocol.read_bytes()).hexdigest(),"summary":summary,"records":records}
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--out",type=Path,required=True);p.add_argument("--protocol",type=Path,default=PROTOCOL);a=p.parse_args()
    r=run(a.protocol);a.out.write_text(json.dumps(r,indent=2,sort_keys=True)+"\n",encoding="utf-8");print(json.dumps(r["summary"],indent=2))
