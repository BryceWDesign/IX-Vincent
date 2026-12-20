import copy
import json
import tempfile
import unittest
from pathlib import Path
from vincent.core import Problem, replay
from vincent.examples import action
from vincent.invention import transfer, review_assumptions, mappings, scene
from vincent.invention_examples import analogy_lab, assumption_lab
from vincent.chat import reply
from vincent.server import Store
from research.invention_benchmark import run


class InventionTests(unittest.TestCase):
    def test_source_snapshot_effects(self):
        r=transfer(analogy_lab()); a=r['episodes'][0]
        self.assertEqual(a['status'],'hypothesis')
        self.assertEqual(a['example_transitions'][0],dict(requires=['empty:crate','ready:cart'],adds=['filled:crate'],removes=['empty:crate']))
        self.assertEqual(r['augmented']['vincent']['cost'],90)
        self.assertEqual(r['augmented']['hypothesis']['cost'],12)
        self.assertEqual(replay(Problem.parse(r['augmented_model']),r['augmented']['hypothesis']['steps'],conditional=True)[0],12)

    def test_no_source_mutation(self):
        x=analogy_lab(); old=copy.deepcopy(x); transfer(x); self.assertEqual(x,old)

    def test_ambiguous_mappings_withhold(self):
        x=analogy_lab();x['transfer']['target']['relations'].append(['desk','fits','crate'])
        r=transfer(x);self.assertEqual(r['episodes'][0]['status'],'ambiguous');self.assertIsNone(r['augmented']['hypothesis'])

    def test_equivalent_mappings_allow_one_transition(self):
        x=analogy_lab(); ep=x['transfer']['episodes'][0];ep['before']=[['empty','box']];ep['after']=[['filled','box']]
        x['transfer']['target']['relations'].append(['desk','fits','crate'])
        r=transfer(x);self.assertEqual(r['episodes'][0]['mapping_count'],2);self.assertEqual(r['episodes'][0]['distinct_transitions'],1)
        self.assertEqual(r['episodes'][0]['status'],'hypothesis')

    def test_no_match(self):
        x=analogy_lab();x['transfer']['target']['relations']=[]
        self.assertEqual(transfer(x)['episodes'][0]['status'],'no_analogy')

    def test_limit_is_not_agreement(self):
        r=transfer(analogy_lab(),limit=1);self.assertEqual(r['episodes'][0]['status'],'limit');self.assertIsNone(r['augmented']['hypothesis'])

    def test_excluded_transition(self):
        x=analogy_lab();x['transfer']['problem']['actions'].append(action('No reuse',[],['filled:crate'],['empty:crate'],1,False,'excluded'))
        r=transfer(x);self.assertEqual(r['episodes'][0]['status'],'excluded');self.assertIsNone(r['augmented']['hypothesis'])

    def test_target_prerequisite_not_assumed(self):
        x=analogy_lab();x['transfer']['problem']['initial'].remove('ready:cart')
        r=transfer(x);self.assertEqual(r['episodes'][0]['status'],'hypothesis');self.assertIsNone(r['augmented']['hypothesis'])

    def test_injective_mapping_and_self_loop(self):
        s=scene(dict(entities=['a','b'],relations=[['a','r','a'],['a','r','b']]))
        t=scene(dict(entities=['x','y'],relations=[['x','r','x'],['x','r','y']]))
        self.assertEqual(mappings(s,t)[0],[dict(a='x',b='y')])

    def test_validation(self):
        for update in ('unknown_entity','duplicate','bad_cost','empty_delta','disconnected'):
            x=analogy_lab();ep=x['transfer']['episodes'][0]
            if update=='unknown_entity': ep['before'].append(['ready','unknown'])
            elif update=='duplicate': ep['scene']['relations']*=2
            elif update=='bad_cost': ep['target_cost']=True
            elif update=='empty_delta': ep['after']=ep['before']
            else: ep['scene']['entities'].append('orphan')
            with self.subTest(update=update),self.assertRaises(ValueError):transfer(x)

    def test_assumption_frontier(self):
        x=assumption_lab();old=copy.deepcopy(x);r=review_assumptions(x)
        self.assertEqual([(v['relaxed'],v['plan']['cost']) for v in r['frontier']], [([],60),(['bound'],30),(['bound','printed'],4)])
        self.assertEqual(r['original_goal'],['received']);self.assertEqual(x,old)

    def test_hard_goal_cannot_be_soft(self):
        x=assumption_lab();x['assumption_review']['soft_goals'].append('received')
        with self.assertRaises(ValueError):review_assumptions(x)

    def test_excluded_never_used_in_review(self):
        x=assumption_lab();x['assumption_review']['problem']['actions']=[action('No',[],['received','bound','printed'],[],1,False,'excluded')]
        self.assertEqual(review_assumptions(x)['frontier'],[])

    def test_chat_roundtrip_and_persistence(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/'sessions.sqlite3';store=Store(path);sid=store.create()
            data=store.message(sid,'analogy lab');self.assertIn('Conditional alternative: 12',data['messages'][-1]['text'])
            data=Store(path).message(sid,'confirm: Analogy prior_transfer');self.assertIn('cannot be promoted',data['messages'][-1]['text'])
            data=Store(path).message(sid,'why');self.assertIn('Structural analogy',data['messages'][-1]['text'])
            data=store.message(sid,'assumption lab');self.assertIn('Original goal stays fixed',data['messages'][-1]['text'])
            answer,model=reply(json.dumps(analogy_lab()),None);self.assertIn('Conditional alternative',answer);self.assertEqual(model,analogy_lab())

    def test_benchmark(self):
        s=run()['summary'];self.assertEqual(s['reference_agreements'],240);self.assertEqual(s['random_matcher_agreements'],150)
        self.assertEqual(s['assumption_frontier_agreements'],80);self.assertEqual(s['misleading_proposals'],40);self.assertEqual(s['misleading_withdrawn'],40);self.assertEqual(s['available_promotions'],0)
