"""Infer compact separable Boolean laws from sparse aggregate observations.

Search unknown partitions of 2..6 binary channels. Local functions are finite
truth tables (up to three inputs), combined by XOR, AND or OR. The learner
receives only observations of the aggregate output, never local labels or a
partition hint. Full-domain semantic deduplication is exact in this finite
grammar. This is not an adaptive physical sensor or an arbitrary rule learner.
"""
from collections import Counter, defaultdict
from functools import lru_cache
from itertools import combinations, product

MAX_CHANNELS=6
MAX_LOCAL=3
MAX_FITS=200_000
OPS=("xor","and","or")

def bit(x):
    return type(x) is int and x in (0,1)

@lru_cache(maxsize=5)
def domain(n):
    if type(n) is not int or not 2<=n<=MAX_CHANNELS:raise ValueError("2..6 binary channels required")
    return tuple(product((0,1),repeat=n))

def row(x,n):
    if not isinstance(x,(list,tuple)) or len(x)!=n or not all(map(bit,x)):raise ValueError("bounded binary row required")
    return tuple(x)

def receipt_list(raw,n,minimum=0):
    if not isinstance(raw,list) or not minimum<=len(raw)<=2**n:raise ValueError("receipt count bound")
    result={}
    for item in raw:
        if not isinstance(item,dict) or set(item)!={"x","y"} or not bit(item["y"]):raise ValueError("binary receipt needs x and y")
        x=row(item["x"],n)
        if x in result:raise ValueError("duplicate receipt")
        result[x]=item["y"]
    return result

def queries(raw,n):
    if not isinstance(raw,list) or len(raw)>2**n:raise ValueError("query count bound")
    out=[row(x,n) for x in raw]
    if len(set(out))!=len(out):raise ValueError("duplicate query")
    return out

@lru_cache(maxsize=5)
def partitions(n):
    domain(n)
    return tuple((a,tuple(i for i in range(n) if i not in a))
        for k in range(1,min(MAX_LOCAL,n-1)+1)
        if n-k<=MAX_LOCAL
        for tail in combinations(range(1,n),k-1) for a in [(0,)+tail])

@lru_cache(maxsize=80)
def local_tables(n,group):
    """Each local table is lifted to the full declared raw-input domain."""
    cells=[0]*(2**len(group))
    for j,x in enumerate(domain(n)):
        i=0
        for g in group:i=(i<<1)|x[g]
        cells[i]|=1<<j
    tables=[]
    for m in range(1<<len(cells)):
        lifted=0
        for j,c in enumerate(cells):
            if (m>>j)&1:lifted|=c
        tables.append((m,lifted))
    return tuple(tables)

def infer(n,observations,*,max_fits=MAX_FITS):
    """Return complete distinct functions or fail closed if the storage cap hits."""
    if type(max_fits) is not int or not 1<=max_fits<=MAX_FITS:raise ValueError("fit bound")
    rows=domain(n);index={x:i for i,x in enumerate(rows)}
    tm=sum(1<<index[x] for x in observations)
    positive=sum(1<<index[x] for x,y in observations.items() if y)
    negative=tm^positive
    found={};work=Counter()
    def emit(a,b,op,l,rt):
        work["matched_encodings"]+=1
        mask=l[1]^rt[1] if op=="xor" else l[1]&rt[1] if op=="and" else l[1]|rt[1]
        if mask&tm!=positive:raise AssertionError("signature constraint error")
        if mask not in found:
            if len(found)>=max_fits:return False
            found[mask]={"op":op,"groups":[list(a),list(b)],"local_tables":[l[0],rt[0]]}
        return True
    for a,b in partitions(n):
        work["partitions"]+=1
        left=local_tables(n,a);right=local_tables(n,b)
        work["local_table_projections"]+=len(left)+len(right)
        by_sig=defaultdict(list)
        for r in right:by_sig[r[1]&tm].append(r)
        # XOR exact observed-signature join.
        for l in left:
            work["xor_signature_lookups"]+=1
            for r in by_sig.get((l[1]&tm)^positive,()):
                if not emit(a,b,"xor",l,r):return {},dict(work),True
        # AND: each factor must include every observed positive. Overlap
        # on observed negatives is forbidden. OR is the dual constraint.
        la=[l for l in left if l[1]&positive==positive]
        ra=[r for r in right if r[1]&positive==positive]
        for l in la:
            for r in ra:
                work["and_pair_checks"]+=1
                if not (l[1]&r[1]&negative):
                    if not emit(a,b,"and",l,r):return {},dict(work),True
        lo=[l for l in left if not l[1]&negative]
        ro=[r for r in right if not r[1]&negative]
        for l in lo:
            for r in ro:
                work["or_pair_checks"]+=1
                if (l[1]|r[1])&positive==positive:
                    if not emit(a,b,"or",l,r):return {},dict(work),True
    return found,dict(work),False

