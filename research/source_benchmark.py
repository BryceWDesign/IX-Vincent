import argparse,collections,hashlib,json,random
from pathlib import Path
from vincent.numeric import investigate_numeric
from research.numeric_benchmark import make_rows,summarize
ROOT=Path(__file__).parent

def run():
    p=json.loads((ROOT/'source_protocol.json').read_text());rows=[];summary={}
    for seed in p['seeds']:
        rng=random.Random(seed);used=set();train=make_rows(rng,p['observations_per_source'],used)
        query=make_rows(rng,4,used)+make_rows(rng,4,used,True)
        expected=[sum(x) for x in query]
        for profile in p['profiles']:
            if profile=='isolated_calibrated':
                policy={'reference':{'group':'g0','calibrated':True},'sensor':{'group':'g1','calibrated':False}};bias={'reference':0,'sensor':1}
            elif profile=='uncalibrated_duplicates':
                policy={'sensor':{'group':'g0','calibrated':False},'replica':{'group':'g0','calibrated':False}};bias={'sensor':1,'replica':1}
            elif profile=='misdeclared_shared':
                policy={'sensor':{'group':'g0','calibrated':True},'replica':{'group':'g0','calibrated':True}};bias={'sensor':1,'replica':1}
            else:
                policy={'reference':{'group':'g0','calibrated':True}};bias={'reference':1}
            observations=[{'source':name,'x':list(x),'y':sum(x)+offset} for name,offset in bias.items() for x in train]
            m={'numeric':{'observations':observations,'sources':policy,'queries':[list(x) for x in query]}}
            r=investigate_numeric(m);s=summarize(r,expected)
            if profile in ('uncalibrated_duplicates','misdeclared_shared'):
                assert s['full']['withheld']==s['preferred']['withheld']==len(query)
            if profile=='isolated_calibrated':assert s['full']['wrong']==0
            rows.append({'seed':seed,'profile':profile,'model':m,'expected':expected,'report':r,'score':s})
    for profile in p['profiles']:
        subset=[r for r in rows if r['profile']==profile]
        summary[profile]={method:dict(sum((collections.Counter(r['score'][method]) for r in subset),collections.Counter())) for method in ('full','preferred')}
    return {'protocol_sha256':hashlib.sha256((ROOT/'source_protocol.json').read_bytes()).hexdigest(),'summary':summary,'records':rows}
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--out',required=True,type=Path);a=p.parse_args();r=run();a.out.write_text(json.dumps(r,indent=2,sort_keys=True)+'\n');print(json.dumps(r['summary'],indent=2,sort_keys=True))
