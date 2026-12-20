"""Fresh authored source conflict / epoch controls, identical evidence streams."""
import argparse,copy,json,random
from collections import Counter
from pathlib import Path
from vincent.world import World,CorroboratedWorld
from research.world_benchmark import generate,record,scores
HERE=Path(__file__).parent
def run(seed,profile,cfg):
    rng=random.Random(f"corroboration|{seed}|{profile}");fs=("mav","zic");t="rup"
    f="conditional_copy" if profile=="subtle_shift" else "copy"
    g="conditional_reverse" if profile=="subtle_shift" else "difference"
    train=[record(generate(rng,fs,t),fs,f) for _ in range(cfg["train"])]
    truth=g if profile in ("genuine_shift","subtle_shift") else f
    test=[record(generate(rng,fs,t,True),fs,truth) for _ in range(cfg["heldout"])]
    incoming=[]
    for i in range(cfg["incoming"]):
        q=generate(rng,fs,t)
        law=g if profile in ("genuine_shift","subtle_shift","coherent_false_batch") else f
        r=record(q,fs,law)
        if profile=="single_false_receipt" and i==0:r["observed"][q["action"][2]][fs[0]]+=997
        incoming.append(r)
    result={"seed":seed,"profile":profile,"train":train,"heldout":test,"incoming":incoming}
    for name,cls in (("immediate",World),("corroborated",CorroboratedWorld)):
        w=cls(train);before=scores(w,test);events=[];trajectory=[]
        for r in incoming:
            events.append(w.observe(r));trajectory.append(scores(w,test)["summary"])
        result[name]={"before":before,"events":events,"trajectory":trajectory,"final":scores(w,test),"learner":w.summary()}
    return result
def main():
    p=argparse.ArgumentParser();p.add_argument("--out",type=Path,required=True);a=p.parse_args();cfg=json.loads((HERE/"world_corroboration_protocol.json").read_text())
    records=[run(s,profile,cfg) for s in cfg["seeds"] for profile in cfg["profiles"]];summary={}
    for profile in cfg["profiles"]:
        rr=[r for r in records if r["profile"]==profile]
        summary[profile]={name:{policy:dict(sum((Counter(r[name]["final"]["summary"][policy]) for r in rr),Counter())) for policy in ("full","preferred")} for name in ("immediate","corroborated")}
    print(json.dumps(summary,sort_keys=True),flush=True)
    a.out.write_text(json.dumps({"summary":summary,"records":records},sort_keys=True,separators=(",",":"))+"\n",encoding="utf-8")
if __name__=="__main__":main()
