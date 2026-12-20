"""Live, separate-process comparison of unchanged Vincent and external Zero.
Only neutral observation/probe requests cross into Zero; no held-out labels.
No Zero code is linked to Vincent. Requires a separately obtained Zero release.
"""
import argparse
from collections import Counter, defaultdict
import hashlib
from itertools import product
import json
from pathlib import Path
import random
import subprocess
import sys
import tempfile
from vincent.numeric import investigate_numeric
from vincent.independence import investigate as investigate_boolean
from vincent.dialogue import converse
from vincent.capability import CapabilityLibrary
from research.numeric_benchmark import oracle, make_rows

HERE = Path(__file__).resolve().parent
PROTOCOL = HERE / "final_comparison_protocol.json"

# External evaluator adapter. Calls documented existing public/native Zero
# mechanisms in a fresh process; source of these mechanisms is not bundled.
RUNNER = r'''
import os,sys,json
sys.path.insert(0,sys.argv[1])
from ix_zero import __version__
from ix_zero import adaptive as a, structural as st
from ix_zero.cumulative_v10 import fit_raw_tree, fit, raw_features, Trace
from ix_zero.research_workspace import ResearchWorkspace
from ix_zero.cumulative_v10_experiment import anchor, acquire
from collections import Counter
libraries={}

def consensus(xs):
    return xs[0] if xs and xs[0] is not None and all(x==xs[0] for x in xs) else None

def candidate_predictions(terms,queries,library):
    costs=[st.cost(t) for t in terms]
    out={"full":[],"preferred":[]}
    for x in queries:
        x=st.data(x);ys=[st.evaluate(t,x,library) for t in terms]
        out["full"].append(consensus(ys))
        out["preferred"].append(consensus([y for y,c in zip(ys,costs) if c==min(costs)]) if costs else None)
    return out

def run(q):
    mode=q["mode"]
    if mode in ("numeric","capability"):
        lib=libraries.setdefault(q["chain"],{}) if mode=="capability" else {}
        ep=a.Episode(q["id"],[(r["x"],r["y"]) for r in q["train"]],lib)
        search=ep.search(q["grant"])
        terms=search["candidates"]
        if mode=="numeric":
            return {"predictions":candidate_predictions(terms,q["queries"],lib),"search":search}
        # Freeze before supplying any audit receipts. Both roots have the same
        # synthetic oracle, deliberately not actual independent observations.
        scope=ep.freeze();audit=None
        if scope.get("status")!="abstain":
            keys={"sim-a":b"a"*32,"sim-b":b"b"*32}
            auth=a.Authority({k:(v,[k]) for k,v in keys.items()})
            rows=[[r["x"],r["y"]] for r in q["audit"]]
            audit=ep.audit(auth,[a.sign_measurements(k,v,scope,rows) for k,v in keys.items()])
        admitted=ep.promoted
        if admitted: lib[q["id"]]=admitted
        return {"predictions":{"audited":[ep.predict(x) for x in q["queries"]]},
                "search":search,"freeze":scope,"audit":audit,"promoted":admitted,
                "active_library":sorted(lib)}
    if mode in ("binary","raw_pair"):
        n=len(q["train"][0]["x"]);slots=2;fs=raw_features(slots)[:n]
        matrix=[r["x"] for r in q["train"]];ys=[r["y"] for r in q["train"]]
        programs={"tree":fit_raw_tree(matrix,ys,fs),"table":fit(matrix,ys,fs)}
        out={}
        for name,(program,work) in programs.items():
            preds=[];counts=Counter()
            for i,x in enumerate(q["queries"]):
                trace=Trace(q["id"]+":"+name+":"+str(i),slots,lambda a,b:x[a*3+b] if a*3+b<n else None,{})
                value=trace.evaluate(program) if program is not None else None
                t=trace.snapshot();counts["raw_reads"]+=len(t["receipts"]);counts["feature_requests"]+=t["feature_requests"]
                preds.append(value)
            out[name]={"predictions":preds,"program":program,"fit_work":work,"forecast_work":dict(counts)}
        return out
    if mode=="open":
        return ResearchWorkspace().execute({"command":"task","text":q["text"]})
    if mode=="native_pair":
        tool,source=anchor(q["seed"]);bank={tool["identity"]:tool}
        result=acquire("pair",q["seed"],"s10",bank)
        return {"anchor_admitted":bool(tool),"anchor_source_digest":a.digest(source),
                "anchor_tool":tool,"program":result["program"],"admitted":result["admitted"],
                "work":result["work"],"summary":result["summary"],"target":result["target"]}
    raise ValueError("unknown request")
records=[]
for q in json.load(sys.stdin):
    try: records.append(run(q))
    except Exception as e: records.append({"error":type(e).__name__,"message":str(e)})
print(json.dumps({"version":__version__,"records":records}))
'''

