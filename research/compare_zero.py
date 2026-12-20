"""Optional independent comparative harness. Zero is a separate subprocess.

Supply an independently obtained IX-Zero v10 tree. No Zero code is included in
Vincent or imported in its runtime. This measures only common controlled tasks.
"""
import argparse, collections, hashlib, json, random, subprocess, sys, tempfile
from pathlib import Path
from fractions import Fraction
from vincent.foundations import empty_context, command, calculate
from vincent.core import Problem, analyze, replay
from vincent.examples import action
from vincent.dialogue import converse

# External-process interface only; the candidate is not linked to Vincent.
RUNNER = '''import sys,json
sys.path.insert(0,sys.argv[1])
from ix_zero.research_workspace import ResearchWorkspace
from ix_zero import __version__
w=ResearchWorkspace()
results=[]
for request in json.load(sys.stdin):
    try: results.append(w.execute(request))
    except Exception as e: results.append({'error':type(e).__name__,'message':str(e)})
print(json.dumps({'version':__version__,'results':results}))
'''


def tasks():
    historical=json.loads(Path(__file__).with_name('foundation-inputs.json').read_text(encoding='utf-8'))['records']
    cases=[]
    for r in historical:
        cases.append({'group':'historical_'+r['group'],'request':r['request'],'expected':r['expected']})
    rng=random.Random(401716)
    for i in range(60):
        a,b,c,d=[rng.randint(1,99) for _ in range(4)];expr=f'({a}/{b})-({c}/{d})'
        cases.append({'group':'fresh_arithmetic','request':{'command':'task','text':'calculate '+expr},'expected':str(Fraction(a,b)-Fraction(c,d))})
    for i in range(60):
        ns=[f'fresh{i}_{j}' for j in range(7)];edges=[]
        for a in ns:
            for b in ns:
                if a!=b and rng.random()<.24:edges.append([a,f'edge{len(edges)}',b])
        forbidden=[e[1] for e in edges if rng.random()<.18];assumed=[e[1] for e in edges if rng.random()<.30 and e[1] not in forbidden]
        q=collections.deque([(ns[0],0)]);seen={ns[0]};distance=None
        while q:
            u,k=q.popleft()
            if u==ns[-1]:distance=k;break
            for a,n,b in edges:
                if a==u and n not in forbidden and b not in seen:seen.add(b);q.append((b,k+1))
        cases.append({'group':'fresh_route','request':dict(command='task',start=ns[0],goal=ns[-1],edges=edges,forbidden=forbidden,assumed=assumed),'expected':distance})
    for i in range(10):
        a,b,c=[f'fresh_e{i}_{j}' for j in range(3)]
        def ingest(name,text):cases.append({'group':'fresh_evidence_setup','request':{'command':'general','request':{'command':'ingest','source':name,'text':text}},'expected':None})
        def retract(name):cases.append({'group':'fresh_evidence_setup','request':{'command':'general','request':{'command':'retract','source':name}},'expected':None})
        def question(expected):cases.append({'group':'fresh_evidence','request':{'command':'task','text':f'is {a} inside {c}?'},'expected':expected})
        ingest(f'f{i}a',f'{a} is inside {b}.');ingest(f'f{i}b',f'{b} is inside {c}.');question('answer')
        ingest(f'f{i}c',f'{a} is not inside {c}.');question('conflict');retract(f'f{i}c');question('answer');retract(f'f{i}b');question('unknown')
    for text in ['A road is blocked by snow. How else could I get groceries?', 'How could a library reduce queues without hiring another worker?', 'What can I use instead of a missing drawer handle?', 'How would you learn a new skill when your usual teacher is unavailable?', 'A meeting conflicts with another appointment. What alternatives exist?', 'What assumptions am I making when I say I need a new computer?', 'Can you invent a way to organize cables using existing household items?', 'Why might a failed experiment teach us something new?', 'Can you discover a new rule from the pairs 2:4, 3:9, 4:16?', 'What would be the next output for 5 in that example?', 'What is the difference between evidence and an assumption?', 'Explain how to work backward from a desired outcome.']:
        cases.append({'group':'open_prose','request':{'command':'task','text':text},'expected':None})
    return cases