def evaluate_witness(w,x):
    n=len(x);x=row(x,n)
    if n<2 or n>6 or not isinstance(w,dict) or set(w)!={"op","groups","local_tables"} or w["op"] not in OPS:
        raise ValueError("invalid witness")
    groups=w["groups"];tables=w["local_tables"]
    if (not isinstance(groups,list) or len(groups)!=2 or not isinstance(tables,list) or len(tables)!=2
        or any(not isinstance(g,list) or not 1<=len(g)<=3 or any(type(i) is not int for i in g) for g in groups)
        or sorted(groups[0]+groups[1])!=list(range(n))):raise ValueError("invalid witness partition")
    values=[]
    for g,m in zip(groups,tables):
        if type(m) is not int or not 0<=m<1<<(1<<len(g)):raise ValueError("invalid table")
        i=0
        for j in g:i=(i<<1)|x[j]
        values.append((m>>i)&1)
    a,b=values
    return a^b if w["op"]=="xor" else a&b if w["op"]=="and" else a|b

def investigate_factorization(model):
    m=model.get("factorization") if isinstance(model,dict) else None
    if not isinstance(m,dict) or set(m)-{"channels","observations","audit","queries","eligible","coverage_order"}:raise ValueError("invalid factorization envelope")
    n=m.get("channels");rows=domain(n);index={x:i for i,x in enumerate(rows)}
    train=receipt_list(m.get("observations",[]),n,2)
    audit=receipt_list(m.get("audit",[]),n)
    query=queries(m.get("queries",[]),n);pool=queries(m.get("eligible",[]),n)
    if set(train)&set(audit) or (set(train)|set(audit))&set(query) or (set(train)|set(audit))&set(pool):
        raise ValueError("training, audit and unlabelled inputs must be disjoint")
    fits,work,truncated=infer(n,train)
    masks=list(fits)
    union=0;intersection=(1<<len(rows))-1
    for mask in masks:union|=mask;intersection&=mask
    def predict(x):
        i=index[x];u=(union>>i)&1;v=(intersection>>i)&1
        return u if masks and not truncated and u==v else None
    audit_preds=[{"x":list(x),"prediction":predict(x),"observed":y} for x,y in audit.items()]
    audit_pass=bool(audit_preds) and all(r["prediction"] is not None and r["prediction"]==r["observed"] for r in audit_preds)
    suggestion=None
    if masks and not truncated and pool:
        def rank(x):
            ones=sum((mask>>index[x])&1 for mask in masks)
            return min(ones,len(masks)-ones),x
        utility,x=max((rank(x) for x in pool),key=lambda t:(t[0],tuple(-v for v in t[1])))
        if utility:suggestion={"x":list(x),"worst_case_eliminated":utility}
    result={"status":"fit_limit" if truncated else "fitting" if masks else "no_fit",
            "fit_count":len(masks),"search_truncated":truncated,"work":work,
            "audit_pass":audit_pass,"audit":audit_preds,
            "predictions":[{"x":list(x),"full":predict(x),"audited":predict(x) if audit_pass else None} for x in query],
            "instrument":fits[masks[0]] if len(masks)==1 and audit_pass else None,
            "witnesses":list(fits.values())[:4],"next_inquiry":suggestion,
            "scope":"Exact finite consensus over two unknown disjoint groups, local truth tables and XOR/AND/OR. No authenticated audit, unbounded synthesis, sensor authority or general truth is claimed."}
    if "coverage_order" in m:
        order=m["coverage_order"]
        if type(order) is not int or not 1<=order<=min(3,n):raise ValueError("coverage order bound")
        groups=[g for k in range(1,order+1) for g in combinations(range(n),k)]
        observed=tuple(train)+tuple(audit)
        covered={g:{tuple(x[i] for i in g) for x in observed} for g in groups}
        def missing(x):
            return [list(g) for g in groups if tuple(x[i] for i in g) not in covered[g]]
        for prediction,x in zip(result["predictions"],query):
            unfamiliar=missing(x)
            prediction["missing_projections"]=unfamiliar
            prediction["coverage_audited"]=prediction["audited"] if not unfamiliar else None
        result["coverage_order"]=order
        ranked=[(len(missing(x)),min(sum((mask>>index[x])&1 for mask in masks),sum(1-((mask>>index[x])&1) for mask in masks)),x) for x in pool]
        result["coverage_probe"]=None
        if ranked:
            absent,disagree,x=max(ranked,key=lambda t:(t[0],t[1],tuple(-v for v in t[2])))
            if absent or disagree:result["coverage_probe"]={"x":list(x),"missing_projections":absent,"worst_case_eliminated":disagree}
        result["coverage_scope"]="Coverage of observed low-order binary projections is an extrapolation warning, not proof that unseen higher-order laws or false evidence are safe."
    return result

def lab():
    import random
    rows=list(domain(6));random.Random(8127).shuffle(rows)
    def f(x):return (x[4] if x[2] else x[0])^(x[5] if x[1] else x[3])
    return {"factorization":{"channels":6,"coverage_order":3,"observations":[{"x":list(x),"y":f(x)} for x in rows[:32]],
            "audit":[{"x":list(x),"y":f(x)} for x in rows[32:48]],"queries":[list(x) for x in rows[48:]]}}
