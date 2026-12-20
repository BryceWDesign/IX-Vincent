"""Targeted post-comparison intervention with fresh hidden channel maps."""
import argparse,hashlib,json,random,subprocess,sys,tempfile
from pathlib import Path
from itertools import product
from collections import Counter,defaultdict
from vincent.factorization import investigate_factorization
from vincent.numeric import investigate_numeric
from research.final_comparison import RUNNER,tally,audited,row
HERE=Path(__file__).resolve().parent
PROTOCOL=HERE/"factorization_protocol.json"

def f_report(train,au,qs):
    return investigate_factorization({"factorization":{"channels":6,"observations":train,"audit":au,"queries":qs}})
def f_score(report,expected):
    return {k:tally([r[k] for r in report["predictions"]],expected) for k in ("full","audited")}

def run(zero=None):
    p=json.loads(PROTOCOL.read_text());records=[]
    for f in p["profiles"]:
        for seed in p["seeds"]:
            rng=random.Random(f"factor|{f}|{seed}")
            perm=list(range(6));rng.shuffle(perm)
            all_x=list(product((0,1),repeat=6));random_map={x:rng.randrange(2) for x in all_x}
            rng.shuffle(all_x)
            def law(x):
                y=[x[i] for i in perm]
                a=y[1+y[0]];b=y[4+y[3]]
                if f=="native_gated_xor":return a^b
                if f=="swapped_gated_xor":return y[2-y[0]]^y[5-y[3]]
                if f=="gated_and":return a&b
                if f=="gated_or":return a|b
                if f=="random_table":return random_map[x]
                if f=="coherent_shift":return (a^b)^int(y[0]==y[3]==1)
                raise ValueError(f)
            if f=="coherent_shift":
                qs=[x for x in all_x if x[perm[0]]==x[perm[3]]==1]
                pool=[x for x in all_x if x not in qs];tr=pool[:32];au=pool[32:]
            else:tr=all_x[:32];au=all_x[32:48];qs=all_x[48:]
            train=[row(x,law(x)) for x in tr];audit=[row(x,law(x)) for x in au];labels=[law(x) for x in qs]
            full=f_report(train,audit,[list(x) for x in qs]);sparse=f_report(train[:16],audit,[list(x) for x in qs])
            nv=investigate_numeric({"numeric":{"observations":train,"queries":[list(x) for x in au+qs],"eligible":[]}})
            nt=[law(x) for x in au+qs]
            scores={"factor":f_score(full,labels),"factor_sparse":f_score(sparse,labels)}
            for mode in ("full","preferred"):
                preds=[x[mode] for x in nv["predictions"]];gate,gated=audited(preds,nt,16)
                scores["numeric_"+mode]={"full":tally(preds[16:],labels),"audited":tally(gated,labels)}
            records.append({"profile":f,"seed":seed,"evaluator_channel_permutation":perm,"train":train,"audit":audit,
                            "queries":[list(x) for x in qs],"expected":labels,"factor":full,"factor_sparse":sparse,
                            "numeric_predictions":nv["predictions"],"scores":scores})
    errors=[]
    if zero:
        requests=[{"mode":"raw_pair","id":f"factor{i}","train":r["train"],
                   "queries":[x["x"] for x in r["audit"]]+r["queries"]} for i,r in enumerate(records)]
        with tempfile.TemporaryDirectory() as d:
            file=Path(d)/"runner.py";file.write_text(RUNNER,encoding="utf-8")
            z=subprocess.run([sys.executable,str(file),str(zero.resolve())],input=json.dumps(requests),
                             capture_output=True,text=True,check=True,timeout=300)
            result=json.loads(z.stdout)
        assert result["version"]=="10.0.0" and len(result["records"])==len(records)
        for r,v in zip(records,result["records"]):
            r["zero"]=v
            if "error" in v:errors.append({"profile":r["profile"],"seed":r["seed"],"error":v})
            truth=[x["y"] for x in r["audit"]]+r["expected"]
            for mode in ("tree","table"):
                preds=v.get(mode,{}).get("predictions",[None]*32);gate,gated=audited(preds,truth,16)
                r["scores"]["zero_"+mode]={"full":tally(preds[16:],r["expected"]),"audited":tally(gated,r["expected"])}
    summary=defaultdict(lambda:defaultdict(lambda:defaultdict(Counter)))
    for r in records:
        for name,policies in r["scores"].items():
            for policy,s in policies.items():summary[r["profile"]][name][policy].update(s)
    previous=json.loads((HERE/"final-comparison-results.json").read_text());retro=[]
    for c in previous["cases"]:
        q=c["request"]
        if q["mode"]!="raw_pair":continue
        n=c["audit_count"];au=[row(x,y) for x,y in zip(q["queries"][:n],c["expected"][:n])]
        res=f_report(q["train"],au,q["queries"][n:])
        retro.append({"id":q["id"],"profile":c["family"],"seed":c["seed"],"scores":f_score(res,c["expected"][n:]),
                      "report":res})
    retro_summary=defaultdict(Counter)
    for r in retro:
        for mode,s in r["scores"].items():retro_summary[mode].update(s)
    return {"protocol_sha256":hashlib.sha256(PROTOCOL.read_bytes()).hexdigest(),"external_zero":bool(zero),
            "errors":errors,"summary":summary,"records":records,
            "original_pair_retrospective":{"summary":retro_summary,"records":retro}}
if __name__=="__main__":
    a=argparse.ArgumentParser();a.add_argument("--zero",type=Path);a.add_argument("--out",type=Path,required=True);p=a.parse_args()
    r=run(p.zero);p.out.write_text(json.dumps(r,indent=2,sort_keys=True)+"\n",encoding="utf-8")
    print(json.dumps(r["summary"],indent=2));print("retrospective",r["original_pair_retrospective"]["summary"]);print("errors",r["errors"])
