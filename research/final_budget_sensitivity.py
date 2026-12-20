"""Increase the external native Zero work grant without changing Vincent or data."""
import argparse,json,hashlib,subprocess,sys,tempfile
from pathlib import Path
from collections import Counter,defaultdict
from research.final_comparison import RUNNER,tally
HERE=Path(__file__).resolve().parent
PROTOCOL=HERE/"final_budget_sensitivity_protocol.json"

# Native transfer-inquiry specialist as a separate arm, no evidence changes.
EXTRA=r'''
    if mode=="transfer_specialist":
        from ix_zero.transfer_inquiry import search
        observed={st.data(r["x"]):st.data(r["y"]) for r in q["train"]}
        r=search(observed,work=q["grant"])
        return {"predictions":candidate_predictions(r["terms"],q["queries"],{}),"search":r}
'''
RUNNER2=RUNNER.replace('    if mode=="open":',EXTRA+'    if mode=="open":')
def run(zero,kind):
    source=json.loads((HERE/"final-comparison-results.json").read_text())
    cases=[];wanted={}
    for c in source["cases"]:
        q=c["request"]
        if q["mode"]!=kind:continue
        if kind=="capability":
            key=(c["source_file"],c["family"])
            wanted.setdefault(key,c["seed"])
            if c["seed"]!=wanted[key]:continue
        item={"case_id":q["id"],"family":c["family"],"stage":c.get("stage"),"source_scores":c["scores"],
              "expected":c["expected"],"request":dict(q,grant=180000 if kind=="numeric" else 240000)}
        cases.append(item)
        if kind=="numeric":
            cases.append({**item,"request":dict(q,mode="transfer_specialist",grant=100000)})
    with tempfile.TemporaryDirectory() as d:
        f=Path(d)/"adapter.py";f.write_text(RUNNER2)
        r=subprocess.run([sys.executable,str(f),str(zero.resolve())],input=json.dumps([c["request"] for c in cases]),
                         text=True,capture_output=True,check=True,timeout=900)
        results=json.loads(r.stdout)
    assert results["version"]=="10.0.0" and len(results["records"])==len(cases)
    summary=defaultdict(lambda:defaultdict(Counter));errors=[]
    for c,r in zip(cases,results["records"]):
        c["zero"]=r;q=c["request"];arm=q["mode"];mode="audited" if kind=="capability" else "preferred"
        if "error" in r:errors.append({"case":c["case_id"],"arm":arm,"error":r})
        group=arm+(":"+str(c["stage"]) if kind=="capability" else "")
        preds=r.get("predictions",{}).get(mode,[None]*len(c["expected"]))
        c["score"]=tally(preds,c["expected"])
        summary[group]["zero"].update(c["score"])
        summary[group]["vincent"].update(c["source_scores"]["vincent_preferred"])
        if "search" in r:summary[group]["work"].update({"search_work":r["search"].get("evaluations",r["search"].get("work",0))})
    return {"protocol_sha256":hashlib.sha256(PROTOCOL.read_bytes()).hexdigest(),"kind":kind,"summary":summary,"errors":errors,"records":cases}
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--zero",type=Path,required=True);p.add_argument("--kind",choices=("numeric","capability"),required=True);p.add_argument("--out",type=Path,required=True);a=p.parse_args()
    r=run(a.zero,a.kind);a.out.write_text(json.dumps(r,indent=2,sort_keys=True)+"\n",encoding="utf-8")
    print(json.dumps(r["summary"],indent=2));print("errors:",r["errors"])
