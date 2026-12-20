"""A post-control, predeclared fresh check of optional orientation-invariant hypotheses."""
import json,random,argparse
from pathlib import Path
from vincent.spatial import investigate_spatial
from research.spatial_controls import pair
from research.spatial_benchmark import score,task,counts
HERE=Path(__file__).parent

def main():
    p=argparse.ArgumentParser();p.add_argument("--out",type=Path,required=True);a=p.parse_args()
    cfg=json.loads((HERE/"spatial_orientation_protocol.json").read_text())
    records=[]
    for seed in cfg["seeds"]:
        for profile in cfg["profiles"]:
            rng=random.Random(f"orientation|{profile}|{seed}")
            train=[pair(rng,profile) for _ in range(cfg["train_examples"])]
            eligible=[pair(rng,profile,i%2==0) for i in range(cfg["eligible_examples"])]
            test=[pair(rng,profile,True) for _ in range(cfg["queries"])]
            random_choice=random.Random(f"same-budget|{profile}|{seed}").choice(eligible)
            scores={};reports={}
            for mode in ("baseline","orientation"):
                def run(xs,pool):
                    m=task(xs,pool,test);m["spatial"]["representation"]=mode
                    return investigate_spatial(m)
                initial=run(train,eligible)
                suggestion=initial["next_inquiry"]
                chosen=next((e for e in eligible if suggestion and e["input"]==suggestion["input"]),eligible[0])
                active=run(train+[chosen],[])
                randomized=run(train+[random_choice],[])
                for label,result in (("initial",initial),("active",active),("random",randomized)):
                    scores[f"{mode}_{label}"]=score(result,test)
                reports[mode]={"initial":initial,"chosen":chosen,"active":active,"random":randomized}
            records.append({"seed":seed,"profile":profile,"train":train,"eligible":eligible,"test":test,"random_choice":random_choice,"scores":scores,"reports":reports})
    summary={profile:counts([r["scores"] for r in records if r["profile"]==profile]) for profile in cfg["profiles"]}
    a.out.write_text(json.dumps({"summary":summary,"records":records},sort_keys=True,separators=(",",":"))+"\n",encoding="utf-8")
    print(json.dumps(summary,sort_keys=True),flush=True)
if __name__=="__main__":main()
