import copy,json,random,tempfile,threading,unittest
from pathlib import Path
from urllib.request import Request,urlopen
from urllib.error import HTTPError
from vincent.numeric import (investigate_numeric,add_numeric_observation,lab,fit_scales,
                             combine,reduce_row,lens,bounded,sequence,SCALES,OFFSET)
from vincent.algebra import solve_equation
from vincent.dialogue import converse
from vincent.foundations import empty_context
from vincent.server import Store,make_server

def make(xs,ys,queries=(),pool=(),audit=()):
    return {'numeric':{'observations':[{'x':list(x),'y':y} for x,y in zip(xs,ys)],
                       'queries':[list(x) for x in queries],'eligible':[list(x) for x in pool],
                       'audit':[{'x':list(x),'y':y} for x,y in audit]}}

class ResidualTests(unittest.TestCase):
    def test_affine_inverse(self):
        self.assertEqual(fit_scales([2,5,9],[5,11,19]),((2,1),))
    def test_residual_impossible(self):self.assertEqual(fit_scales([1,3],[0,1]),())
    def test_inverse_matches_brute_force(self):
        rng=random.Random(511)
        for _ in range(160):
            xs=[rng.randint(-10,10) for _ in range(rng.randint(1,5))]
            a=rng.choice(SCALES);b=rng.randint(-70,70)
            ys=[a*x+b+(rng.randint(-2,2) if rng.random()<.2 else 0) for x in xs]
            brute={(a,b) for a in SCALES for b in range(-OFFSET,OFFSET+1) if all(a*x+b==y for x,y in zip(xs,ys))}
            self.assertEqual(set(fit_scales(xs,ys)),brute)
    def test_undefined_operand(self):
        self.assertIsNone(combine('mod',5,0));self.assertIsNone(combine('floor_div',5,0));self.assertIsNone(combine('multiply',None,2))
    def test_gap_and_run_lenses(self):
        self.assertEqual(lens((3,3,-1,3),'gaps'),(0,-4,4));self.assertEqual(lens((3,3,-1,3),'runs'),(3,-1,3))
        self.assertEqual(reduce_row(lens((3,3,-1,3),'unique'),'length'),2)
    def test_input_and_magnitude_limits(self):
        for x in ([],[True],[10001],['2'],[1]*17):
            with self.subTest(x=x),self.assertRaises(ValueError):sequence(x)
        self.assertIsNone(bounded(10**10))

