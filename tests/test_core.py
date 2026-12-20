import unittest
import random
from vincent.core import Problem, solve, analyze, replay
from vincent.examples import action, mountain, workshop


def p(actions,initial=('a',),goal=('b',)):
    return Problem.parse(dict(initial=list(initial),goal=list(goal),actions=actions))

class CoreTests(unittest.TestCase):
    def test_mountain_unknown(self):
        r=analyze(mountain()); self.assertEqual(r['vincent']['cost'],240);self.assertEqual(r['hypothesis']['cost'],40)
    def test_mountain_available(self):
        r=analyze(mountain('available'));self.assertEqual(r['vincent']['cost'],40);self.assertIsNone(r['hypothesis'])
    def test_mountain_excluded(self):
        r=analyze(mountain('excluded'));self.assertEqual(r['vincent']['cost'],240);self.assertIsNone(r['hypothesis'])
    def test_composition(self):
        r=analyze(workshop());self.assertEqual(r['vincent']['cost'],17);self.assertEqual(r['conventional']['cost'],90)
    def test_goal_already(self):
        self.assertEqual(solve(p([],goal=('a',))).cost,0)
    def test_unreachable(self):
        self.assertEqual(solve(p([])).status,'unreachable')
    def test_limit(self):
        self.assertEqual(solve(p([action('go',['a'],['b'])]),limit=0).status,'limit')
    def test_goal_at_limit(self):
        self.assertEqual(solve(p([action('go',['a'],['b'])]),limit=1).cost,1)
    def test_no_goal_sacrifice(self):
        problem=p([action('bad',['a'],['b'],['c']),action('good',['a'],['b'],[],5)],('a','c'),('b','c'))
        self.assertEqual(solve(problem).steps,('good',))
    def test_repair_after_deletion(self):
        problem=p([action('make',['a'],['b'],['c']),action('restore',['b'],['c'])],('a','c'),('b','c'))
        self.assertEqual(solve(problem).steps,('make','restore'))
    def test_unknown_prerequisite(self):
        self.assertEqual(solve(p([action('go',['missing'],['b'])])).status,'unreachable')
    def test_lower_cost_late(self):
        problem=p([action('expensive',['a'],['b'],[],10),action('step1',['a'],['c'],[],2),action('step2',['c'],['b'],[],2)])
        self.assertEqual(solve(problem).cost,4)
    def test_replay_excluded(self):
        with self.assertRaises(ValueError):replay(mountain('excluded'),['Use mountain trail (hypothetical)'],conditional=True)
    def test_replay_unknown(self):
        with self.assertRaises(ValueError):replay(mountain(),['Use mountain trail (hypothetical)'])
    def test_replay_incomplete(self):
        with self.assertRaises(ValueError):replay(workshop(),['Shape spare wood'])
    def test_replay_invalid_sequence(self):
        with self.assertRaises(ValueError):replay(workshop(),['Install handle','Shape spare wood'])
    def test_roundtrip(self):
        self.assertEqual(Problem.parse(workshop().to_dict()),workshop())
    def test_bad_cost(self):
        for c in [0,-1,True,1.5,1000001]:
            with self.subTest(c=c),self.assertRaises(ValueError):p([action('go',['a'],['b'],cost=c)])
    def test_bad_status(self):
        with self.assertRaises(ValueError):p([action('go',['a'],['b'],status='verified')])
    def test_bad_delete(self):
        with self.assertRaises(ValueError):p([action('go',['a'],['b'],['b'])])
    def test_duplicate_name(self):
        with self.assertRaises(ValueError):p([action('go',['a'],['b'])]*2)
    def test_no_relaxation(self):
        problem=p([action('go',['a'],['b'],status='excluded')]); self.assertEqual(solve(problem,conditional=True).status,'unreachable')
    def test_unknown_not_improvement(self):
        problem=p([action('go',['a'],['b'],cost=1),action('maybe',['a'],['b'],cost=2,conventional=False,status='unconfirmed')]);self.assertIsNone(analyze(problem)['hypothesis'])
    def test_multiple_random_state_spaces(self):
        # Independent randomized multi-effect actions, not benchmark families.
        rng=random.Random(771901);fs=list('abcde')
        for i in range(200):
            actions=[]
            for j in range(8):
                pre=rng.sample(fs,rng.randint(0,3));add=rng.sample(fs,rng.randint(1,2));rem=rng.sample([x for x in fs if x not in add],rng.randint(0,2))
                actions.append(action(str(j),pre,add,rem,rng.randint(1,6),rng.choice([True,False]),rng.choice(['available','available','unconfirmed','excluded'])))
            problem=p(actions,rng.sample(fs,rng.randint(0,4)),rng.sample(fs,rng.randint(1,3)))
            for conditional in [False,True]:
                v=solve(problem,conditional=conditional);f=solve(problem,reverse=False,conditional=conditional)
                self.assertEqual(v.cost,f.cost,(i,conditional))
                if v.cost is None:self.assertEqual(v.status,f.status)
                else:self.assertEqual(replay(problem,v.steps,conditional=conditional)[0],v.cost)
