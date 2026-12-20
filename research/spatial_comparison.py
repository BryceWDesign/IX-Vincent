"""Re-score neutral Zero v10 archival output and compare matched public tasks."""
import argparse,json,hashlib,zipfile
from pathlib import Path
HERE=Path(__file__).parent
def main():
    p=argparse.ArgumentParser();p.add_argument("--out",required=True,type=Path);p.add_argument("--vincent",type=Path,default=HERE/"spatial-arc-evaluation-results.json");a=p.parse_args()
    raw=(HERE/"zero-v10-spatial-archived-predictions.json").read_bytes();z=json.loads(raw)
    v=json.loads(a.vincent.read_text());assert len(v["records"])==400
    targets={x["id"]:x for x in v["records"]}
    assert set(targets)==set(z["ids"])
    with zipfile.ZipFile(HERE/"third_party/arc-agi-1-evaluation.zip") as data:
        for k,row in targets.items():
            b=data.read(f"data/evaluation/{k}.json")
            assert row["task_sha256"]==hashlib.sha256(b).hexdigest()
            assert row["expected"]==[x["output"] for x in json.loads(b)["test"]]
    arms={}
    for pol in ("expanded_full","expanded_preferred","pixel_full","pixel_preferred"):
        stage,policy=pol.split("_");solved=set();counts={x:0 for x in ("correct","wrong","withheld","exact_task")}
        for k,row in targets.items():
            pred=[p[policy] for p in row["report"][stage]["predictions"]]
            assert len(pred)==len(row["expected"])
            states=["withheld" if p is None else "correct" if p==e else "wrong" for p,e in zip(pred,row["expected"])]
            assert states==row["scores"][pol]
            for st in states:counts[st]+=1
            if all(st=="correct" for st in states):solved.add(k);counts["exact_task"]+=1
        assert all(counts[k]==v["summary"][pol].get(k,0) for k in counts)
        arms["vincent_"+pol]={"score":counts,"solved":sorted(solved)}
    vsol=set(arms["vincent_expanded_preferred"]["solved"])
    for name,rs in z["arms"].items():
        assert len(rs)==400 and {r["id"] for r in rs}==set(targets)
        counts={x:0 for x in ("correct","wrong","withheld","exact_task")};solved=set()
        for row in rs:
            expected=targets[row["id"]]["expected"];pred=row["predictions"];assert len(expected)==len(pred)
            states=["withheld" if p is None else "correct" if p==e else "wrong" for p,e in zip(pred,expected)]
            result={k:states.count(k) for k in ("correct","wrong","withheld")};result["exact_task"]=int(all(s=="correct" for s in states))
            assert result==row["score"]
            for k,n in result.items():counts[k]+=n
            if result["exact_task"]:solved.add(row["id"])
        arms["zero_archived_"+name]={"score":counts,"solved":sorted(solved),"overlap_with_vincent_preferred":sorted(solved&vsol),"vincent_only":sorted(vsol-solved),"zero_only":sorted(solved-vsol)}
    result={"scope":"Same 400 public evaluation tasks, 419 test grids. Archival Zero outputs rescored against original target labels; not live runtime and no equal-compute claim. Neither is an official or blind ARC result.","zero_neutral_records_sha256":hashlib.sha256(raw).hexdigest(),"arms":arms}
    a.out.write_text(json.dumps(result,sort_keys=True,indent=2)+"\n",encoding="utf-8")
    for name,r in arms.items():print(name,r["score"])
if __name__=="__main__":main()
