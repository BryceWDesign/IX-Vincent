"""Finite inverse spatial synthesis; no external model, task IDs, or test labels."""
from collections import Counter, defaultdict, deque
from dataclasses import dataclass
from functools import cached_property
from itertools import product
import copy

MAX_SIDE = 30
MAX_TRAIN = 12
MAX_QUERIES = 8
MAX_POOL = 8

def grid(value):
    if not isinstance(value, (list, tuple)) or not 1 <= len(value) <= MAX_SIDE:
        raise ValueError("grid needs 1..30 rows")
    if not isinstance(value[0], (list, tuple)) or not 1 <= len(value[0]) <= MAX_SIDE:
        raise ValueError("grid needs 1..30 columns")
    w = len(value[0])
    if any(not isinstance(r, (list, tuple)) or len(r)!=w or
           any(type(c) is not int or not 0<=c<=9 for c in r) for r in value):
        raise ValueError("rectangular grid with integer colors 0..9 required")
    return tuple(tuple(r) for r in value)

def shape(g):
    return len(g), len(g[0])

def rows(g):
    return [list(r) for r in g] if g is not None else None

def blank(h,w,b):
    return [[b]*w for _ in range(h)]

def freeze(g):
    return tuple(tuple(r) for r in g)

def geometry(g, op):
    if g is None: return None
    if op=="identity": return g
    if op=="flip_rows": return g[::-1]
    if op=="flip_columns": return tuple(r[::-1] for r in g)
    if op=="turn180": return tuple(r[::-1] for r in g[::-1])
    if op=="transpose": return tuple(zip(*g))
    if op=="turn90": return tuple(zip(*g[::-1]))
    if op=="turn270": return tuple(zip(*g))[::-1]
    if op=="antitranspose": return tuple(r[::-1] for r in tuple(zip(*g))[::-1])
    h,w=shape(g)
    if op.startswith(("scale","tile")):
        n=int(op[-1])
        rh=n if op[5:-1] in ("","r") and op.startswith("scale") or op[4:-1] in ("","r") and op.startswith("tile") else 1
        rw=n if op[5:-1] in ("","c") and op.startswith("scale") or op[4:-1] in ("","c") and op.startswith("tile") else 1
        if h*rh>MAX_SIDE or w*rw>MAX_SIDE: return None
        if op.startswith("scale"):
            return tuple(tuple(c for c in r for _ in range(rw)) for r in g for _ in range(rh))
        return tuple(r*rw for _ in range(rh) for r in g)
    if op=="dedup_rows": return tuple(r for i,r in enumerate(g) if i==0 or r!=g[i-1])
    if op=="dedup_columns": return geometry(geometry(geometry(g,"transpose"),"dedup_rows"),"transpose")
    if op=="dedup_both": return geometry(geometry(g,"dedup_rows"),"dedup_columns")
    if op.startswith("half_"):
        half=op[5:]
        if half in ("top","bottom"):
            if h<2:return None
            return g[:h//2] if half=="top" else g[-(h//2):]
        if w<2:return None
        return tuple(r[:w//2] if half=="left" else r[-(w//2):] for r in g)
    raise ValueError("unknown geometry")

D4=("identity","flip_rows","flip_columns","turn180","transpose","turn90","turn270","antitranspose")
PIXEL=D4+tuple(f"{p}{a}{n}" for p in ("scale","tile") for a in ("","r","c") for n in (2,3))+("dedup_rows","dedup_columns","dedup_both","half_top","half_bottom","half_left","half_right")

@dataclass(frozen=True)
class Obj:
    cells: tuple
    @cached_property
    def bounds(self):
        ys=[r for r,c,k in self.cells];xs=[c for r,c,k in self.cells]
        return min(ys),min(xs),max(ys),max(xs)
    @cached_property
    def span(self):
        y,x,Y,X=self.bounds
        return Y-y+1,X-x+1
    @cached_property
    def motif(self):
        y,x,*_=self.bounds
        return tuple((r-y,c-x) for r,c,k in self.cells)
    @cached_property
    def orientation_motif(self):
        # Canonicalize occupied coordinates under all eight dihedral transforms.
        # Color and absolute origin deliberately do not participate.
        candidates=[]
        for swap,sy,sx in product((False,True),(-1,1),(-1,1)):
            coords=[((c if swap else r)*sy,(r if swap else c)*sx) for r,c in self.motif]
            y=min(r for r,c in coords);x=min(c for r,c in coords)
            candidates.append(tuple(sorted((r-y,c-x) for r,c in coords)))
        return min(candidates)
    @cached_property
    def color(self):
        counts=Counter(k for r,c,k in self.cells)
        top=counts.most_common()
        return top[0][0] if len(top)==1 or top[0][1]>top[1][1] else None
    @cached_property
    def colors(self):
        return len(set(k for _,_,k in self.cells))
    @cached_property
    def area(self):
        return len(self.cells)

class Scene:
    def __init__(self,g):
        self.g=g;self.h,self.w=shape(g);self.memo={}
    def background(self,kind):
        if kind=="zero":return 0
        count=Counter(c for r in self.g for c in r).most_common()
        return count[0][0] if len(count)==1 or count[0][1]>count[1][1] else None
    def objects(self,bg,lens):
        key=(bg,lens)
        if key in self.memo:return self.memo[key]
        if bg is None:return ()
        left={(r,c) for r in range(self.h) for c in range(self.w) if self.g[r][c]!=bg}
        objects=[]
        if lens=="palette":
            by=defaultdict(list)
            for r,c in sorted(left):by[self.g[r][c]].append((r,c,self.g[r][c]))
            objects=[Obj(tuple(v)) for k,v in sorted(by.items())]
        else:
            offsets=((-1,0),(1,0),(0,-1),(0,1))
            if lens=="mono8":offsets+=((-1,-1),(-1,1),(1,-1),(1,1))
            # sorted seeds only for determinism; spatial position is not an identity.
            for seed in sorted(left):
                if seed not in left:continue
                left.remove(seed);q=deque([seed]);cells=[]
                while q:
                    r,c=q.popleft();k=self.g[r][c];cells.append((r,c,k))
                    for dr,dc in offsets:
                        n=(r+dr,c+dc)
                        if n in left and (lens=="multi4" or self.g[n[0]][n[1]]==k):
                            left.remove(n);q.append(n)
                objects.append(Obj(tuple(sorted(cells))))
        result=tuple(objects);self.memo[key]=result;return result
    def selected(self,bg,lens,selector):
        key=(bg,lens,selector)
        if key in self.memo:return self.memo[key]
        obs=self.objects(bg,lens)
        if not obs:return ()
        if selector=="all":result=obs
        elif selector in ("unique_motif","repeated_motif","unique_oriented_motif","repeated_oriented_motif"):
            oriented="oriented" in selector
            feature=lambda o:o.orientation_motif if oriented else o.motif
            count=Counter(feature(o) for o in obs)
            result=tuple(o for o in obs if (count[feature(o)]==1)==selector.startswith("unique"))
        elif selector in ("border","interior"):
            result=tuple(o for o in obs if (o.bounds[0]==0 or o.bounds[1]==0 or o.bounds[2]==self.h-1 or o.bounds[3]==self.w-1)==(selector=="border"))
        else:
            # Coordinates and relative statistics of the inferred objects, not raw color IDs.
            score={
                "largest":lambda o:o.area,"smallest":lambda o:-o.area,
                "widest":lambda o:o.span[1],"tallest":lambda o:o.span[0],
                "top":lambda o:-o.bounds[0],"bottom":lambda o:o.bounds[2],
                "left":lambda o:-o.bounds[1],"right":lambda o:o.bounds[3],
                "largest_box":lambda o:o.span[0]*o.span[1],
                "most_colors":lambda o:o.colors,
                "most_sparse":lambda o: -10000*o.area//(o.span[0]*o.span[1]),
            }[selector]
            best=max(map(score,obs));result=tuple(o for o in obs if score(o)==best)
        self.memo[key]=result;return result
    def render(self,bgkind,lens,selector,action):
        key=("render",bgkind,lens,selector,action)
        if key in self.memo:return self.memo[key]
        bg=self.background(bgkind)
        obs=self.selected(bg,lens,selector)
        if bg is None or not obs:return None
        cells=tuple(cell for o in obs for cell in o.cells)
        if action in ("crop","crop_raw","crop_shape"):
            ys=[r for r,c,k in cells];xs=[c for r,c,k in cells]
            y,x,Y,X=min(ys),min(xs),max(ys),max(xs)
            if action=="crop_raw":res=tuple(row[x:X+1] for row in self.g[y:Y+1])
            else:
                a=blank(Y-y+1,X-x+1,bg)
                for r,c,k in cells:a[r-y][c-x]=k if action=="crop" else (1 if bg!=1 else 0)
                res=freeze(a)
        elif action in ("keep","erase"):
            a=blank(self.h,self.w,bg) if action=="keep" else rows(self.g)
            for r,c,k in cells:a[r][c]=k if action=="keep" else bg
            res=freeze(a)
        elif action in ("box","outline","fill_holes"):
            a=rows(self.g)
            for o in obs:
                col=o.color
                if col is None:return None
                y,x,Y,X=o.bounds
                if action=="fill_holes":
                    # Background reachable from bounding-box boundary is exterior, not a hole.
                    points={(r,c) for r in range(y,Y+1) for c in range(x,X+1) if self.g[r][c]==bg}
                    reach={p for p in points if p[0] in (y,Y) or p[1] in (x,X)}
                    pending=list(sorted(reach))
                    while pending:
                        r,c=pending.pop()
                        for n in ((r-1,c),(r+1,c),(r,c-1),(r,c+1)):
                            if n in points and n not in reach:reach.add(n);pending.append(n)
                    for r,c in points-reach:a[r][c]=col
                else:
                    for r in range(y,Y+1):
                        for c in range(x,X+1):
                            if action=="outline" and r not in (y,Y) and c not in (x,X):continue
                            # Never silently overwrite a differently colored object.
                            if a[r][c] not in (bg,col):return None
                            a[r][c]=col
            res=freeze(a)
        else:raise ValueError("unknown render")
        self.memo[key]=res;return res

SELECTORS=("all","largest","smallest","widest","tallest","top","bottom","left","right","largest_box","most_colors","most_sparse","unique_motif","repeated_motif","border","interior")
ACTIONS=("crop","crop_raw","crop_shape","keep","erase","box","outline","fill_holes")
LENSES=("mono4","mono8","multi4","palette")

def program_space(orientation=False):
    for op in PIXEL:
        yield (0 if op=="identity" else 2,("pixel",op))
    for b,l,s,a in product(("zero","mode"),LENSES,SELECTORS+(("unique_oriented_motif","repeated_oriented_motif") if orientation else ()),ACTIONS):
        if s=="all" and a=="keep":continue # identity already represented
        # Only compose orientation with extracted patches, not arbitrary programs.
        orientations=D4 if a in ("crop","crop_raw","crop_shape") else ("identity",)
        for op in orientations:
            cost=4+(b=="mode")+(l!="mono4")+(s!="all")+(a not in ("crop","keep","erase"))+(op!="identity")*2+("oriented" in s)
            yield (cost,("object",b,l,s,a,op))

def transform(scene,p):
    if p[0]=="pixel":return geometry(scene.g,p[1])
    _,b,l,s,a,op=p
    return geometry(scene.render(b,l,s,a),op)

def learn_mapping(outputs,targets):
    mp={}
    for a,b in zip(outputs,targets):
        if a is None or shape(a)!=shape(b):return None
        for ar,br in zip(a,b):
            for x,y in zip(ar,br):
                if x in mp and mp[x]!=y:return None
                mp[x]=y
    return mp

def apply_mapping(g,mp):
    if g is None:return None
    if mp is None:return g
    if any(c not in mp for r in g for c in r):return None
    return tuple(tuple(mp[c] for c in r) for r in g)

def _pairs(v,limit):
    if not isinstance(v,list) or len(v)>limit:raise ValueError("invalid example count")
    result=[]
    for item in v:
        if not isinstance(item,dict) or set(item)!={"input","output"}:raise ValueError("pairs need input and output only")
        result.append((grid(item["input"]),grid(item["output"])))
    return result

def _inputs(v,limit):
    if not isinstance(v,list) or len(v)>limit:raise ValueError("invalid query count")
    return [grid(x) for x in v]

def _consensus(values):
    if not values:return None
    first=values[0]
    return first if first is not None and all(v==first for v in values) else None

def _inquiry(vectors,targets,eligible):
    # Each distinct projected behavior has equal weight, not a probability estimate.
    if not vectors or not eligible:return None
    n=len(vectors); choices=[]
    for p,x in enumerate(eligible,start=targets):
        groups=defaultdict(list)
        for v in vectors:groups[v[p]].append(v)
        if len(groups)<2 or None in groups:continue
        resolved=sum(len(g)*sum(_consensus([v[i] for v in g]) is not None for i in range(targets)) for g in groups.values())
        worst=n-max(map(len,groups.values()))
        choices.append((resolved,worst,-p,x,len(groups)))
    if not choices:return None
    resolved,worst,idx,x,parts=max(choices,key=lambda c:c[:3])
    return {"input":rows(x),"expected_resolved_numerator":resolved,"denominator":n,"worst_case_eliminated":worst,"outcomes":parts}

def investigate_spatial(model):
    m=model.get("spatial") if isinstance(model,dict) else None
    if not isinstance(m,dict):raise ValueError("spatial model required")
    if set(m)-{"train","queries","eligible","audit","representation"}:raise ValueError("unknown spatial field")
    representation=m.get("representation","baseline")
    if representation not in ("baseline","orientation"):raise ValueError("unknown spatial representation")
    train=_pairs(m.get("train",[]),MAX_TRAIN);queries=_inputs(m.get("queries",[]),MAX_QUERIES)
    eligible=_inputs(m.get("eligible",[]),MAX_POOL);audit=_pairs(m.get("audit",[]),MAX_QUERIES)
    seen={}
    conflict=False
    for x,y in train:
        if x in seen and seen[x]!=y:conflict=True
        seen[x]=y
    if set(x for x,y in audit)&set(seen):raise ValueError("audit inputs must not be training inputs")
    excluded=set(seen)|set(queries)|{x for x,y in audit}
    eligible=list(dict.fromkeys(x for x in eligible if x not in excluded))
    domain=queries+eligible+[x for x,y in audit]
    stages={"pixel":{},"all":{}}
    attempted=0;fitting=0
    if train and not conflict:
        tr=[Scene(x) for x,y in train];ys=[y for x,y in train]
        ds=[Scene(x) for x in domain]
        for cost,p in program_space(representation=="orientation"):
            attempted+=1
            # Backward prune by demonstrated output dimensions and functional color correspondence.
            first=transform(tr[0],p)
            if first is None or shape(first)!=shape(ys[0]):continue
            if learn_mapping([first],[ys[0]]) is None:continue
            outs=[first]+[transform(t,p) for t in tr[1:]]
            mp=learn_mapping(outs,ys)
            if mp is None:continue
            fitting+=1
            identity=all(v==k for k,v in mp.items())
            # Identity has defined semantics on unseen colors. Learned nonidentity maps do not.
            actual=None if identity else mp
            c=cost+(0 if identity else 2+len(mp))
            v=tuple(apply_mapping(transform(d,p),actual) for d in ds)
            witness={"program":list(p),"color_map":{str(k):v for k,v in sorted(mp.items())} if actual is not None else None,"cost":c}
            for stage in ("all","pixel") if p[0]=="pixel" else ("all",):
                old=stages[stage].get(v)
                if old is None or c<old[0]:stages[stage][v]=(c,witness)
    def summarize(stage):
        bank=stages[stage];best=min((cost for cost,w in bank.values()),default=None)
        pref=[v for v,(c,w) in bank.items() if c==best]
        out=[]
        for i,q in enumerate(queries):
            f=_consensus([v[i] for v in bank]);p=_consensus([v[i] for v in pref])
            out.append({"input":rows(q),"full":rows(f),"preferred":rows(p)})
        return {"distinct_behaviors":len(bank),"best_cost":best,"witnesses":[w for v,(c,w) in bank.items() if c==best][:8],"predictions":out}
    all_report=summarize("all");pixel_report=summarize("pixel")
    start=len(queries)+len(eligible)
    def audit_stage(stage,report):
        bank=stages[stage];best=report["best_cost"];vs=list(bank)
        preferred=[v for v,(c,w) in bank.items() if c==best]
        contradicted=[]
        for i,(x,y) in enumerate(audit,start):
            for kind,vecs in (("full",vs),("preferred",preferred)):
                q=_consensus([v[i] for v in vecs])
                if q is not None and q!=y:contradicted.append({"audit_index":i-start,"policy":kind})
        compatible=sum(all(v[i]==y for i,(x,y) in enumerate(audit,start)) for v in vs)
        withdraw=bool(audit and (contradicted or not compatible))
        report["audit"]={"count":len(audit),"compatible_behaviors":compatible,"contradictions":contradicted,"withdrawn":withdraw}
        if withdraw:
            report["pre_audit_predictions"]=copy.deepcopy(report["predictions"])
            for r in report["predictions"]:r["full"]=r["preferred"]=None
    audit_stage("all",all_report);audit_stage("pixel",pixel_report)
    v=[b[:start] for b in stages["all"]];v=list(dict.fromkeys(v))
    inquiry=None if audit else _inquiry(v,len(queries),eligible)
    return {"status":"conflicting_training" if conflict else "fitted" if fitting else "no_fit" if train else "no_evidence",
            "training_examples":len(train),"attempted_programs":attempted,"fitting_programs":fitting,
            "expanded":all_report,"pixel":pixel_report,"next_inquiry":inquiry,
            "scope":"Finite authored pixel/object grammar; all consensus is conditional, preferred is a defeasible proposal. Audit labels do not fit or select programs."}

def add_spatial_pair(model,x,y,audit=False):
    x=rows(grid(x));y=rows(grid(y))
    result=copy.deepcopy(model);m=result["spatial"]
    if not audit and m.get("audit"):raise ValueError("audit seals epoch; start a new model for new training")
    key="audit" if audit else "train"
    m.setdefault(key,[]).append({"input":x,"output":y})
    m["eligible"]=[q for q in m.get("eligible",[]) if q!=x]
    return result

def lab():
    return {"spatial":{"train":[
        {"input":[[0,2,2,0,0],[0,2,2,0,0],[0,0,0,0,3]],"output":[[2,2],[2,2]]},
        {"input":[[4,0,0,0],[0,0,7,7],[0,0,7,7],[0,0,7,0]],"output":[[7,7],[7,7],[7,0]]},
        {"input":[[0,0,0,9],[0,6,6,0],[0,6,0,0]],"output":[[6,6],[6,0]]}],
        "queries":[[[0,1,0,0],[0,0,0,0],[0,0,8,8],[0,0,8,0]]],"eligible":[]}}