class NumericTests(unittest.TestCase):
    def test_no_data(self):
        r=investigate_numeric(make([],[],[[1,2]]));self.assertEqual(r['stage'],'insufficient_observations');self.assertIsNone(r['predictions'][0]['full'])
    def test_same_shape_ambiguity(self):
        r=investigate_numeric(lab());self.assertIsNone(r['predictions'][0]['full']);self.assertEqual(r['predictions'][0]['preferred'],8)
    def test_inquiry_expands_representation(self):
        m=lab();r=investigate_numeric(m);q=r['next_inquiry']['x']
        m2=add_numeric_observation(m,q,len(set(q)));r2=investigate_numeric(m2)
        self.assertNotIn(q,[o['x'] for o in m['numeric']['observations']])
        self.assertEqual(r2['stage'],'representation_expanded')
        self.assertEqual([x['preferred'] for x in r2['predictions']],[2,3,1])
        self.assertLess(r2['distinct_behaviors'],r['distinct_behaviors'])
    def test_conflict_is_not_latest_wins(self):
        r=investigate_numeric(make([[1,2],[1,2]],[3,8],[[2,3]]))
        self.assertEqual(r['stage'],'contradictory_observations');self.assertEqual(r['conflicting_inputs'],[[1,2]]);self.assertIsNone(r['predictions'][0]['preferred'])
    def test_identical_duplicate(self):
        m=make([[1,2],[1,2]],[3,3],[[2,3]])
        self.assertEqual(investigate_numeric(m)['observations'],1)
    def test_observed_target_not_forecast(self):
        r=investigate_numeric(make([[1,2]],[3],[[1,2]]));self.assertTrue(r['predictions'][0]['observed']);self.assertEqual(r['predictions'][0]['full'],3)
    def test_unlearnable_labels(self):
        with self.assertRaises(ValueError):investigate_numeric(make([[1,2]],['outside'],[[3,4]]))
    def test_invalid_model_fields(self):
        with self.assertRaises(ValueError):investigate_numeric({'numeric':{'oracle':'dangerous'}})
        with self.assertRaises(ValueError):investigate_numeric({'numeric':{},'other':{}})
    def test_audit_partition_overlap(self):
        for m in (make([[1]],[1],audit=[([1],2)]),make([[1]],[1],pool=[[2]],audit=[([2],2)])):
            with self.assertRaises(ValueError):investigate_numeric(m)
    def test_query_pool_removed_from_inquiry(self):
        m=lab();m['numeric']['eligible']+=m['numeric']['queries']
        r=investigate_numeric(m);self.assertNotIn(r['next_inquiry']['x'],m['numeric']['queries'])
    def test_audit_labels_do_not_fit(self):
        m=lab();m['numeric']['audit']=[{'x':[4,4,4,4],'y':1}]
        m2=copy.deepcopy(m);m2['numeric']['audit'][0]['y']=15
        a,b=investigate_numeric(m),investigate_numeric(m2)
        self.assertEqual(a['pre_audit_predictions'],b['pre_audit_predictions']);self.assertEqual(a['witnesses'],b['witnesses']);self.assertEqual(a['work'],b['work'])
    def test_audit_contradiction_withdraws(self):
        m=lab();m['numeric']['audit']=[{'x':[4,4,4,4],'y':-123456789}]
        r=investigate_numeric(m);self.assertEqual(r['stage'],'audit_contradiction');self.assertTrue(r['audit']['withdrawn'])
        self.assertTrue(all(o['full'] is None and o['preferred'] is None and o['aggregate_preferred'] is None for o in r['predictions']));self.assertIsNone(r['next_inquiry'])
    def test_sealed_epoch(self):
        m=lab();m['numeric']['audit']=[{'x':[4,4,4,4],'y':1}]
        with self.assertRaises(ValueError):add_numeric_observation(m,[5,6],2)
    def test_full_consensus_safe_on_fit_family(self):
        rng=random.Random(537)
        for f in (sum,lambda x:len(set(x)),lambda x:x[0]*x[-1]-2,lambda x:3*sum(x)+2):
            inputs=[]
            while len(inputs)<16:
                x=tuple(rng.randint(-6,6) for _ in range(rng.randint(2,5)))
                if x not in inputs:inputs.append(x)
            train,queries=inputs[:8],inputs[8:]
            r=investigate_numeric(make(train,[f(x) for x in train],queries))
            self.assertGreater(r['distinct_behaviors'],0)
            self.assertTrue(all(row['full'] is None or row['full']==f(x) for row,x in zip(r['predictions'],queries)))
    def test_new_rows_not_frozen_lookup(self):
        m=lab();r=investigate_numeric(m)
        m2=copy.deepcopy(m);m2['numeric']['queries']=[[100,1,100]]
        r2=investigate_numeric(m2)
        self.assertEqual(r2['predictions'][0]['x'],[100,1,100]);self.assertEqual(m['numeric']['queries'],[x['x'] for x in r['predictions']])
    def test_deterministic(self):self.assertEqual(investigate_numeric(lab()),investigate_numeric(lab()))

class EquationTests(unittest.TestCase):
    def test_historical_equations(self):
        for eq,expected in [('3*(2*x-1)=x+4','7/5'),('x=x','all rationals'),('x=x+1','none')]:
            self.assertEqual(solve_equation(eq)['solution'],expected)
    def test_fraction_and_decimal(self):
        self.assertEqual(solve_equation('2*x+0.5=3.75')['solution'],'13/8')
        self.assertEqual(solve_equation('x/3=1/7')['solution'],'3/7')
    def test_reject_nonlinear_and_execution(self):
        for x in ('x*x=1','1/x=2','x=__import__("os")','y=2','x=1=2','x/0=1','x=1e3','x=True'):
            with self.subTest(x=x),self.assertRaises(ValueError):solve_equation(x)

