import copy
import json
import unittest
from itertools import product
from pathlib import Path
from tempfile import TemporaryDirectory
from vincent.independence import (domain,grammar,evaluate,validate_expr,investigate,experiment,observe,transfer_instrument,lab)
from vincent.chat import reply
from vincent.server import Store


def mk(n, obs, eligible=None, audit=(),prefix='x'):
    return {'independence':{'channels':[f'{prefix}{i}' for i in range(n)],'primary':[f'{prefix}0'], 'observations':[{'x':list(r),'y':y} for r,y in obs], 'eligible':[list(r) for r in (domain(n) if eligible is None else eligible)],'audit':[{'x':list(r),'y':y} for r,y in audit]}}


def source():
    rows=domain(2)
    m=mk(2,[(r,r[0]^r[1]) for r in rows[:3]],[],[(rows[3],0)])
    # The 2-bit grammar contains all truth tables, so three observations cannot uniquely identify one.
    # Use 3 bits, where the 3-op grammar is restricted; find an independently held-out row
    # for which the remaining rows uniquely identify an explicit conjunction.
    for hold in domain(3):
        rs=domain(3); truth=lambda r:r[0]&r[1]
        m=mk(3,[(r,truth(r)) for r in rs if r!=hold],[],[(hold,truth(hold))])
        inst=investigate(m)['instrument']
        if inst:return inst,m
    raise AssertionError('Fixture lacks unique hypothesis')