def row(x,y): return {"x":list(x),"y":y}
def status(x,y): return "withheld" if x is None else "correct" if x==y else "wrong"
def tally(xs,ys):
    if len(xs)!=len(ys):raise ValueError("forecast count mismatch")
    return dict(Counter(status(x,y) for x,y in zip(xs,ys)))
def audited(pred,truth,n):
    # Exact common gate, disjoint audit labels not used for fitting.
    ok=len(pred)>=n and all(a is not None and a==b for a,b in zip(pred[:n],truth[:n]))
    return ok, pred[n:] if ok else [None]*(len(pred)-n)

def make_numeric(p,records):
    for i,f in enumerate(p["families"]):
        for seed in p["seeds"]:
            rng=random.Random(seed*1009+i*7919)
            a=rng.choice((-3,-2,1,2,3));b=rng.randint(-9,9);fn=oracle(f,a,b);seen=set()
            train=make_rows(rng,p["train"],seen)
            qs=make_rows(rng,p["near_queries"],seen)+make_rows(rng,p["far_queries"],seen,far=True)
            records.append({"family":f,"seed":seed,"request":{"mode":"numeric","train":[row(x,fn(x)) for x in train],
                            "queries":[list(x) for x in qs],"grant":p["zero_candidate_input_grant"]},
                            "expected":[fn(x) for x in qs],"parameters":{"a":a,"b":b}})

def bool_fn(f,x,rt):
    a,b,c,d=x
    if f=="xor_pair":return a^b
    if f=="mux":return b if a else c
    if f=="and_or":return (a&b)|(c&d)
    if f=="parity4":return a^b^c^d
    if f=="majority4":return int(sum(x)>=3)
    if f=="neg_gate":return int(not (a and b))^c
    if f=="random_table":return rt[x]
    if f=="exact_two":return int(sum(x)==2)
    raise ValueError(f)

def make_binary(p,records,mode):
    n=4 if mode=="binary" else 6
    for i,f in enumerate(p["families"]):
        for seed in p["seeds"]:
            rng=random.Random(seed*1837+79*i)
            xs=list(product((0,1),repeat=n));rt={x:rng.randrange(2) for x in xs}
            rng.shuffle(xs);tr=xs[:p["train"]];au=xs[p["train"]:p["train"]+p["audit"]];qs=xs[p["train"]+p["audit"]:]
            assert len(qs)==p["queries"]
            # Independent evaluator of the opaque static raw-port contract.
            # For each slot the selector bit chooses port 1 or 2, reversed
            # in the swapped context; the two selected values are XORed.
            def fn(x):
                if mode=="binary":return bool_fn(f,x,rt)
                return x[1+(x[0]^(f=="swapped"))]^x[4+(x[3]^(f=="swapped"))]
            records.append({"family":f,"seed":seed,"request":{"mode":mode,"train":[row(x,fn(x)) for x in tr],
                            "queries":[list(x) for x in au+qs]},"expected":[fn(x) for x in au+qs],"audit_count":len(au)})

def make_capability(p,records):
    for file in p["source_files"]:
        d=json.loads((HERE/file).read_text(encoding="utf-8"))
        rows=d["validation"]["records"] if "validation" in d else d["records"]
        wanted=defaultdict(set)
        for r in rows:
            f=r["family"];s=r["seed"]
            if len(wanted[f])<p["first_seeds_per_family"]:wanted[f].add(s)
            if s not in wanted[f]:continue
            o=r["observations"]
            chain=f'{file}:{f}:{s}'
            # Zero gets an opaque chain identifier; not family names.
            chain=hashlib.sha256(chain.encode()).hexdigest()[:24]
            records.append({"family":f,"seed":s,"stage":r["stage"],"source_file":file,
                "request":{"mode":"capability","chain":chain,"grant":p["zero_candidate_input_grant"],
                           "train":[row(x["input"],x["output"]) for x in o["train"]],
                           "audit":[row(x["input"],x["output"]) for x in o["audit"]],
                           "queries":o["queries"]},
                "expected":r["heldout_outputs"]})

