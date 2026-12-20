import json
import random
import tempfile
import unittest
from fractions import Fraction
from pathlib import Path
from vincent.foundations import calculate, entail, empty_context, ingest, assess, add_document, research, command
from vincent.server import Store

class FoundationsTests(unittest.TestCase):
    def test_exact_arithmetic(self):
        self.assertEqual(calculate('0.1 + 0.2'),'3/10')
        self.assertEqual(calculate('-(2/3)**2+1/3'),'-1/9')
        self.assertEqual(calculate('2**-3'),'1/8')
    def test_arithmetic_random(self):
        r=random.Random(417)
        for _ in range(300):
            a,b,c,d=[r.randint(1,100) for _ in range(4)]
            self.assertEqual(calculate(f'({a}/{b})*({c}/{d})-({a}/{d})'),str(Fraction(a,b)*Fraction(c,d)-Fraction(a,d)))
    def test_reject_arithmetic(self):
        for s in ['1/0','2**33','__import__("os")','[1][0]','True','1e9','1//2','2**(1/2)','(' * 500]:
            with self.subTest(s=s),self.assertRaises(ValueError):calculate(s)
    def test_boolean(self):
        self.assertEqual(entail(['A','not A or B'],'B')['status'],'entailed')
        self.assertEqual(entail(['not B'],'B')['status'],'refuted')
        r=entail(['A or B'],'B');self.assertEqual(r['status'],'underdetermined');self.assertEqual(r['counterexample'],{'A':True,'B':False})
        self.assertEqual(entail(['A','not A'],'B')['status'],'inconsistent')
    def test_logic_reject(self):
        for s in ['f()','1','A==B','A+B','A and 2',' or '.join('x'+str(i) for i in range(11))]:
            with self.subTest(s=s),self.assertRaises(ValueError):entail([],s)
    def test_evidence_revision(self):
        c=empty_context();ingest(c,'s1','a is inside b.');ingest(c,'s2','b is inside c.')
        self.assertTrue(assess(c,'a','c')['value']);self.assertEqual(len(assess(c,'a','c')['proof']),2)
        ingest(c,'s3','b is not inside c.');self.assertEqual(assess(c,'a','c')['status'],'unknown')
        command('retract: s3',c);self.assertTrue(assess(c,'a','c')['value'])
        command('retract: s2',c);self.assertEqual(assess(c,'a','c')['status'],'unknown')
    def test_indirect_conflict(self):
        c=empty_context();ingest(c,'s1','a is inside b.');ingest(c,'s2','b is inside c.');ingest(c,'s3','a is not inside c.');ingest(c,'s4','x is inside y.')
        self.assertEqual(assess(c,'a','c')['status'],'unknown');self.assertTrue(assess(c,'x','y')['value']);self.assertEqual(len(assess(c,'a','c')['quarantined_edges']),2)
    def test_cycle(self):
        c=empty_context();ingest(c,'s1','a is inside b.');ingest(c,'s2','b is inside a.');ingest(c,'s3','b is inside c.')
        self.assertEqual(assess(c,'a','c')['status'],'unknown');self.assertTrue(assess(c,'b','c')['value'])
    def test_negative_evidence(self):
        c=empty_context();ingest(c,'s','a is not inside b.');self.assertIs(assess(c,'a','b')['value'],False);self.assertIsNone(assess(c,'b','a')['value'])
    def test_source_overwrite(self):
        c=empty_context();ingest(c,'s','a is inside b.');ingest(c,'s','a is not inside b.');self.assertIs(assess(c,'a','b')['value'],False)
    def test_random_reachability(self):
        rng=random.Random(99)
        for i in range(100):
            c=empty_context();edges={(a,b) for a in range(6) for b in range(a+1,6) if rng.random()<.35}
            for j,(a,b) in enumerate(sorted(edges)):ingest(c,f's{j}',f'n{a} is inside n{b}.')
            closure=set(edges)
            for k in range(6):
                for a in range(6):
                    for b in range(6):
                        if (a,k) in closure and (k,b) in closure:closure.add((a,b))
            for a in range(6):
                for b in range(a+1,6):self.assertEqual(assess(c,f'n{a}',f'n{b}')['value'],True if (a,b) in closure else None)
    def test_document_grounding(self):
        c=empty_context();add_document(c,'a','A bicycle uses wheels.\nA wheel rotates.');add_document(c,'b','A bicycle has pedals.')
        r=research(c,'bicycle','wheels');self.assertEqual([x['title'] for x in r['sources']],['a']);self.assertFalse(r['truth_verified']);self.assertEqual(r['sources'][0]['excerpts'][0]['line'],1)
        self.assertEqual(research(c,'bicycle','engine')['status'],'unknown')
        with self.assertRaises(ValueError):add_document(c,'../secrets','text')
    def test_session_context(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'db';st=Store(p);a=st.create();b=st.create()
            st.message(a,'mountain');st.message(a,'remember: preference | lower cost');st.message(a,'evidence: s | x is inside y.');st.message(a,'document: note | A blue bicycle.')
            st=Store(p)
            def last(sid,m):return st.message(sid,m)['messages'][-1]['text']
            self.assertIn('lower cost',last(a,'recall: preference'));self.assertIn('No stored',last(b,'recall: preference'))
            self.assertTrue(json.loads(last(a,'is x inside y?'))['value']);self.assertIsNone(json.loads(last(b,'is x inside y?'))['value'])
            self.assertEqual(json.loads(last(a,'Research blue: bicycle'))['status'],'retrieved_evidence')
            self.assertIn('240 minutes',last(a,'solve'));self.assertIn('Note removed',last(a,'forget: preference'));self.assertIn('No stored',last(a,'recall: preference'))
    def test_migration(self):
        import sqlite3
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'db';db=sqlite3.connect(p);db.execute('CREATE TABLE sessions(id TEXT PRIMARY KEY, model TEXT, messages TEXT NOT NULL)');db.execute('INSERT INTO sessions VALUES(?,?,?)',('old',None,'[]'));db.commit();db.close()
            st=Store(p);self.assertIn('3/4',st.message('old','calculate 1/2+1/4')['messages'][-1]['text'])
    def test_unknown_command(self):self.assertIsNone(command('invent a general theory',empty_context()))
