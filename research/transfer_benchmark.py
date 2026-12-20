"""Independent evaluator laws over lists, grids, graphs, events and composition."""
import argparse, hashlib, json, random
from collections import Counter
from pathlib import Path
from vincent.transfer_learning import Instrument,run_target
HERE=Path(__file__).parent

def law(kind,v):
    a,b,c=v
    if kind=="sum_div":return (a+b)//c if c else None
    if kind=="product_sub":return a*b-c
    if kind=="minimum_sum":return min(a+b,c)
    if kind=="difference_mod":return (a-b)%c if c else None
    if kind=="max_sub":return max(a,b)-c
    if kind=="distance":return abs(a-b)
    raise ValueError(kind)

def integer_row(rng,kind):
    return [rng.randrange(-25,26),rng.randrange(-25,26),rng.randrange(1,12)]

def receipt(x,y):return {"input":x,"output":y}

def source(seed,kind,cfg,ambiguous=False):
    rng=random.Random(f"source|{seed}|{kind}")
    train=[];test=[]
    for i in range(cfg["source_train"]+cfg["source_heldout"]):
        v=([2,2,2] if ambiguous and i<cfg["source_train"] else integer_row(rng,kind));r=receipt(v,law(kind,v))
        (train if i<cfg["source_train"] else test).append(r)
    inst=Instrument(train)
    return inst,train,test

def make_example(rng,domain,roles,kind,far=False):
    # Independent evaluator projections, no imported learner project() or term evaluation.
    if domain=="grid":
        h=rng.randrange(2,7) if far else rng.randrange(2,5);w=rng.randrange(2,7) if far else rng.randrange(2,5)
        cells=[[rng.randrange(0,9) for _ in range(w)] for _ in range(h)];flat=[v for r in cells for v in r];offset=rng.randrange(1,15)
        x={"kind":"grid","cells":cells,"offset":offset}
        f=[h,w,sum(flat),sum(v!=0 for v in flat),len(set(flat)),max(flat),offset]
    elif domain=="graph":
        n=rng.randrange(4,12) if far else rng.randrange(3,8);weights=[rng.randrange(1,15) for _ in range(n)]
        edges=[[i,j] for i in range(n) for j in range(i+1,n) if rng.randrange(4)==0][:64]
        adj={i:set() for i in range(n)}
        for i,j in edges:adj[i].add(j);adj[j].add(i)
        unused=set(adj);components=0
        while unused:
            todo=[unused.pop()];components+=1
            while todo:
                z=todo.pop()
                for k in sorted(adj[z]&unused):unused.remove(k);todo.append(k)
        offset=rng.randrange(1,15);x={"kind":"graph","weights":weights,"edges":edges,"offset":offset}
        f=[n,len(edges),sum(weights),components,max(map(len,adj.values())),max(weights),offset]
    elif domain=="events":
        n=rng.randrange(6,15) if far else rng.randrange(3,8);times=rng.sample(range(1,80),n);values=[rng.randrange(1,14) for _ in times]
        categories=[rng.choice("abcdef") for t in times];offset=rng.randrange(1,15)
        x={"kind":"events","events":[{"time":t,"value":v,"category":c} for t,v,c in zip(times,values,categories)],"offset":offset}
        f=[n,sum(values),max(times)-min(times),len(set(categories)),max(values),min(values),offset]
    else:raise ValueError(domain)
    vals=[f[i] for i in roles];y=law(kind,vals)
    return receipt(x,y) if y is not None else None

def generate(seed,domain,kind,roles,n,far):
    rng=random.Random(f"target|{seed}|{domain}|{kind}|{far}")
    out=[]
    while len(out)<n:
        v=make_example(rng,domain,roles,kind,far)
        if v is not None:out.append(v)
    return out

def score(result,test):
    return {pol:dict(Counter("withheld" if p[pol] is None else "correct" if p[pol]==t["output"] else "wrong" for p,t in zip(result["predictions"],test))) for pol in ("full","preferred")}

def arms(inst,train,test,compose=False,depth=2):
    queries=[r["input"] for r in test]
    r={}
    for name,mode,fallback in (("abstract","abstract",False),("adaptive","abstract",True),("fresh","fresh",False),("exact","exact",False)):
        report=run_target(inst if mode!="fresh" else None,train,queries,mode,compose if mode!="fresh" else False,fallback,depth)
        r[name]={"report":report,"score":score(report,test)}
    return r

def campaign(seed,kind,domain,inst,train_src,test_src,cfg):
    rng=random.Random(f"roles|{seed}|{kind}|{domain}");roles=rng.sample(range(7),3)
    train=generate(seed,domain,kind,roles,cfg["target_train"],False);test=generate(seed,domain,kind,roles,cfg["target_heldout"],True)
    initial=arms(inst,train[:1],test)
    final=arms(inst,train,test)
    return {"seed":seed,"law":kind,"domain":domain,"evaluator_roles":roles,"train":train,"test":test,"initial":initial,"final":final}

