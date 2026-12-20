"""Rescore fresh independent Zero M5 public ARC replay and both Vincent modes.

Zero output must be made by the separate external project. This script never
uses Zero implementation or passes evaluation labels into Vincent.
"""
import argparse,gzip,hashlib,json,zipfile
from collections import Counter
from pathlib import Path
from vincent.spatial import investigate_spatial
HERE=Path(__file__).resolve().parent
DATA=HERE/"third_party/arc-agi-1-evaluation.zip"

def score(pred,expected):
    assert len(pred)==len(expected)
    s=Counter("withheld" if p is None else "correct" if p==y else "wrong" for p,y in zip(pred,expected))
    s["exact_task"]=int(s["correct"]==len(expected));return dict(s)

def run(zero_live,zero_archive):
    raw=gzip.decompress(zero_live.read_bytes());archived=gzip.decompress(zero_archive.read_bytes())
    z=json.loads(raw)
    if len(z["ids"])!=400 or len(set(z["ids"]))!=400:raise ValueError("expected full public evaluation")
    v=json.loads((HERE/"spatial-arc-evaluation-results.json").read_text(encoding="utf-8"))
    base={r["id"]:r for r in v["records"]};assert set(base)==set(z["ids"])
    rows=[];scores={};solved={}
    with zipfile.ZipFile(DATA) as data:
        zero={k:{r["id"]:r for r in v} for k,v in z["arms"].items()}
        for idx,task_id in enumerate(sorted(base)):
            b=data.read(f"data/evaluation/{task_id}.json");t=json.loads(b)
            query=[r["input"] for r in t["test"]];expected=[r["output"] for r in t["test"]]
            assert base[task_id]["task_sha256"]==hashlib.sha256(b).hexdigest()
            assert base[task_id]["expected"]==expected
            m={"spatial":{"train":t["train"],"queries":query,"representation":"orientation"}}
            try:
                r=investigate_spatial(m);pp=r["expanded"]["predictions"];attempted=r["attempted_programs"];state=r["status"]
            except ValueError:
                pp=[{"full":None,"preferred":None} for _ in query];attempted=0;state="unsupported"
            arms={f"vincent_baseline_{p}":[x[p] for x in base[task_id]["report"]["expanded"]["predictions"]] for p in ("full","preferred")}
            arms.update({f"vincent_orientation_{p}":[x[p] for x in pp] for p in ("full","preferred")})
            row={"id":task_id,"expected":expected,"orientation_attempted_programs":attempted,"orientation_status":state,"predictions":arms}
            for arm,bank in zero.items():
                assert len(bank)==400 and set(bank)==set(base)
                pred=bank[task_id]["result"]["predictions"]
                counts=score(pred,expected)
                assert all(counts.get(k,0)==v for k,v in bank[task_id]["score"].items())
                arms["zero_live_"+arm]=pred
            for k,p in arms.items():
                c=score(p,expected);scores.setdefault(k,Counter()).update(c)
                if c["exact_task"]:solved.setdefault(k,[]).append(task_id)
            rows.append(row)
            if (idx+1)%100==0:print(idx+1,flush=True)
    vsol=set(solved.get("vincent_baseline_preferred",[]))
    overlap={k:{"shared":sorted(vsol&set(s)),"vincent_only":sorted(vsol-set(s)),"other_only":sorted(set(s)-vsol)} for k,s in solved.items() if k.startswith("zero")}
    return {"scope":"Same 400 public evaluation tasks, all 419 test grids, exact task/grid scoring. Baseline Vincent replayed separately; optional orientation mode evaluated without tuning, exploratory since these are already public/previously exposed tasks. All five Zero M5 arms rerun on independent native runtime and output rescored against the same neutral task labels. Not blind or equal compute.",
            "dataset_sha256":hashlib.sha256(DATA.read_bytes()).hexdigest(),
            "zero_decompressed_sha256":hashlib.sha256(raw).hexdigest(),
            "zero_archive_decompressed_sha256":hashlib.sha256(archived).hexdigest(),
            "zero_live_equals_archive":raw==archived,"scores":scores,"solved":solved,"overlap":overlap,"records":rows}
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--zero-live",type=Path,required=True);p.add_argument("--zero-archive",type=Path,required=True);p.add_argument("--out",type=Path,required=True);a=p.parse_args()
    r=run(a.zero_live,a.zero_archive);a.out.write_text(json.dumps(r,sort_keys=True,separators=(",",":"))+"\n",encoding="utf-8")
    print(json.dumps(r["scores"],sort_keys=True))
