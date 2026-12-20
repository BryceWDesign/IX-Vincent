"""Fresh exact linear equation fixtures; independent rational reference."""
import argparse,json,random
from fractions import Fraction
from pathlib import Path
from collections import Counter
from vincent.algebra import solve_equation

def run():
    rng=random.Random(115205);rows=[]
    # Generate exact solutions independently from the solver. Each side is
    # deliberately factored, with constants and signed coefficient fractions.
    for i in range(200):
        a,b,c,d=[rng.randint(-30,30) for _ in range(4)]
        if a==c:c+=1
        k=rng.randint(1,13);j=rng.randint(1,13)
        eq=f'({a}*x+({b}))/{k}=({c}*x+({d}))/{j}'
        A=Fraction(a,k)-Fraction(c,j);B=Fraction(d,j)-Fraction(b,k)
        expected=str(B/A) if A else 'all rationals' if not B else 'none'
        result=solve_equation(eq)
        rows.append({'id':i,'equation':eq,'expected':expected,'result':result,'passed':result['solution']==expected})
    for i in range(20):
        a,b=rng.randint(-30,30),rng.randint(-30,30)
        eq=f'{a}*x+({b})={a}*x+({b})';result=solve_equation(eq)
        rows.append({'id':200+i,'equation':eq,'expected':'all rationals','result':result,'passed':result['solution']=='all rationals'})
        eq=f'{a}*x+({b})={a}*x+({b+1})';result=solve_equation(eq)
        rows.append({'id':220+i,'equation':eq,'expected':'none','result':result,'passed':result['solution']=='none'})
    assert all(r['passed'] for r in rows)
    return {'seed':115205,'scope':'Authored exact single-variable linear equations; not mathematical discovery or arbitrary symbolic algebra.','summary':dict(Counter('pass' if r['passed'] else 'fail' for r in rows)),'records':rows}
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--out',required=True,type=Path);a=p.parse_args();r=run();a.out.write_text(json.dumps(r,indent=2,sort_keys=True)+'\n');print(json.dumps(r['summary']))
