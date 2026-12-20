"""Test novelty-first inquiry without reading any unselected target label."""
import argparse,json,random
from collections import Counter
from pathlib import Path
from vincent.transfer_learning import challenge_probe,run_target
from research.transfer_benchmark import source,integer_row,law,receipt,score
HERE=Path(__file__).parent

def run(seed,profile,cfg):
    src_config={"source_train":8,"source_heldout":8}
    inst,sr,st=source(seed,"sum_div",src_config)
    rng=random.Random(f"challenge|{seed}|{profile}")
    def example(sign=None):
        v=integer_row(rng,"sum_div")
        if sign is not None:v[0]=sign*(abs(v[0])+1)
        kind="product_sub" if profile=="unrelated" or (profile=="misleading_prefix" and v[0]<0) else "sum_div"
        return receipt(v,law(kind,v))
    start=[example(1)]
    pool=[example(1 if i%2==0 else -1) for i in range(cfg["pool"])]
    test=[example(-1 if profile=="misleading_prefix" else None) for _ in range(cfg["queries"])]
    # Only pool inputs passed to learner. The evaluator returns chosen receipt.
    choice=challenge_probe(inst,start,[r["input"] for r in pool])
    idx=choice["index"] if choice else 0
    ridx=random.Random(f"random|{seed}|{profile}").randrange(len(pool))
    out={"seed":seed,"profile":profile,"source":sr,"source_work":dict(inst.work),"initial":start,"pool":pool,"test":test,"probe":choice,"random_index":ridx}
    for arm,i in (("challenge",idx),("random",ridx)):
        r=run_target(inst,start+[pool[i]],[x["input"] for x in test],"abstract",False,True,2)
        out[arm]={"report":r,"score":score(r,test),"selected":pool[i]}
    return out

def main():
    p=argparse.ArgumentParser();p.add_argument("--out",type=Path,required=True);a=p.parse_args();cfg=json.loads((HERE/"transfer_challenge_protocol.json").read_text())
    records=[run(seed,profile,cfg) for seed in cfg["seeds"] for profile in cfg["profiles"]]
    summary={profile:{arm:{"score":{pol:dict(sum((Counter(r[arm]["score"][pol]) for r in records if r["profile"]==profile),Counter())) for pol in ("full","preferred")},"adapted_worlds":sum(r[arm]["report"]["adapted"] for r in records if r["profile"]==profile)} for arm in ("challenge","random")} for profile in cfg["profiles"]}
    print(json.dumps(summary,sort_keys=True),flush=True)
    a.out.write_text(json.dumps({"summary":summary,"records":records},sort_keys=True,separators=(",",":"))+"\n",encoding="utf-8")
if __name__=="__main__":main()