def summarize(records):
    result={}
    for point in ("initial","final"):
        result[point]={}
        for arm in ("abstract","adaptive","fresh","exact"):
            rr=[r[point][arm] for r in records]
            result[point][arm]={"score":{pol:dict(sum((Counter(r["score"][pol]) for r in rr),Counter())) for pol in ("full","preferred")},
                               "work":dict(sum((Counter(r["report"]["work"]) for r in rr),Counter())),
                               "adapted_worlds":sum(r["report"]["adapted"] for r in rr)}
    return result

def composition(seed,cfg):
    inst,sr,st=source(seed,"sum_div",cfg)
    rng=random.Random(f"composition|{seed}");perm=rng.sample(range(4),4)
    def example():
        a,b,c=integer_row(rng,"sum_div");d=rng.randrange(-15,16);base=[a,b,c,d];x=[0]*4
        for i,j in enumerate(perm):x[j]=base[i]
        return receipt(x,(a+b)//c+d)
    train=[example() for _ in range(6)];test=[example() for _ in range(8)]
    queries=[r["input"] for r in test];result={}
    for label,mode,comp,depth in (("direct","abstract",False,2),("composition","abstract",True,3),("fresh_two","fresh",False,2),("fresh_three","fresh",False,3)):
        report=run_target(inst if mode!="fresh" else None,train,queries,mode,comp,False,depth);result[label]={"report":report,"score":score(report,test)}
    return {"seed":seed,"source":sr,"source_work":dict(inst.work),"train":train,"test":test,"arms":result}

def negative(seed,kind,cfg):
    inst,src,st=source(seed,"sum_div",cfg,ambiguous=kind=="ambiguous_source")
    rng=random.Random(f"negative|{seed}|{kind}")
    def example(train=False):
        v=integer_row(rng,"sum_div")
        if kind=="unrelated":return receipt(v,law("product_sub",v))
        if kind=="misleading_prefix":
            if train:v[0]=abs(v[0])+1
            else:v[0]=-abs(v[0])-1
            return receipt(v,law("sum_div",v) if v[0]>=0 else law("product_sub",v))
        if kind=="novel_projection":
            n=rng.randrange(3,6);cells=[[rng.randrange(0,9) for _ in range(n)] for _ in range(n)]
            return receipt({"kind":"grid","cells":cells,"offset":rng.randrange(1,10)},sum(cells[i][i] for i in range(n)))
        return receipt(v,law("sum_div",v))
    train=[example(True) for _ in range(4)];test=[example(False) for _ in range(8)]
    return {"seed":seed,"profile":kind,"source":src,"source_work":dict(inst.work),"source_prediction":inst.forecast([r["input"] for r in st]),"train":train,"test":test,"arms":arms(inst,train,test)}

def main():
    p=argparse.ArgumentParser();p.add_argument("--out",required=True,type=Path);a=p.parse_args();raw=(HERE/"transfer_protocol.json").read_bytes();cfg=json.loads(raw)
    regions={}
    for region in ("development","validation"):
        srcs=[];records=[]
        for seed in cfg[region+"_seeds"]:
            for kind in cfg["source_laws"]:
                inst,sr,st=source(seed,kind,cfg)
                srcs.append({"seed":seed,"law":kind,"train":sr,"test":st,"work":dict(inst.work),"program_count":len(inst.programs),"forecast":inst.forecast([r["input"] for r in st])})
                for domain in cfg["target_domains"]:records.append(campaign(seed,kind,domain,inst,sr,st,cfg))
        summary=summarize(records);source_work=dict(sum((Counter(r["work"]) for r in srcs),Counter()))
        regions[region]={"sources":srcs,"records":records,"world_count":len(records),"summary":summary,"source_work":source_work}
        print(region,json.dumps(summary,sort_keys=True),"source",source_work,flush=True)
    comps=[composition(seed,cfg) for seed in cfg["composition_seeds"]]
    comp_summary={arm:{"score":{pol:dict(sum((Counter(r["arms"][arm]["score"][pol]) for r in comps),Counter())) for pol in ("full","preferred")},"work":dict(sum((Counter(r["arms"][arm]["report"]["work"]) for r in comps),Counter()))} for arm in comps[0]["arms"]}
    negatives=[negative(seed,k,cfg) for seed in cfg["negative_seeds"] for k in cfg["negative_profiles"]]
    neg_summary={k:{arm:{pol:dict(sum((Counter(r["arms"][arm]["score"][pol]) for r in negatives if r["profile"]==k),Counter())) for pol in ("full","preferred")} for arm in negatives[0]["arms"]} for k in cfg["negative_profiles"]}
    print("composition",json.dumps(comp_summary,sort_keys=True),flush=True);print("negative",json.dumps(neg_summary,sort_keys=True),flush=True)
    a.out.write_text(json.dumps({"protocol_sha256":hashlib.sha256(raw).hexdigest(),"regions":regions,"composition":{"records":comps,"summary":comp_summary},"negative":{"records":negatives,"summary":neg_summary}},sort_keys=True,separators=(",",":"))+"\n")
if __name__=="__main__":main()
