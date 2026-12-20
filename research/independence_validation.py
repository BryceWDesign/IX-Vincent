"""Post-development check with fixed selection policy and new synthetic families.
Not a third-party or preregistered benchmark. Labels withheld during inquiry.
"""
import argparse,copy,json,random
from pathlib import Path
from vincent.independence import domain, investigate, experiment, observe
from research.independence_benchmark import model,score


def run():
    rng=random.Random(617043)
    families=(('or_and',lambda a,b,c,d:(a|b)&c),('inhibit',lambda a,b,c,d:a&(1^b)),('mux_fragment',lambda a,b,c,d:(a&b)|(c&d)),('inverted_mix',lambda a,b,c,d:1^(a^(b&c))))
    totals={name:{'correct':0,'incorrect':0,'abstained':0,'inquiries':0} for name in ('random','split','focused')};records=[]
    for family,f in families:
        for case in range(30):
            p=rng.sample(range(4),4); truth=lambda r:f(*(r[i] for i in p))
            rows=list(domain(4));rng.shuffle(rows);train,pool,test=rows[:3],rows[3:10],rows[10:]
            m=model(4,[(r,truth(r)) for r in train],pool);split=experiment(m,truth,4)
            fm=copy.deepcopy(m);fm['independence']['focus']=[list(r) for r in test];focus=experiment(fm,truth,4)
            rm=m;order=list(pool);rng.shuffle(order);trace=[]
            for r in order[:4]:
                y=truth(r);rm=observe(rm,r,y);trace.append({'x':list(r),'y':y})
            results={'random':(investigate(rm),trace),'split':(split['report'],split['trace']),'focused':(focus['report'],focus['trace'])};scores={}
            for name,(report,queries) in results.items():
                scores[name]=score(report,test,truth)
                for k,v in scores[name].items():totals[name][k]+=v
                totals[name]['inquiries']+=len(queries)
            records.append({'family':family,'case':case,'permutation':p,'initial':m,'held_out':[{'x':list(r),'y':truth(r)} for r in test],'scores':scores,'queries':{name:q for name,(_,q) in results.items()}})
    return {'summary':{'worlds':len(records),'held_out':len(records)*6,'scores':totals},'records':records}

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);a=p.parse_args();r=run();a.out.write_text(json.dumps(r,indent=2)+'\n',encoding='utf-8');print(json.dumps(r['summary'],indent=2))
