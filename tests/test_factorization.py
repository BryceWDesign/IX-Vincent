import copy,json,random,tempfile,threading,unittest
from pathlib import Path
from urllib.request import Request,urlopen
from urllib.error import HTTPError
from vincent.factorization import (domain,partitions,local_tables,infer,evaluate_witness,
                                   investigate_factorization,lab)
from vincent.dialogue import converse
from vincent.server import make_server,Store

class FactorizationTests(unittest.TestCase):
    def test_partitions_six(self):
        self.assertEqual(len(partitions(6)),10)
        for a,b in partitions(6):
            self.assertEqual(set(a)|set(b),set(range(6)));self.assertFalse(set(a)&set(b));self.assertIn(0,a)
    def test_partition_count_four(self):
        self.assertEqual(len(partitions(4)),7)
    def test_local_lift(self):
        r=domain(4)
        for mask,expanded in local_tables(4,(0,2)):
            for i,x in enumerate(r):self.assertEqual((expanded>>i)&1,(mask>>(2*x[0]+x[2]))&1)
    def test_unique_hidden_partition(self):
        r=investigate_factorization(lab())
        self.assertEqual(r["fit_count"],1)
        self.assertEqual(r["instrument"]["groups"],[[0,2,4],[1,3,5]])
        self.assertTrue(r["audit_pass"])
        self.assertTrue(all(p["full"] is not None and p["coverage_audited"]==p["full"] for p in r["predictions"]))
    def test_witness_evaluates(self):
        m=lab();r=investigate_factorization(m)
        for obs in m["factorization"]["observations"]+m["factorization"]["audit"]:
            self.assertEqual(evaluate_witness(r["instrument"],obs["x"]),obs["y"])
    def test_equivalent_functions_deduplicated(self):
        m=lab();r=investigate_factorization(m)
        self.assertGreater(r["work"]["matched_encodings"],r["fit_count"])
    def test_audit_not_fit(self):
        m=lab();r=investigate_factorization(m);m["factorization"]["audit"][0]["y"]^=1
        z=investigate_factorization(m)
        self.assertEqual(r["work"],z["work"]);self.assertEqual(r["fit_count"],z["fit_count"])
        self.assertFalse(z["audit_pass"]);self.assertIsNone(z["instrument"])
        self.assertTrue(all(p["audited"] is None for p in z["predictions"]))
    def test_no_audit_no_admission(self):
        m=lab();m["factorization"]["audit"]=[]
        r=investigate_factorization(m)
        self.assertFalse(r["audit_pass"]);self.assertIsNone(r["instrument"])
    def test_truncated_search_fail_closed(self):
        fits,work,truncated=infer(6,{(0,)*6:0,(1,)*6:1},max_fits=1)
        self.assertTrue(truncated);self.assertEqual(fits,{})
    def test_query_labels_rejected(self):
        m=lab();m["factorization"]["queries"]=[{"x":[0]*6,"y":0}]
        with self.assertRaises(ValueError):investigate_factorization(m)
    def test_nonbinary_rejected(self):
        m=lab();m["factorization"]["observations"][0]["x"][0]=True
        with self.assertRaises(ValueError):investigate_factorization(m)
    def test_duplicate_rejected(self):
        m=lab();m["factorization"]["observations"].append(m["factorization"]["observations"][0])
        with self.assertRaises(ValueError):investigate_factorization(m)
    def test_overlapping_audit_rejected(self):
        m=lab();m["factorization"]["audit"].append(m["factorization"]["observations"][0])
        with self.assertRaises(ValueError):investigate_factorization(m)
    def test_overlapping_query_rejected(self):
        m=lab();m["factorization"]["queries"].append(m["factorization"]["observations"][0]["x"])
        with self.assertRaises(ValueError):investigate_factorization(m)
    def test_invalid_channel_count(self):
        m=lab();m["factorization"]["channels"]=7
        with self.assertRaises(ValueError):investigate_factorization(m)
    def test_invalid_coverage_order(self):
        m=lab();m["factorization"]["coverage_order"]=4
        with self.assertRaises(ValueError):investigate_factorization(m)
    def test_model_immutable(self):
        m=lab();b=copy.deepcopy(m);self.assertEqual(investigate_factorization(m),investigate_factorization(m));self.assertEqual(m,b)
    def test_exact_small_domain_reference(self):
        # Independent exhaustive evaluator of every lifted 2-by-2 partition.
        n=4;xs=domain(n);obs={xs[0]:0,xs[3]:1,xs[8]:0,xs[15]:1}
        expected=set()
        for a,b in partitions(n):
            def ix(x,g):
                v=0
                for i in g:v=2*v+x[i]
                return v
            for l in range(1<<(1<<len(a))):
                for r in range(1<<(1<<len(b))):
                    for op in ("xor","and","or"):
                        def f(x):
                            u=l>>ix(x,a)&1;v=r>>ix(x,b)&1
                            return u^v if op=="xor" else u&v if op=="and" else u|v
                        if all(f(x)==y for x,y in obs.items()):expected.add(sum(f(x)<<i for i,x in enumerate(xs)))
        actual,_,truncated=infer(n,obs)
        self.assertFalse(truncated);self.assertEqual(set(actual),expected)
    def test_wrong_witness_rejected(self):
        with self.assertRaises(ValueError):evaluate_witness({"op":"eval","groups":[[0],[1]],"local_tables":[1,1]},[0,1])
    def test_coverage_projection_gap(self):
        xs=list(domain(6));random.Random(31415).shuffle(xs)
        unseen=[x for x in xs if x[0] and x[3]];known=[x for x in xs if x not in unseen]
        def f(x):return x[1+x[0]]^x[4+x[3]]
        m={"factorization":{"channels":6,"coverage_order":3,"observations":[{"x":list(x),"y":f(x)} for x in known[:32]],
             "audit":[{"x":list(x),"y":f(x)} for x in known[32:]],"queries":[list(x) for x in unseen],"eligible":[list(x) for x in unseen]}}
        r=investigate_factorization(m)
        self.assertTrue(all(x["coverage_audited"] is None for x in r["predictions"]))
        self.assertTrue(all([0,3] in x["missing_projections"] for x in r["predictions"]))
        self.assertIsNotNone(r["coverage_probe"])
    def test_inquiry_uses_unlabelled_pool(self):
        m={"factorization":{"channels":3,"observations":[{"x":[0,0,0],"y":0},{"x":[1,1,1],"y":1}],
             "queries":[[1,0,1]],"eligible":[[1,0,0],[0,1,1]]}}
        r=investigate_factorization(m);self.assertIn(r["next_inquiry"]["x"],m["factorization"]["eligible"])
    def test_chat_lab_and_predict(self):
        ans,m=converse("factorization lab",None,{})
        self.assertIn("1 distinct fitting",ans)
        x=m["factorization"]["queries"][0]
        ans,new=converse("factorization predict: "+json.dumps(x),m,{})
        self.assertEqual(new,m);self.assertIn("Coverage-gated",ans)
    def test_chat_training_sealed_after_audit(self):
        m=lab();x=m["factorization"]["queries"][0]
        with self.assertRaisesRegex(ValueError,"Training is sealed"):
            converse("factorization observe: "+json.dumps({"x":x,"y":0}),m,{})
    def test_sqlite_reopens(self):
        with tempfile.TemporaryDirectory() as d:
            db=Path(d)/"db";s=Store(db);sid=s.create();s.message(sid,"factorization lab")
            self.assertIn("factorization",Store(db).read(sid)["model"])
    def test_http(self):
        with tempfile.TemporaryDirectory() as d,make_server(0,Path(d)/"db") as server:
            th=threading.Thread(target=server.serve_forever,daemon=True);th.start()
            base=f"http://127.0.0.1:{server.server_port}"
            def req(path,body=None):
                with urlopen(Request(base+path,data=json.dumps(body).encode() if body is not None else None,headers={"Content-Type":"application/json"}),timeout=10) as r:return r.read()
            try:
                self.assertIn(b"Infer hidden Boolean relationships",req("/"))
                sid=json.loads(req("/api/session",{}))["session"]
                m=json.loads(req("/api/chat",{"session":sid,"message":"factorization lab"}))["model"]
                self.assertIn("factorization",m)
                with self.assertRaises(HTTPError) as e:req("/api/chat",{"session":sid,"message":"factorization predict: [1]"})
                self.assertEqual(e.exception.code,400)
            finally:server.shutdown();th.join(timeout=5)

if __name__=="__main__":unittest.main()
