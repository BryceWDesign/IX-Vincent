import json
import tempfile
import unittest
from pathlib import Path
from vincent.dialogue import converse
from vincent.foundations import empty_context
from vincent.server import Store
from vincent.counterfactual import resource_frontier
from vincent.examples import action,mountain
from vincent.core import Problem
from vincent.independence import domain


class DialogueTests(unittest.TestCase):
    def setUp(self):self.c=empty_context();self.m=None
    def ask(self,s):
        a,self.m=converse(s,self.m,self.c);return a
    def build(self):
        for q in ['I want delivered','I have document','I can post if I have document to get delivered in 60 minutes; available','I can email if I have document to get delivered in 4 minutes; alternative','use this model']:self.ask(q)
    def test_draft_isolated_and_explicit(self):
        self.ask('mountain');old=self.m
        self.ask('I want delivered');self.ask('I have document');self.assertEqual(old,self.m)
        self.ask('I can email if I have document to get delivered in 4 minutes; alternative')
        self.assertIn('unconfirmed',self.ask('show draft'))
        self.assertIn('Conditional alternative: 4',self.ask('use this model'));self.assertNotEqual(old,self.m)
    def test_context_cost(self):
        self.build();self.assertIn('56 minutes saved',self.ask('How much would I save?'))
        self.assertIn('email',self.ask('what can I verify?'));self.assertIn('4 minutes',self.ask('confirm: email'))
        self.assertIn('56 minutes (93.33%)',self.ask('How much would I save?'))
        self.ask('exclude: email');self.assertIn('0 minutes',self.ask('How much would I save?'))
        self.assertIn('Excluded actions stay excluded',self.ask('confirm: email'))
    def test_mixed_units_and_duplicate(self):
        self.ask('I want b');self.ask('I have a');self.ask('I can go if I have a to get b in 1 minutes')
        self.assertIn('one cost unit',self.ask('I can walk if I have a to get b in 2 cost units'))
        self.assertIn('exists',self.ask('I can go if I have a to get b in 2 minutes'))
    def test_draft_validation(self):
        with self.assertRaises(ValueError):self.ask('I want a,a')
        with self.assertRaises(ValueError):self.ask('I can jump if I have a to get b in 0 minutes')
        self.assertEqual([],self.c['dialogue']['draft']['actions'])
    def test_arithmetic_focus(self):
        self.assertIn('11/12',self.ask('What is (2/3)+(1/4)?'))
        self.assertEqual('Exact result: 11',self.ask('now multiply by 12'))
        self.assertIn('exact rational',self.ask('why?'));self.ask('mountain')
        self.assertIn('No current arithmetic',self.ask('add 5'))
    def test_evidence_revisit(self):
        self.ask('According to one, a is inside b.');self.ask('According to two, b is inside c.')
        self.assertIs(json.loads(self.ask('is a inside c?'))['value'],True)
        self.ask('According to three, a is not inside c.')
        self.assertIsNone(json.loads(self.ask('is that still true?'))['value'])
        self.ask('withdraw source three');self.assertIs(json.loads(self.ask('is it still true?'))['value'],True)
    def test_no_invention_from_unknown_prose(self):
        self.ask('mountain');old=self.m
        self.assertIn('cannot yet interpret',self.ask('What is an unfamiliar scientific theory?'));self.assertEqual(old,self.m)
    def test_instrument_requires_audit(self):
        self.ask('independence lab');self.assertIn('No independently audited',self.ask('keep this instrument as fit'))
        rows=domain(2);m={'independence':{'channels':['a','b'],'primary':['a'],'observations':[{'x':list(r),'y':r[0]&r[1]} for r in rows[:3]],'audit':[{'x':list(rows[3]),'y':1}], 'eligible':[]}}
        # Training and audit alone must not select a candidate using audit labels.
        self.ask(json.dumps(m));self.assertIn('No independently audited',self.ask('keep this instrument as fit'))
    def test_retained_instrument(self):
        rows=domain(3);m={'independence':{'channels':['a','b','c'],'primary':['a'],'observations':[{'x':list(r),'y':r[0]&r[1]} for r in rows if r!=(1,1,1)],'audit':[{'x':[1,1,1],'y':1}], 'eligible':[]}}
        # Find a partition with unique hypothesis and a nonempty disjoint audit.
        from vincent.independence import investigate
        for r in rows:
            m['independence']['observations']=[{'x':list(x),'y':x[0]&x[1]} for x in rows if x!=r];m['independence']['audit']=[{'x':list(r),'y':r[0]&r[1]}]
            if investigate(m)['instrument']:break
        else:self.fail('No audited fixture within grammar')
        self.ask(json.dumps(m));self.assertIn('Retained',self.ask('keep this instrument as fit'))
        self.ask('mountain');self.assertIn('prediction: 1',self.ask('apply fit to 1,1,0'));self.assertIn('requires fresh evidence',self.ask('apply fit to 1,1,0'))
    def test_persistent_draft_and_focus(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'db.sqlite';st=Store(path);sid=st.create();sid2=st.create()
            st.message(sid,'I want done');st.message(sid,'I have start');st=Store(path)
            self.assertIn('done',st.message(sid,'show draft')['messages'][-1]['text'])
            self.assertIn('No draft',st.message(sid2,'show draft')['messages'][-1]['text'])
            st.message(sid,'What is 3/7?');st=Store(path)
            self.assertIn('3',st.message(sid,'multiply by 7')['messages'][-1]['text'])
    def test_counterfactual_conversation(self):
        self.m=Problem.parse({'initial':['start'],'goal':['done'],'actions':[action('finish',['start','tool'],['done'],cost=4)]}).to_dict();old=self.m
        self.assertIn('Assume tool',self.ask('Which resources could help: tool, spare?'));self.assertEqual(old,self.m)
        self.assertIn('No available plan',self.ask('solve'))


class CounterfactualTests(unittest.TestCase):
    def setUp(self):self.p=Problem.parse({'initial':['a'],'goal':['z'],'actions':[action('one',['a','tool'],['z'],cost=7),action('two',['a','spare'],['z'],cost=4),action('forbidden',['a','bad'],['z'],cost=1,status='excluded'),action('hypothesis',['a','unknown'],['z'],cost=1,status='unconfirmed')]})
    def test_minimum_and_sort(self):
        r=resource_frontier(self.p,['tool','spare','bad','unknown']);self.assertEqual(1,r['minimum_additions']);self.assertEqual([['spare'],['tool']],[s['assume'] for s in r['solutions']]);self.assertEqual(frozenset({'a'}),self.p.initial)
    def test_no_fabricated_goal(self):
        with self.assertRaises(ValueError):resource_frontier(self.p,['z'])
    def test_no_eligible_resource(self):self.assertEqual('no_plan',resource_frontier(self.p,['bad','unknown'])['status'])
    def test_limit(self):self.assertEqual('undetermined',resource_frontier(self.p,['tool'],limit=0)['status'])
    def test_already_reachable(self):self.assertEqual(0,resource_frontier(mountain(),['spare'])['minimum_additions'])

class DialogueHTTPTests(unittest.TestCase):
    def test_live_conversation(self):
        from vincent.server import make_server
        from urllib.request import Request,urlopen
        import threading
        with tempfile.TemporaryDirectory() as d, make_server(0,Path(d)/'db.sqlite3') as srv:
            t=threading.Thread(target=srv.serve_forever,daemon=True);t.start()
            base=f'http://127.0.0.1:{srv.server_port}'
            def req(path,body=None):
                data=None if body is None else json.dumps(body).encode()
                with urlopen(Request(base+path,data=data,headers={'Content-Type':'application/json'} if data else {}),timeout=5) as res:return json.load(res)
            try:
                sid=req('/api/session',{})['session'];ask=lambda q:req('/api/chat',{'session':sid,'message':q})
                self.assertEqual(['done'],ask('I want done')['draft']['goal']);ask('I have start')
                ask('I can walk if I have start to get done in 5 minutes; available')
                self.assertEqual(['done'],req('/api/session/'+sid)['draft']['goal'])
                r=ask('use this model');self.assertIsNone(r['draft']);self.assertEqual(['done'],r['model']['goal']);self.assertIn('5 minutes',r['messages'][-1]['text'])
                ask('what is 2/7?');self.assertIn('Exact result: 2',ask('multiply by 7')['messages'][-1]['text'])
            finally:srv.shutdown();t.join(timeout=5)
