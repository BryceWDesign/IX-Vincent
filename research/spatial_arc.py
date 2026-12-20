"""All 400 public ARC-AGI-1 training tasks; exact match, held-out labels evaluator-only."""
import argparse, json, hashlib, zipfile
from collections import Counter
from pathlib import Path
from vincent.spatial import investigate_spatial
HERE=Path(__file__).parent
DATA=HERE/"third_party/arc-agi-1-training.zip"
POLICIES=("expanded_full","expanded_preferred","pixel_full","pixel_preferred")

def evaluate(data,split="training"):
    results=[];summary={k:Counter() for k in POLICIES}
    with zipfile.ZipFile(data) as z:
        names=sorted(n for n in z.namelist() if n.startswith(f"data/{split}/") and n.endswith(".json"))
        if len(names)!=400 or len(set(names))!=400:raise ValueError("expected 400 public tasks")
        for name in names:
            raw=z.read(name);example=json.loads(raw);train,test=example["train"],example["test"]
            # Only training labels and test inputs cross the runtime interface.
            model={"spatial":{"train":train,"queries":[r["input"] for r in test]}}
            try:report=investigate_spatial(model)
            except ValueError as e:
                # Explicit unsupported contract, not a passing task.
                report={"status":"unsupported","reason":str(e),"attempted_programs":0,"fitting_programs":0}
                for stage in ("expanded","pixel"):
                    report[stage]={"predictions":[{"full":None,"preferred":None} for _ in test]}
            scores={}
            for k in POLICIES:
                stage,policy=k.split("_")
                states=[]
                for p,t in zip(report[stage]["predictions"],test):
                    g=p[policy];state="withheld" if g is None else "correct" if g==t["output"] else "wrong"
                    states.append(state)
                summary[k].update(states);summary[k]["exact_task"]+=int(all(s=="correct" for s in states))
                scores[k]=states
            results.append({"id":Path(name).stem,"task_sha256":hashlib.sha256(raw).hexdigest(),"expected":[r["output"] for r in test],"scores":scores,"report":report})
            if len(results)%50==0:print(len(results),json.dumps(summary,sort_keys=True),flush=True)
    return {"dataset_sha256":hashlib.sha256(data.read_bytes()).hexdigest(),"task_count":len(results),"scope":f"Public ARC-AGI-1 {split} split; no official score; exact grid match; no tuning on task labels.","summary":summary,"records":results}

def main():
    p=argparse.ArgumentParser();p.add_argument("--out",type=Path,required=True);p.add_argument("--data",type=Path,default=DATA);p.add_argument("--split",choices=("training","evaluation"),default="training");a=p.parse_args()
    r=evaluate(a.data,a.split);a.out.write_text(json.dumps(r,sort_keys=True,separators=(",",":"))+"\n",encoding="utf-8")
    print(json.dumps(r["summary"],sort_keys=True),flush=True)
if __name__=="__main__":main()