class NumericDialogueTests(unittest.TestCase):
    def test_chat_and_query_isolation(self):
        ctx=empty_context();text,m=converse('numeric lab',None,ctx)
        self.assertIn('Numerical rule discovery',text)
        text,m2=converse('rule predict: 7,8,8',m,ctx);self.assertEqual(m,m2);self.assertIn('[7, 8, 8]',text)
        q=investigate_numeric(m)['next_inquiry']['x']
        text,m2=converse('rule sample: '+','.join(map(str,q))+' = '+str(len(set(q))),m,ctx)
        self.assertIn('representation_expanded',text);self.assertNotEqual(m,m2)
        self.assertIn('Suggested next observation',converse('what can I verify?',m2,ctx)[0])
        self.assertIn('7/5',converse('solve equation: 3*(2*x-1)=x+4',m2,ctx)[0])
    def test_unknown_and_other_modes_unchanged(self):
        ctx=empty_context();_,m=converse('numeric lab',None,ctx)
        text,m2=converse('What caused an unfamiliar physical observation?',m,ctx)
        self.assertIn('cannot yet interpret',text);self.assertEqual(m,m2)
        _,m2=converse('mountain',m,ctx);self.assertIn('actions',m2)
    def test_store_persistence(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'db';s=Store(p);sid=s.create()
            s.message(sid,'new numeric rule');s.message(sid,'rule sample: 3,1 = 4')
            t=Store(p);self.assertEqual(t.read(sid)['model']['numeric']['observations'],[{'x':[3,1],'y':4}])
            self.assertIsNone(t.read(t.create())['model'])
    def test_live_http(self):
        with tempfile.TemporaryDirectory() as d,make_server(0,Path(d)/'db') as server:
            thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
            base=f'http://127.0.0.1:{server.server_port}'
            def req(path,body=None):
                with urlopen(Request(base+path,data=json.dumps(body).encode() if body is not None else None,headers={'Content-Type':'application/json'}),timeout=8) as r:
                    return r.read()
            try:
                self.assertIn(b'Discover an integer rule',req('/'))
                sid=json.loads(req('/api/session',{}))['session']
                def ask(x):return json.loads(req('/api/chat',{'session':sid,'message':x}))
                self.assertIn('numeric',ask('numeric lab')['model'])
                self.assertIn('preferred proposal',ask('rule predict: 9,9,3')['messages'][-1]['text'])
                self.assertIn('representation_expanded',ask('rule sample: 3,9,9,3 = 2')['messages'][-1]['text'])
                self.assertIn('numeric',json.loads(req('/api/session/'+sid))['model'])
                with self.assertRaises(HTTPError) as e:ask('rule sample: invalid = 2')
                self.assertEqual(e.exception.code,400)
            finally:server.shutdown();thread.join(timeout=5)

class SourceNumericTests(unittest.TestCase):
    def sources(self,profile):
        m=lab()
        policies={
            'valid':{'reference':{'group':'g0','calibrated':True},'sensor':{'group':'g1','calibrated':False}},
            'shared':{'reference':{'group':'g0','calibrated':True},'sensor':{'group':'g0','calibrated':True}},
            'unverified':{'reference':{'group':'g0','calibrated':False},'sensor':{'group':'g1','calibrated':False}},
        }
        m['numeric']['sources']=policies[profile]
        first=[{**r,'source':'reference'} for r in m['numeric']['observations']]
        m['numeric']['observations']=first+[{**r,'source':'sensor','y':r['y']+1} for r in first]
        return m
    def test_isolated_calibration(self):
        r=investigate_numeric(self.sources('valid'))
        self.assertEqual(r['source_review']['accepted_observations'],3)
        self.assertEqual(r['source_review']['ignored_observations'],3)
        self.assertFalse(r['source_review']['actual_calibration_or_independence_verified'])
        self.assertEqual([p['preferred'] for p in r['predictions']],[8,9,7])
    def test_shared_group_withheld(self):
        for profile in ('shared','unverified'):
            r=investigate_numeric(self.sources(profile))
            self.assertEqual(r['stage'],'no_isolated_calibrated_observation')
            self.assertTrue(all(p['full'] is None and p['preferred'] is None for p in r['predictions']))
    def test_correlated_duplicate_not_promoted(self):
        m=self.sources('shared')
        for r in m['numeric']['observations']:r['y']=len(set(r['x']))+1
        self.assertEqual(investigate_numeric(m)['source_review']['admitted_source_ids'],[])
    def test_missing_source_rejected(self):
        m=self.sources('valid');m['numeric']['observations'][0].pop('source')
        with self.assertRaises(ValueError):investigate_numeric(m)
    def test_bad_calibration_declaration(self):
        m=self.sources('valid');m['numeric']['sources']['reference']['calibrated']='yes'
        with self.assertRaises(ValueError):investigate_numeric(m)
    def test_ignored_audit_overlap_rejected(self):
        m=self.sources('valid');m['numeric']['observations'].append({'x':[8,9],'y':3,'source':'sensor'});m['numeric']['audit']=[{'x':[8,9],'y':2}]
        with self.assertRaises(ValueError):investigate_numeric(m)
    def test_named_source_required_and_chat(self):
        m=self.sources('valid');ctx=empty_context()
        with self.assertRaises(ValueError):add_numeric_observation(m,[5,6],2)
        _,new=converse('rule sample reference: 3,9,9,3 = 2',m,ctx)
        self.assertEqual(new['numeric']['observations'][-1]['source'],'reference')
    def test_misdeclared_isolated_can_fail(self):
        xs=[[1,2],[2,4],[-1,6],[0,6],[-2,-3],[4,4],[8,2],[9,0]]
        m=make(xs,[sum(x)+1 for x in xs],[[7,8],[-9,-1]])
        m['numeric']['sources']={'r':{'group':'alone','calibrated':True}}
        for o in m['numeric']['observations']:o['source']='r'
        r=investigate_numeric(m)
        # The host's coherent false calibration cannot be identified by labels alone.
        self.assertEqual([p['preferred'] for p in r['predictions']],[16,-9])
