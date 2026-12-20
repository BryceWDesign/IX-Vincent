"""Predeclared authored structural worlds, with independent forward oracle."""
import argparse, hashlib, json, random, copy
from collections import Counter
from pathlib import Path
from vincent.spatial import investigate_spatial
HERE=Path(__file__).parent

def place(a,shape,pos,color):
    for r,c in shape:a[r+pos[0]][c+pos[1]]=color

def cut(a,shape):
    ys=[r for r,c in shape];xs=[c for r,c in shape]
    return [row[min(xs):max(xs)+1] for row in a[min(ys):max(ys)+1]]

def translated(t,pos):return [(r+pos[0],c+pos[1]) for r,c in t]

def pair(rng,family,far=False):
    # Generate observed grids and target outputs by direct constructive coordinates,
    # without calling the inference runtime or its object segmentation.
    colors=rng.sample(range(1,10),6)
    bg=0 if rng.randrange(3) else colors.pop()
    c,d,e,f=colors[:4]
    if family in ("rotate90","mirror_columns","scale2","palette_remap"):
        h=rng.randint(4,6) if far else rng.randint(2,4);w=rng.randint(5,7) if far else rng.randint(3,5)
        g=[[rng.choice([bg,bg,c,d,e]) for _ in range(w)] for _ in range(h)]
        if family=="rotate90":out=[[g[h-1-r][col] for r in range(h)] for col in range(w)]
        elif family=="mirror_columns":out=[[g[r][w-1-col] for col in range(w)] for r in range(h)]
        elif family=="scale2":out=[[g[r//2][col//2] for col in range(2*w)] for r in range(2*h)]
        else:
            # Fixed semantic mapping across a task, established separately in world().
            out=g
        return {"input":g,"output":out}
    size=rng.randint(15,18) if far else rng.randint(10,13)
    n=size;m=size+rng.randrange(3)
    g=[[bg]*m for _ in range(n)]
    # Non-overlapping quadrants. Position order changes; shape identities are not fixed to a quadrant.
    slots=[(1,1),(1,m-5),(n-5,1),(n-5,m-5)]
    rng.shuffle(slots)
    shapes=[
        [(0,0),(0,1),(1,0),(1,1),(2,0),(2,1)],
        [(0,0),(0,1),(0,2),(0,3)],
        [(0,0),(1,0),(1,1)],
        [(0,0)]
    ]
    if rng.randrange(2):shapes[0]=[(0,0),(1,0),(2,0),(0,1),(0,2),(1,2),(2,2)]
    if rng.randrange(2):shapes[2]=[(0,0),(1,0),(2,0)]
    if family in ("select_unique_shape","select_repeated_shape"):
        shapes=[[(0,0),(0,1),(1,1)],[(0,0),(0,1),(1,1)],[(0,0)]]
    if family=="remove_border":
        # Force exactly one frame-touching object, rather than a task-ID marker.
        slots[0]=(0,1);slots[1:]=[(2,m-5),(n-5,1),(n-5,m-5)]
    if family=="extract_multicolor":
        shapes=[[(0,0),(0,1),(1,0),(1,1),(2,0),(2,1)],[(0,0)],[(0,0),(0,1)]]
    if family=="select_bottom":
        slots[0]=(1,1);slots[1]=(1,m-5);slots[2]=(n-4,1);slots[3]=(3,m-5)
    palette=[c,d,e,f]
    coords=[]
    for i,t in enumerate(shapes):
        pos=slots[i]
        if family!="remove_border" and family!="select_bottom":
            # Additional random translations; maintain quadrant separation.
            pos=(pos[0]+rng.randrange(2),pos[1]+rng.randrange(2))
        place(g,t,pos,palette[i]);coords.append(translated(t,pos))
    if family=="extract_multicolor":
        for r,c0 in coords[0][3:]:g[r][c0]=d
    all_coords=[p for block in coords for p in block]
    if family=="crop_foreground":out=cut(g,all_coords)
    elif family=="select_largest":out=cut(g,coords[0])
    elif family=="select_smallest":out=cut(g,coords[-1])
    elif family=="select_unique_shape":out=cut(g,coords[-1])
    elif family=="select_repeated_shape":
        out=[[bg]*m for _ in range(n)]
        for i in (0,1):
            for r,c0 in coords[i]:out[r][c0]=g[r][c0]
    elif family=="select_widest":out=cut(g,coords[1])
    elif family=="remove_border":
        out=[row[:] for row in g]
        for r,c0 in coords[0]:out[r][c0]=bg
    elif family=="keep_largest":
        out=[[bg]*m for _ in range(n)]
        for r,c0 in coords[0]:out[r][c0]=g[r][c0]
    elif family=="fill_box":
        out=[row[:] for row in g]
        for block in coords:
            ys=[r for r,c0 in block];xs=[c0 for r,c0 in block];col=g[block[0][0]][block[0][1]]
            for r in range(min(ys),max(ys)+1):
                for c0 in range(min(xs),max(xs)+1):out[r][c0]=col
    elif family=="extract_multicolor":out=cut(g,coords[0])
    elif family=="rotate_selected":
        patch=cut(g,coords[0]);h=len(patch);w=len(patch[0])
        out=[[patch[h-1-r][c0] for r in range(h)] for c0 in range(w)]
    elif family=="select_bottom":out=cut(g,coords[2])
    else:raise ValueError(family)
    return {"input":g,"output":out}

def make_world(seed,family,protocol):
    rng=random.Random(f"{seed}|{family}")
    train=[pair(rng,family) for _ in range(protocol["train_examples"])]
    eligible=[pair(rng,family,True) for _ in range(protocol["eligible_examples"])]
    test=[pair(rng,family,True) for _ in range(protocol["test_examples"])]
    if family=="palette_remap":
        # Each world uses a single latent color substitution. Target input palette
        # can have colors unseen in training: those are allowed to be withheld.
        palette=list(range(10));shuffled=palette[:];rng.shuffle(shuffled)
        for r in train+eligible+test:r["output"]=[[shuffled[v] for v in row] for row in r["input"]]
    return train,eligible,test

def score(r,tests):
    result={}
    for stage in ("expanded","pixel"):
        for policy in ("full","preferred"):
            values=[]
            for p,t in zip(r[stage]["predictions"],tests):
                g=p[policy];values.append("withheld" if g is None else "correct" if g==t["output"] else "wrong")
            result[f"{stage}_{policy}"]=values
    return result

def counts(rows):
    result={}
    for r in rows:
        for arm,sc in r.items():
            group=result.setdefault(arm,{})
            for policy,states in sc.items():
                counter=group.setdefault(policy,Counter());counter.update(states)
    return result

def task(train,eligible,test):
    return {"spatial":{"train":train,"queries":[x["input"] for x in test],"eligible":[x["input"] for x in eligible]}}

def execute(protocol):
    result={}
    for region in ("development","validation"):
        records=[]
        for seed in protocol[region+"_seeds"]:
            for family in protocol["families"]:
                train,eligible,test=make_world(seed,family,protocol)
                base=task(train,eligible,test);initial=investigate_spatial(base)
                sugg=initial["next_inquiry"]
                # Same single extra label for both arms, as predeclared.
                chosen=next((r for r in eligible if sugg and r["input"]==sugg["input"]),eligible[0])
                random_choice=random.Random(f"random|{seed}|{family}").choice(eligible)
                active=investigate_spatial(task(train+[chosen],[],test))
                random_result=investigate_spatial(task(train+[random_choice],[],test))
                records.append({"seed":seed,"family":family,"train":train,"eligible":eligible,"test":test,
                    "chosen":chosen,"random_choice":random_choice,
                    "outcomes":{"initial":score(initial,test),"active":score(active,test),"random":score(random_result,test)},
                    "results":{"initial":initial,"active":active,"random":random_result}})
        result[region]={"worlds":len(records),"summary":counts([r["outcomes"] for r in records]),"records":records}
        print(region,json.dumps(result[region]["summary"],sort_keys=True),flush=True)
    return result

def main():
    p=argparse.ArgumentParser();p.add_argument("--out",type=Path,required=True);a=p.parse_args()
    raw=(HERE/"spatial_protocol.json").read_bytes();protocol=json.loads(raw)
    r={"protocol_sha256":hashlib.sha256(raw).hexdigest(),"scope":protocol["scoring"],"regions":execute(protocol)}
    a.out.write_text(json.dumps(r,sort_keys=True,separators=(",",":"))+"\n",encoding="utf-8")
if __name__=="__main__":main()