class IndependenceTests(unittest.TestCase):
    def test_grammar_masks_replay(self):
        for n in range(1,5):
            for mask,e,c in grammar(n):
                self.assertEqual(validate_expr(e,n),(e,c))
                self.assertEqual(mask,sum(evaluate(e,r)<<i for i,r in enumerate(domain(n))))
    def test_independent_small_grammar(self):
        # Independent tuple-valued evaluator, deliberately no semantic reuse from implementation.
        n=3; rs=list(product((0,1),repeat=n)); levels=[{tuple(r[i] for r in rs) for i in range(n)}|{(0,)*len(rs),(1,)*len(rs)}]
        for k in range(1,4):
            out={tuple(1-v for v in a) for a in levels[k-1]}
            for j in range(k):
                for a in levels[j]:
                    for b in levels[k-1-j]:
                        out|={tuple(int(x and y) for x,y in zip(a,b)),tuple(int(x or y) for x,y in zip(a,b)),tuple(int(x!=y) for x,y in zip(a,b))}
            levels.append(out)
        expected={sum(v<<i for i,v in enumerate(a)) for level in levels for a in level}
        self.assertEqual(expected,{m for m,_,_ in grammar(n)})
    def test_reconstruct(self):
        r=investigate(lab());self.assertEqual(r['stage'],'reconstruct_primary');self.assertTrue(r['narrow_conflicts']);self.assertIsNone(r['instrument'])
    def test_narrow_unfalsified_not_unique(self):
        r=investigate(mk(3,[((0,0,0),0)]));self.assertEqual(r['stage'],'primary_not_falsified');self.assertGreater(r['surviving_functions'],1);self.assertTrue(any(p['y'] is None for p in r['predictions']))
    def test_out_of_grammar(self):
        masks={v[0] for v in grammar(4)};mask=next(m for m in range(65536) if m not in masks)
        r=investigate(mk(4,[(row,(mask>>i)&1) for i,row in enumerate(domain(4))]));self.assertEqual(r['stage'],'inconsistent_full_grammar');self.assertTrue(all(p['y'] is None for p in r['predictions']))
    def test_disjoint_audit(self):
        with self.assertRaises(ValueError):investigate(mk(2,[((0,0),0)],audit=[((0,0),0)]))
    def test_audit_does_not_choose_hypothesis(self):
        a=mk(3,[((0,0,0),0)],audit=[((1,1,1),0)]);b=copy.deepcopy(a);b['independence']['audit'][0]['y']=1
        ra,rb=investigate(a),investigate(b);self.assertEqual(ra['surviving_functions'],rb['surviving_functions']);self.assertEqual(ra['next_inquiry'],rb['next_inquiry'])
    def test_audit_withdrawal(self):
        inst,m=source();m['independence']['audit'][0]['y']^=1;r=investigate(m)
        self.assertEqual(r['stage'],'audit_contradiction');self.assertIsNone(r['instrument']);self.assertIsNone(r['candidate']);self.assertEqual(r['audit']['incorrect'],1)
    def test_budget_eligible_and_input_not_mutated(self):
        m=lab(); original=copy.deepcopy(m); allowed={(0,0,1),(0,1,0)};m['independence']['eligible']=[list(x) for x in sorted(allowed)];orig=copy.deepcopy(m);seen=[]
        def oracle(r):seen.append(r);return r[0]&r[1]
        r=experiment(m,oracle,1);self.assertEqual(m,orig);self.assertEqual(len(seen),1);self.assertIn(seen[0],allowed);self.assertEqual(len(r['trace']),1)
    def test_no_oracle_when_no_budget(self):
        def fail(r):raise AssertionError('Unexpected query')
        self.assertEqual(experiment(lab(),fail,0)['trace'],[])
    def test_focus_independent_reference(self):
        m=lab();m['independence']['focus']=[[0,1,1],[1,1,1]];q=investigate(m)['next_inquiry'];obs={tuple(x['x']):x['y'] for x in m['independence']['observations']};sur=[e for _,e,_ in grammar(3) if all(evaluate(e,r)==v for r,v in obs.items())];scores=[]
        for row in domain(3):
            if row in obs:continue
            parts=[[e for e in sur if evaluate(e,row)==v] for v in (0,1)];gain=min(map(len,parts))
            if not gain:continue
            util=sum(len(p)*sum(len({evaluate(e,f) for e in p})==1 for f in m['independence']['focus']) for p in parts)
            scores.append((-util,-gain,row))
        self.assertEqual(tuple(q['x']),min(scores)[2])
    def test_instrument_acquisition_and_roundtrip(self):
        inst,m=source();e,c=validate_expr(json.loads(json.dumps(inst))['expression'],3)
        self.assertEqual([evaluate(e,r) for r in domain(3)],[r[0]&r[1] for r in domain(3)])
        m['independence']['audit']=[];self.assertIsNone(investigate(m)['instrument'])
    def test_transfer_fallible(self):
        inst,m=source();mapping={f'x{i}':f't{i}' for i in range(3)};target=mk(3,[((0,0,0),0)],prefix='t');r=transfer_instrument(inst,target,mapping)
        self.assertEqual(r['prior_status'],'consistent_not_verified');self.assertIsNone(r['target']['instrument'])
        changed=mk(3,[((0,0,0),1)],prefix='t');r=transfer_instrument(inst,changed,mapping);self.assertEqual(r['prior_status'],'rejected');self.assertEqual(r['prior_predictions'],[])
    def test_transfer_mapping_required(self):
        inst,m=source();
        with self.assertRaises(ValueError):transfer_instrument(inst,m,{'x0':'x0','x1':'x0','x2':'x2'})
    def test_malformed_inputs(self):
        for m in [mk(2,[((0,2),0)]),mk(2,[((0,0),True)]),mk(2,[((0,0),0),((0,0),1)])]:
            with self.assertRaises(ValueError):investigate(m)
        with self.assertRaises(ValueError):validate_expr(['var',-1],2)
        with self.assertRaises(ValueError):validate_expr(['not',['not',['not',['not',['var',0]]]]],2)
        with self.assertRaises(ValueError):experiment(lab(),lambda r:0,17)
    def test_chat_and_persistence(self):
        with TemporaryDirectory() as d:
            store=Store(Path(d)/'db.sqlite');sid=store.create();state=store.message(sid,'independence lab');self.assertIn('reconstruct_primary',state['messages'][-1]['text']);q=investigate(state['model'])['next_inquiry']['x'];msg='sample: '+','.join(map(str,q))+' = 0';store.message(sid,msg);store=Store(Path(d)/'db.sqlite');self.assertEqual(len(store.read(sid)['model']['independence']['observations']),4)
    def test_audit_rows_not_queried(self):
        m=mk(3,[((0,0,0),0)],eligible=[(1,1,1)],audit=[((1,1,1),0)]);self.assertIsNone(investigate(m)['next_inquiry'])
    def test_reject_duplicate_observation(self):
        with self.assertRaises(ValueError):observe(lab(),[0,0,0],1)
