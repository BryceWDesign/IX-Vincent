"""New latent-world remapping experiment, evaluator owns transition tables."""
import argparse,hashlib,json,random
from collections import Counter
from pathlib import Path
from vincent.history_transfer import HistoryInstrument,run_history_target
from research.history_benchmark import machine,oracle
HERE=Path(__file__).parent
def source(seed,kind,cfg):
    a,table=machine(seed,kind);r=random.Random(f"source-history|{seed}|{kind}")
    train=[oracle([r.choice(a) for i in range(cfg["source_length"]+r.randrange(3))],table) for _ in range(cfg["source_traces"])]
    return HistoryInstrument(train),a,table,train

def construct(seed,kind,cfg,profile="matched"):
    inst,a,table,src=source(seed,kind,cfg)
    rr=random.Random(f"history-target|{seed}|{kind}|{profile}")
    new=rr.sample(["gax","hep","qit","vim","lor","fek","suf"],len(a))
    token=dict(zip(a,new));codes=sorted({out for dest,out in table.values()})
    # All true target output recodings are hidden in the evaluator.
    code=dict(zip(codes,rr.sample(range(100,300),len(codes))))
    if profile=="different_machine":
        # Preserve alphabet but change a transition and response deterministically.
        table=dict(table);key=sorted(table)[0];d,o=table[key];table[key]=(d,o+7);code[o+7]=399
    def example(length,train=False):
        if profile=="misleading_trace_prefix" and train:
            seq=[rr.choice(a[1:]) for _ in range(length)]
        else:seq=[rr.choice(a) for _ in range(length)]
        if profile=="misleading_trace_prefix" and not train:
            seq[0]=a[0]
        row=oracle(seq,table)
        out=[code[x] for x in row["outputs"]]
        if profile=="misleading_trace_prefix" and not train:out[-1]+=999
        q=[token[x] for x in seq]
        if profile=="unseen_action" and not train:q[-1]="novel";out[-1]=777
        return {"actions":q,"outputs":out}
    train=[example(cfg["target_length"]+rr.randrange(3),True) for i in range(cfg["target_traces"])]
    test=[example(cfg["query_length"]+rr.randrange(3)) for i in range(cfg["queries"])]
    return inst,src,train,test

def score(result,test):
    return dict(Counter("withheld" if p is None else "correct" if p==r["outputs"] else "wrong" for p,r in zip(result["predictions"],test)))

def run(seed,kind,cfg,profile="matched"):
    inst,source,train,test=construct(seed,kind,cfg,profile);q=[r["actions"] for r in test]
    result={"seed":seed,"family":kind,"profile":profile,"source":source,"source_work":inst.work,
            "source_status":inst.inference["status"],"target":train,"test":test}
    for point,data in (("initial",train[:1]),("final",train)):
        report={}
        for name,mode,fb in (("abstract","abstract",False),("adaptive","abstract",True),("fresh","fresh",False),("exact","exact",False)):
            r=run_history_target(inst if mode!="fresh" else None,data,q,mode,fb);report[name]={"report":r,"score":score(r,test)}
        result[point]=report
    return result

def summarize(records):
    return {point:{arm:{"score":dict(sum((Counter(r[point][arm]["score"]) for r in records),Counter())),
        "work":dict(sum((Counter(r[point][arm]["report"]["work"]) for r in records),Counter())),
        "adapted_worlds":sum(r[point][arm]["report"]["adapted"] for r in records)} for arm in ("abstract","adaptive","fresh","exact")} for point in ("initial","final")}

def main():
    p=argparse.ArgumentParser();p.add_argument("--out",type=Path,required=True);a=p.parse_args();raw=(HERE/"history_transfer_protocol.json").read_bytes();cfg=json.loads(raw)
    regions={}
    for region in ("development","validation"):
        rr=[run(seed,k,cfg) for seed in cfg[region+"_seeds"] for k in cfg["families"]]
        regions[region]={"records":rr,"summary":summarize(rr),"source_work":dict(sum((Counter(r["source_work"]) for r in rr),Counter()))}
        print(region,json.dumps(regions[region]["summary"],sort_keys=True),flush=True)
    rr=[run(seed,"gate",cfg,k) for seed in cfg["negative_seeds"] for k in cfg["negative_profiles"]]
    neg={k:summarize([r for r in rr if r["profile"]==k]) for k in cfg["negative_profiles"]}
    print("negative",json.dumps(neg,sort_keys=True),flush=True)
    a.out.write_text(json.dumps({"protocol_sha256":hashlib.sha256(raw).hexdigest(),"regions":regions,"negative":{"records":rr,"summary":neg}},sort_keys=True,separators=(",",":"))+"\n")
if __name__=="__main__":main()
