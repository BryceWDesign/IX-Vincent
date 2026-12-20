"""Replay saved common challenges; new independent synthetic checks."""
import argparse
from collections import Counter
from pathlib import Path
import json, random
from fractions import Fraction
from vincent.foundations import calculate, entail, empty_context, command, ingest, assess, add_document, research
from vincent.core import Problem, analyze, replay
from vincent.examples import action

def run():
    source=json.loads(Path(__file__).with_name('foundation-inputs.json').read_text(encoding='utf-8'))
    rows=[];c=empty_context()
    def record(group,request,actual,expected):
        rows.append(dict(group=group,request=request,actual=actual,expected=expected,outcome='pass' if actual==expected else 'fail'))
    for r in source['records']:
        g,req,want=r['group'],r['request'],r['expected']
        if g=='evidence_setup':
            q=req['request']
            command(f"evidence: {q['source']} | {q['text']}" if q['command']=='ingest' else f"retract: {q['source']}",c)
            continue
        if g=='arithmetic': got=calculate(req['text'][10:])
        elif g=='evidence_question': got=json.loads(command(req['text'],c))['status']
        else:
            acts=[action(n,[a],[b],[a],1,n not in req['assumed'],'excluded' if n in req['forbidden'] else 'available') for a,n,b in req['edges']]
            m=Problem.parse(dict(initial=[req['start']],goal=[req['goal']],actions=acts));v=analyze(m)['vincent'];got=replay(m,v['steps'])[0] if v['status']=='solved' else None
        record(g,req,got,want)
    rng=random.Random(91723)
    for i in range(200):
        a,b,d,e=[rng.randint(1,200) for _ in range(4)];s=f'({a}/{b}) / ({d}/{e}) - {a}'
        record('fresh_arithmetic',s,calculate(s),str(Fraction(a,b)/Fraction(d,e)-a))
    for i in range(40):
        a,b,cname=[f'p{i}_{j}' for j in range(3)]
        for premises,conclusion,want in [([a,f'not {a} or {b}',f'not {b} or {cname}'],cname,'entailed'),([f'{a} or {b}'],a,'underdetermined'),([a,f'not {a}'],b,'inconsistent'),([f'not {b}'],b,'refuted')]:
            record('fresh_logic',dict(premises=premises,conclusion=conclusion),entail(premises,conclusion)['status'],want)
    for i in range(30):
        c=empty_context();a,b,z=[f'n{i}_{j}' for j in range(3)]
        for source_id,text in [('one',f'{a} is inside {b}.'),('two',f'{b} is inside {z}.'),('unrelated','x is inside y.')]:ingest(c,source_id,text)
        for stage,operation,want in [('initial',None,True),('indirect conflict',f'evidence: three | {a} is not inside {z}.',None),('retract conflict','retract: three',True),('retract link','retract: two',None)]:
            if operation:command(operation,c)
            record('fresh_evidence',dict(case=i,stage=stage),assess(c,a,z)['value'],want)
    c=empty_context()
    for i in range(20):add_document(c,f'doc{i}',f'Object{i} contains material{i}.\nObject{i} has a blue label.')
    for i in range(20):
        record('fresh_retrieval',f'object{i}: material{i}',[x['title'] for x in research(c,f'object{i}',f'material{i}')['sources']],[f'doc{i}'])
        record('fresh_retrieval',f'object{i}: absent{i}',research(c,f'object{i}',f'absent{i}')['status'],'unknown')
    summary={g:dict(Counter(r['outcome'] for r in rows if r['group']==g)) for g in sorted({r['group'] for r in rows})}
    return dict(source_sha256=source['source_sha256'],scope='Controlled common tasks and synthetic cases; not AGI, not a fresh rerun of Zero; no LLM.',summary=summary,records=rows)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--out',required=True);args=p.parse_args();result=run();Path(args.out).write_text(json.dumps(result,indent=2,sort_keys=True)+'\n',encoding='utf-8');print(json.dumps(result['summary'],indent=2));assert all(r['outcome']=='pass' for r in result['records'])