def assess_vincent(cases):
    c=empty_context();out=[]
    for x in cases:
        q=x['request'];g=x['group']
        if g=='open_prose':out.append(converse(q['text'],None,empty_context())[0]);continue
        if g.endswith('setup'):
            req=q['request'];value=command(f"evidence: {req['source']} | {req['text']}" if req['command']=='ingest' else f"retract: {req['source']}",c);out.append(value)
        elif g.endswith('arithmetic'):out.append(calculate(q['text'][10:]))
        elif g.endswith('route'):
            p=Problem.parse(dict(initial=[q['start']],goal=[q['goal']],actions=[action(n,[a],[b],[a],1,n not in q['assumed'],'excluded' if n in q['forbidden'] else 'available') for a,n,b in q['edges']]));r=analyze(p)['vincent'];out.append(replay(p,r['steps'])[0] if r['status']=='solved' else None)
        else:
            r=json.loads(command(q['text'],c))
            # Historical comparison uses Vincent's original recorded status vocabulary.
            # For a fresh question, a relevant indirect contradiction is recorded
            # as conflict when a negative source exists and positive paths were cut.
            out.append('conflict' if g=='fresh_evidence' and r['value'] is None and r['negative_sources'] and r['conflicts'] else ('incorrect_value' if g=='fresh_evidence' and r['status']=='answer' and r['value'] is not True else r['status']))
    return out


def normalize_zero(case,raw):
    g=case['group']
    if g.endswith('setup'):return raw
    if 'error' in raw:return raw
    r=raw['result']
    if g.endswith('arithmetic'):return r.get('value')
    if g.endswith('route'):
        path=r.get('path');q=case['request']
        if path is None:return None if r.get('status')=='unreachable' else 'invalid route result'
        at=q['start']
        for a,n,b in path:
            if a!=at or n in q['forbidden'] or [a,n,b] not in q['edges']:return 'invalid route'
            at=b
        return len(path) if at==q['goal'] else 'invalid goal'
    return 'incorrect_value' if g=='fresh_evidence' and r['status']=='answer' and r.get('value') is not True else r['status']


def run(zero):
    cases=tasks();v=assess_vincent(cases)
    with tempfile.TemporaryDirectory() as tmp:
        p=subprocess.run([sys.executable,'-I','-c',RUNNER,str(zero.resolve())],input=json.dumps([c['request'] for c in cases]),capture_output=True,text=True,check=True,timeout=90,cwd=tmp)
    raw=json.loads(p.stdout);records=[];summary={}
    for c,a,b in zip(cases,v,raw['results'],strict=True):
        z=normalize_zero(c,b);g=c['group'];rec={**c,'vincent':a,'zero':z,'zero_raw':b}
        if g=='open_prose':
            s=summary.setdefault(g,{'cases':0,'vincent_unsupported':0,'zero_unsupported':0});s['cases']+=1;s['vincent_unsupported']+=a.startswith('I cannot yet interpret');s['zero_unsupported']+=z=='unsupported'
        elif not g.endswith('setup'):
            want=c['expected']
            # Historical evidence input expected statuses used by both systems.
            # A conflict and conservative unknown are equivalent abstentions ONLY
            # when the historical expectation already marks absence of an answer.
            def normalize(x):return 'no_answer' if g=='historical_evidence_question' and x in ('unknown','conflict') else x
            vp=normalize(a)==normalize(want);zp=normalize(z)==normalize(want)
            rec.update(vincent_pass=vp,zero_pass=zp);s=summary.setdefault(g,{'cases':0,'vincent_correct':0,'zero_correct':0,'both':0,'vincent_only':0,'zero_only':0,'neither':0});s['cases']+=1;s['vincent_correct']+=vp;s['zero_correct']+=zp;s['both' if vp and zp else 'vincent_only' if vp else 'zero_only' if zp else 'neither']+=1
        records.append(rec)
    files=sorted((zero/'ix_zero').rglob('*.py'));digest=hashlib.sha256()
    for f in files:digest.update(f.relative_to(zero).as_posix().encode()+b'\0'+hashlib.sha256(f.read_bytes()).digest())
    return {'scope':'Actual separate Zero runtime on common native arithmetic, unweighted directed graph, and containment evidence tasks. No claim about v10 lifecycle equivalence, AGI, or global parity. Synthetic cases authored by developer, not independently blinded.','zero_version':raw['version'],'zero_python_files':len(files),'zero_source_tree_sha256':digest.hexdigest(),'summary':summary,'records':records}

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--zero',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();r=run(a.zero);a.out.write_text(json.dumps(r,indent=2,sort_keys=True)+'\n',encoding='utf-8');print(json.dumps(r['summary'],indent=2))
