import copy
import json
import random
import tempfile
import threading
import unittest
from itertools import product
from pathlib import Path
from urllib.request import Request,urlopen
from vincent.core import Problem,solve,replay
from vincent.discovery import discover,add_observation,version_space,verdict
from vincent.discovery_examples import resource_lab
from vincent.examples import action
from vincent.chat import reply
from vincent.server import Store,make_server


class DiscoveryTests(unittest.TestCase):
    def test_absent_action_formed(self):
        p=resource_lab();r=discover(p)
        self.assertEqual(len(p['discovery']['problem']['actions']),1)
        self.assertEqual(r['original']['vincent']['cost'],90)
        self.assertEqual(r['augmented']['vincent']['cost'],90)
        self.assertEqual(r['augmented']['hypothesis']['cost'],17)
        self.assertEqual(r['augmented']['hypothesis']['steps'],('Hypothesis reuse(board,drawer)',))
        a=Problem.parse(r['augmented_model']);h=r['augmented']['hypothesis']
        self.assertEqual(replay(a,h['steps'],conditional=True)[0],17)
        with self.assertRaises(ValueError): replay(a,h['steps'])
        self.assertEqual(solve(a,conditional=True,reverse=False).cost,17)
    def test_inquiry_and_revision(self):
        p=resource_lab();q=discover(p)['next_inquiry']
        self.assertEqual((q['source'],q['worst_case_eliminated']),('strip',1))
        for y in [False,True]:
            r=discover(add_observation(p,'reuse','strip','drawer',y))
            self.assertEqual(r['schemas'][0]['surviving_rules'],1)
            self.assertIsNone(r['next_inquiry'])
            self.assertEqual(next(c['status'] for c in r['candidates'] if c['source']=='strip'),'supported' if y else 'contradicted')
        self.assertEqual(len(p['discovery']['schemas'][0]['observations']),6)
    def test_retract_conflict(self):
        r=discover(add_observation(resource_lab(),'reuse','board','drawer',False))
        self.assertEqual(r['schemas'][0]['state'],'inconsistent')
        self.assertIsNone(r['augmented']['hypothesis']);self.assertEqual(r['augmented']['vincent']['cost'],90)
    def test_no_evidence(self):
        p=resource_lab();p['discovery']['schemas'][0]['observations']=[]
        r=discover(p);self.assertTrue(all(c['status']=='ambiguous' for c in r['candidates']));self.assertIsNone(r['augmented']['hypothesis'])
    def test_missing_attribute(self):
        p=resource_lab();del p['discovery']['objects'][0]['features']['fits'];r=discover(p)
        self.assertEqual(next(c['status'] for c in r['candidates'] if c['source']=='board'),'missing_features');self.assertIsNone(r['augmented']['hypothesis'])
    def test_blocked_pair(self):
        p=resource_lab();p['discovery']['schemas'][0]['blocked']=[['board','drawer']];r=discover(p)
        self.assertEqual(next(c['status'] for c in r['candidates'] if c['source']=='board'),'excluded');self.assertIsNone(r['augmented']['hypothesis'])
        with self.assertRaises(ValueError):add_observation(p,'reuse','board','drawer',True)
    def test_excluded_effect_not_renamed(self):
        p=resource_lab();p['discovery']['problem']['actions'].append(action('Forbidden transition',['have:board'],['ready:drawer'],status='excluded'))
        r=discover(p);self.assertTrue(all(c['status']=='excluded' for c in r['candidates']));self.assertIsNone(r['augmented']['hypothesis'])
    def test_preserve_goal_and_consumption(self):
        p=resource_lab();p['discovery']['problem']['goal'].append('have:board');p['discovery']['schemas'][0]['removes']=['have:{source}'];r=discover(p)
        self.assertIsNone(r['augmented']['hypothesis']);self.assertEqual(r['augmented']['vincent']['cost'],90)
    def test_compose_two_novel_actions(self):
        p=resource_lab();d=p['discovery'];d['problem']['goal']=['finished:drawer'];d['problem']['actions'][0]['adds']=['finished:drawer']
        s=copy.deepcopy(d['schemas'][0]);s['name']='finish';s['requires']=['ready:{target}','have:{source}'];s['adds']=['finished:{target}'];s['cost']=3;d['schemas'].append(s)
        r=discover(p);self.assertEqual(r['augmented']['hypothesis']['cost'],20)
        self.assertEqual(len(r['augmented']['hypothesis']['steps']),2)
    def test_validation(self):
        for change in ('feature','cost','template','duplicate','bad_bool','unknown_key'):
            p=resource_lab();s=p['discovery']['schemas'][0]
            if change=='feature':s['features'].append('elsewhere.a')
            if change=='cost':s['cost']=True
            if change=='template':s['adds']=['{source.__class__}']
            if change=='duplicate':p['discovery']['objects'].append(copy.deepcopy(p['discovery']['objects'][0]))
            if change=='bad_bool':s['observations'][0]['success']=1
            if change=='unknown_key':s['command']='execute'
            with self.subTest(change=change),self.assertRaises(ValueError):discover(p)
    def test_rule_class_limit(self):
        fs=['a','b'];obs=[{'features':dict(zip(fs,r)),'success':r[0]!=r[1]} for r in product((False,True),repeat=2)]
        self.assertFalse(version_space(fs,obs));self.assertEqual(verdict((),(True,False)),'inconsistent')
        # A conjunction fitted to partial XOR data can be confidently wrong.
        partial=[o for o in obs if o['features']!={'a':True,'b':True} and o['features']!={'a':True,'b':False}]
        self.assertEqual(verdict(version_space(fs,partial),(True,True)),'ambiguous')
        # Out-of-class hidden disjunction: two positives force the constant/short rule.
        obs2=[{'features':{'a':False,'b':True},'success':True},{'features':{'a':True,'b':False},'success':True}]
        self.assertEqual(verdict(version_space(fs,obs2),(False,False)),'supported') # XOR actual false
        self.assertFalse(version_space(fs,obs2+[{'features':{'a':False,'b':False},'success':False}]))
    def test_random_ground_transfer(self):
        rng=random.Random(2139)
        for n in range(120):
            p=resource_lab();d=p['discovery'];s=d['schemas'][0];fs=s['features'];true_rule=[(i,rng.choice((True,False))) for i in rng.sample(range(3),rng.randint(1,3))]
            def truth(row):return all(row[i]==v for i,v in true_rule)
            s['observations']=[{'features':dict(zip(fs,row)),'success':truth(row)} for row in product((False,True),repeat=3)]
            d['objects']=[];d['problem']['initial']=['need:target']
            d['problem']['goal']=['ready:target'];d['problem']['actions']=[action('Baseline',['need:target'],['ready:target'],cost=90)]
            light=rng.choice((True,False));d['objects'].append({'id':'target','kind':'task','features':{'light':light}})
            expected=[]
            for j in range(5):
                name=f'novel{n}_{j}';a,b=rng.choice((True,False)),rng.choice((True,False));d['objects'].append({'id':name,'kind':'material','features':{'rigid':a,'fits':b}});d['problem']['initial'].append('have:'+name)
                if truth((a,b,light)):expected.append(name)
            r=discover(p);self.assertEqual([c['source'] for c in r['candidates'] if c['status']=='supported'],expected)
            self.assertEqual(r['augmented']['vincent']['cost'],90)
            self.assertEqual(r['augmented']['hypothesis']['cost'] if r['augmented']['hypothesis'] else None,17 if expected else None)
    def test_chat_persistence(self):
        with tempfile.TemporaryDirectory() as td:
            st=Store(Path(td)/'db');sid=st.create();r=st.message(sid,'resource lab');self.assertIn('17 minutes',r['messages'][-1]['text'])
            r=st.message(sid,'observe: reuse strip drawer no');self.assertIn('1 surviving rules',r['messages'][-1]['text'])
            r=Store(Path(td)/'db').message(sid,'discover');self.assertEqual(len(r['model']['discovery']['schemas'][0]['observations']),7)
            r=st.message(sid,'confirm: Hypothesis reuse(board,drawer)');self.assertIn('cannot be promoted',r['messages'][-1]['text'])
    def test_chat_json_and_switch(self):
        s,m=reply(json.dumps(resource_lab()),None);self.assertIn('Discovery model accepted',s)
        s,m=reply('what should I test?',m);self.assertIn('reuse(strip,drawer)',s)
        s,m=reply('mountain',m);self.assertIn('40 minutes',s);self.assertNotIn('discovery',m)
    def test_http_discovery(self):
        with tempfile.TemporaryDirectory() as td,make_server(0,Path(td)/'db') as server:
            th=threading.Thread(target=server.serve_forever,daemon=True);th.start()
            def post(path,body):
                with urlopen(Request(f'http://127.0.0.1:{server.server_port}'+path,data=json.dumps(body).encode(),headers={'Content-Type':'application/json'}),timeout=5) as r:return json.load(r)
            try:
                sid=post('/api/session',{})['session'];r=post('/api/chat',{'session':sid,'message':'resource lab'});self.assertIn('17 minutes',r['messages'][-1]['text'])
                r=post('/api/chat',{'session':sid,'message':'observe: reuse board drawer no'});self.assertIn('No rule fits',r['messages'][-1]['text'])
                self.assertNotIn('Conditional alternative:',r['messages'][-1]['text'])
            finally:server.shutdown();th.join(timeout=5)
