"""Independent coordinate-based controls, not the inference implementation."""
import argparse, json, random, copy
from collections import Counter
from pathlib import Path
from vincent.spatial import investigate_spatial
from research.spatial_benchmark import score, task,counts
HERE=Path(__file__).parent
MOTIFS=(
    ((0,0),(0,1),(1,0),(2,0)),
    ((0,0),(1,0),(1,1),(1,2)),
    ((0,0),(0,1),(1,1),(1,2)),
    ((0,0),(1,0),(2,0),(2,1)),
    ((0,0),(0,1),(0,2),(1,1)),
    ((0,0),(0,1),(1,0),(1,1)),
)
def rotate(t):
    h=max(r for r,c in t)+1
    return tuple(sorted((c,h-1-r) for r,c in t))
def pair(rng,profile,far=False):
    if profile=="law_shift":
        n=rng.randrange(3,5) if not far else rng.randrange(5,8);m=n+1
        g=[[rng.randrange(5) for _ in range(m)] for _ in range(n)]
        out=([[g[n-1-r][c] for r in range(n)] for c in range(m)] if not far else [row[::-1] for row in g])
        return {"input":g,"output":out}
    if profile=="novel_color":
        colors=[0,1,2] if not far else [0,1,2,7]
        g=[[rng.choice(colors) for _ in range(4)] for _ in range(3)]
        if far:g[0][0]=7
        lut={0:3,1:4,2:5,7:9}
        return {"input":g,"output":[[lut[v] for v in row] for row in g]}
    a,b=rng.sample(MOTIFS,2)
    # Exclude shape pairs that are rotational relatives in the orientation-transfer control.
    if profile=="rotated_motif_transfer":
        while b in (a,rotate(a),rotate(rotate(a)),rotate(rotate(rotate(a)))) or rotate(a)==a:
            a,b=rng.sample(MOTIFS,2)
    n=(16 if far else 12)+rng.randrange(3)
    bg=rng.choice([0,9]);palette=rng.sample([c for c in range(1,10) if c!=bg],3)
    source=[[bg]*n for _ in range(n)]
    poses=[(1,1),(1,n-5),(n-5,1),(n-5,n-5)];rng.shuffle(poses)
    blocks=[a,rotate(a) if far and profile=="rotated_motif_transfer" else a,b]
    all_cells=[]
    for i,(t,(r,c)) in enumerate(zip(blocks,poses)):
        r+=rng.randrange(2);c+=rng.randrange(2)
        cells=[(r+y,c+x) for y,x in t];all_cells.append(cells)
        for y,x in cells:source[y][x]=palette[i]
    target=[[bg]*n for _ in range(n)]
    ids=(0,1) if profile=="equal_area_repeated" else (2,)
    for i in ids:
        for r,c in all_cells[i]:target[r][c]=source[r][c]
    return {"input":source,"output":target}

def main():
    p=argparse.ArgumentParser();p.add_argument("--out",type=Path,required=True);args=p.parse_args()
    protocol=json.loads((HERE/"spatial_control_protocol.json").read_text())
    records=[]
    for seed in protocol["seeds"]:
        for profile in protocol["profiles"]:
            rng=random.Random(f"{profile}|{seed}")
            train=[pair(rng,profile) for _ in range(protocol["training_examples"])]
            test=[pair(rng,profile,True) for _ in range(protocol["queries"])]
            audit=[pair(rng,profile,True) for _ in range(protocol["audit_examples"])]
            model=task(train,[],test);initial=investigate_spatial(model)
            second=copy.deepcopy(model);second["spatial"]["audit"]=audit
            after=investigate_spatial(second)
            records.append({"profile":profile,"seed":seed,"train":train,"test":test,"audit":audit,"initial":initial,"after":after,
                            "scores":{"initial":score(initial,test),"after":score(after,test)}})
    summary={profile:counts([r["scores"] for r in records if r["profile"]==profile]) for profile in protocol["profiles"]}
    # Explicit contradictory duplicate and genuinely no-fit example (all uniform inputs, nonuniform output).
    g=[[1,1],[1,1]]
    conflict=investigate_spatial({"spatial":{"train":[{"input":g,"output":g},{"input":g,"output":[[2]]}],"queries":[g]}})
    no_fit=investigate_spatial({"spatial":{"train":[{"input":g,"output":[[1,2],[3,4]]}],"queries":[g]}})
    out={"summary":summary,"records":records,"contradictory_duplicate":conflict,"no_fit":no_fit}
    args.out.write_text(json.dumps(out,sort_keys=True,separators=(",",":"))+"\n",encoding="utf-8")
    print(json.dumps(summary,sort_keys=True),flush=True)
if __name__=="__main__":main()