def run(zero,challenge):
    p=json.loads(PROTOCOL.read_text());cases=[]
    make_numeric(p["numeric"],cases)
    make_binary(p["binary"],cases,"binary")
    make_binary(p["raw_pair"],cases,"raw_pair")
    make_capability(p["capability"],cases)
    historic=json.loads(challenge.read_text(encoding="utf-8"))
    for r in historic:
        if r["group"]=="open_question":cases.append({"family":"archived_open_prose","request":{"mode":"open","text":r["request"]["text"]}})
    for seed in p["zero_native_pair"]["seeds"]:cases.append({"family":"native_pair","request":{"mode":"native_pair","seed":seed}})
    for i,c in enumerate(cases):c["request"]["id"]="request"+str(i)
    with tempfile.TemporaryDirectory() as d:
        script=Path(d)/"zero_adapter.py";script.write_text(RUNNER,encoding="utf-8")
        # Boundary: only the native requests, never expected outputs for queries.
        raw=subprocess.run([sys.executable,str(script),str(zero.resolve())],input=json.dumps([c["request"] for c in cases]),
                           text=True,capture_output=True,check=True,timeout=900)
        z=json.loads(raw.stdout)
    if z["version"]!="10.0.0" or len(z["records"])!=len(cases):raise ValueError("Zero response inventory mismatch")
    libraries={};summary=defaultdict(lambda:defaultdict(Counter));errors=[]
    for c,zr in zip(cases,z["records"]):
        q=c["request"];mode=q["mode"];c["zero"]=zr
        if "error" in zr:errors.append({"id":q["id"],"mode":mode,"error":zr})
        if mode=="open":
            c["vincent"]=converse(q["text"],None,{})[0];continue
        if mode=="native_pair":continue
        expected=c["expected"];qs=q["queries"]
        if mode=="binary":
            v=investigate_boolean({"independence":{"channels":["a","b","c","d"],"observations":q["train"],"eligible":[]}})
            lookup={tuple(x["x"]):x["y"] for x in v["predictions"]}
            vp={"vincent_full":[lookup[tuple(x)] for x in qs]}
        elif mode=="capability":
            lib=libraries.setdefault(q["chain"],CapabilityLibrary())
            report=lib.learn({"train":[{"input":x["x"],"output":x["y"]} for x in q["train"]],
                              "audit":[{"input":x["x"],"output":x["y"]} for x in q["audit"]],
                              "queries":qs})
            c["vincent"]=report
            vp={f"vincent_{k}":[list(x[k]) if x[k] is not None else None for x in report["predictions"]] for k in ("full","preferred")}
        else:
            v=investigate_numeric({"numeric":{"observations":q["train"],"queries":qs,"eligible":[]}})
            vp={f"vincent_{k}":[x[k] for x in v["predictions"]] for k in ("full","preferred")}
        c["vincent_predictions"]=vp
        if mode in ("numeric","capability"):
            keys=("full","preferred") if mode=="numeric" else ("audited",)
            zp={f"zero_{k}":zr.get("predictions",{}).get(k,[None]*len(qs)) for k in keys}
        else:
            zp={f"zero_{k}":zr.get(k,{}).get("predictions",[None]*len(qs)) for k in ("tree","table")}
        scores={}
        for key,preds in {**vp,**zp}.items():
            if c.get("audit_count"):
                n=c["audit_count"];gate,after=audited(preds,expected,n)
                scores[key+"_prior"]=tally(preds[n:],expected[n:]);scores[key+"_audited"]=tally(after,expected[n:])
                c.setdefault("audit_pass",{})[key]=gate
            else:scores[key]=tally(preds,expected)
        c["scores"]=scores
        group=mode+(":"+str(c["stage"]) if mode=="capability" else "")
        for k,s in scores.items():summary[group][k].update(s)
    archive_counts=Counter(r["group"] for r in historic)
    archive_pair=[r for r in historic if r["group"]=="v10_pair"]
    return {"protocol_sha256":hashlib.sha256(PROTOCOL.read_bytes()).hexdigest(),
            "zero_version":z["version"],"zero_manifest_sha256":hashlib.sha256((zero/"MANIFEST.sha256").read_bytes()).hexdigest(),
            "original_challenge_sha256":hashlib.sha256(challenge.read_bytes()).hexdigest(),
            "original_challenge_inventory":dict(archive_counts),
            "original_pair_archived":tally([r["response"].get("value") for r in archive_pair],[r["expected"] for r in archive_pair]),
            "summary":summary,"errors":errors,"cases":cases}

if __name__=="__main__":
    ap=argparse.ArgumentParser();ap.add_argument("--zero",type=Path,required=True);ap.add_argument("--challenge",type=Path,required=True);ap.add_argument("--out",type=Path,required=True);args=ap.parse_args()
    result=run(args.zero,args.challenge);args.out.write_text(json.dumps(result,indent=2,sort_keys=True)+"\n",encoding="utf-8")
    print(json.dumps(result["summary"],indent=2));print("External runner errors:",result["errors"])
