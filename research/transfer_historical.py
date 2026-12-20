"""Replay matched archived Zero v8 source/target receipts and held-out labels."""
import argparse,json,hashlib
from collections import Counter
from pathlib import Path
from vincent.transfer_learning import Instrument,run_target,project
from research.transfer_benchmark import score
HERE=Path(__file__).parent
def main():
    p=argparse.ArgumentParser();p.add_argument("--out",type=Path,required=True);a=p.parse_args()
    raw=(HERE/"transfer-historical-inputs.json").read_bytes();archive=json.loads(raw)
    cohorts={}
    for name,d in archive.items():
        instruments={s["seed"]:Instrument(s["train"]) for s in d["source"]}
        source_reports=[]
        for s in d["source"]:
            inst=instruments[s["seed"]];q=[r["input"] for r in s["heldout"]]
            result=inst.forecast(q);source_reports.append({"seed":s["seed"],"source_programs":len(inst.programs),"work":dict(inst.work),"heldout":score(result,s["heldout"]),"forecast":result})
        records=[]
        for row in d["cases"]:
            inst=instruments[row["source_seed"]];train=row["train"];test=row["heldout"];audit=row["audit"];queries=[r["input"] for r in test+audit]
            n=len(project(queries[0]))
            result={}
            for label,mode,compose,fallback,depth in (("abstract","abstract",False,False,2),("abstract_composition","abstract",True,False,2),("adaptive_composition","abstract",True,True,2),("fresh_two","fresh",False,False,2),("exact","exact",False,False,2),("fresh_bounded_deeper","fresh",False,False,3 if n<=4 else 2)):
                r=run_target(inst if mode!="fresh" else None,train,queries,mode,compose,fallback,depth)
                audit_result={"predictions":r["predictions"][len(test):]}
                result[label]={"report":r,"heldout":score(r,test),"audit":score(audit_result,audit),"target_depth":depth}
            zero={}
            for k,v in row["archived"].items():
                zero[k]=dict(Counter("withheld" if pred is None else "correct" if pred==t["output"] else "wrong" for pred,t in zip(v["predictions"],test)))
            records.append({"seed":row["seed"],"family":row["family"],"receipt_count":len(train),"test_count":len(test),"arms":result,"zero_archived":zero})
        summary={arm:{"heldout":{pol:dict(sum((Counter(r["arms"][arm]["heldout"][pol]) for r in records),Counter())) for pol in ("full","preferred")},"work":dict(sum((Counter(r["arms"][arm]["report"]["work"]) for r in records),Counter()))} for arm in records[0]["arms"]}
        zero={k:dict(sum((Counter(r["zero_archived"].get(k,{})) for r in records),Counter())) for k in sorted({k for r in records for k in r["zero_archived"]})}
        cohorts[name]={"source_reports":source_reports,"records":records,"vincent_summary":summary,"zero_archived":zero}
        print(name,json.dumps({k:v["heldout"] for k,v in summary.items()},sort_keys=True),"archived",zero,flush=True)
    result={"scope":"Historical Zero v8 abstract-arm observed receipts and matched held-out inputs. Archived Zero arms chose their own observations; this is retrospective matched input replay, not equal compute or identical inquiry. No Zero implementation copied.","inputs_sha256":hashlib.sha256(raw).hexdigest(),"cohorts":cohorts}
    a.out.write_text(json.dumps(result,sort_keys=True,separators=(",",":"))+"\n")
if __name__=="__main__":main()
