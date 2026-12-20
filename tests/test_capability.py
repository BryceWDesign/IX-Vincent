import copy
import json
from pathlib import Path
import tempfile
from collections import Counter
import threading
import unittest
from urllib.request import Request, urlopen
from urllib.error import HTTPError
from vincent.capability import (CapabilityLibrary, PRIMITIVES, execute, fit_programs,
    investigate_capability, lab, parse_stage, primitive, receipts, vector)
from vincent.dialogue import converse
from vincent.server import Store, make_server
from research.capability_benchmark import oracle


class PrimitiveTests(unittest.TestCase):
    def test_independent_oracle(self):
        for op in PRIMITIVES:
            for x in ((-3,2,0,4), (4,), (-5,-4,-3), (4,2,1,0)):
                self.assertEqual(list(primitive(op,x)),oracle([op],x))

    def test_composed_work(self):
        w=Counter()
        self.assertEqual(execute(("prefix","add1"),(2,-3,5),w,"fit"),(3,0,5))
        self.assertEqual(w,{"fit_executions":1,"fit_primitive_steps":2,"fit_vector_elements":6})

    def test_overflow_safe(self):
        w=Counter()
        self.assertIsNone(execute(("double","neg"),(1_000_000,),w,"test"))
        self.assertEqual(w["test_primitive_steps"],1)

    def test_unknown_primitive(self):
        with self.assertRaises(ValueError):primitive("eval",(1,))

    def test_boolean_rejected(self):
        with self.assertRaises(ValueError):vector([True])

    def test_integer_bound(self):
        with self.assertRaises(ValueError):vector([1_000_001])

    def test_length_bound(self):
        for bad in ([],[1]*17,"1"):
            with self.assertRaises(ValueError):vector(bad)

    def test_duplicate_receipts(self):
        with self.assertRaises(ValueError):receipts([{"input":[1],"output":[1]}]*2)

    def test_invalid_output_length(self):
        with self.assertRaises(ValueError):receipts([{"input":[1],"output":[1,2]}])

    def test_hidden_labels_rejected(self):
        s=copy.deepcopy(lab()["capability_formation"]["events"][0]);s["queries"]=[{"input":[2],"output":[5]}]
        with self.assertRaises(ValueError):parse_stage(s)

    def test_audit_overlap(self):
        s=copy.deepcopy(lab()["capability_formation"]["events"][0]);s["audit"]=[s["train"][0]]
        with self.assertRaises(ValueError):parse_stage(s)

    def test_query_overlap(self):
        s=copy.deepcopy(lab()["capability_formation"]["events"][0]);s["queries"]=[s["train"][0]["input"]]
        with self.assertRaises(ValueError):parse_stage(s)

    def test_empty_gate(self):
        s=copy.deepcopy(lab()["capability_formation"]["events"][0]);s["audit"]=[]
        with self.assertRaises(ValueError):parse_stage(s)

    def test_caps(self):
        tr=[((1,2),(1,2))]
        for options in ({"depth":9},{"budget":30001},{"expanded_limit":17}):
            with self.assertRaises(ValueError):fit_programs(tr,[],**options)


class FormationTests(unittest.TestCase):
    def setUp(self):
        self.stages=lab()["capability_formation"]["events"]
        self.lib=CapabilityLibrary()

    def test_initial_reconstructs(self):
        a=self.lib.learn(self.stages[0])
        self.assertEqual(a["issued"]["expanded"],["prefix","add1"])
        self.assertEqual(a["issued"]["generation"],1)

    def test_composes_first_generation(self):
        a=self.lib.learn(self.stages[0]);b=self.lib.learn(self.stages[1])
        self.assertEqual(b["issued"]["parents"],[a["issued"]["id"]])
        self.assertEqual(b["issued"]["generation"],2)
        self.assertEqual(b["issued"]["tokens"],[a["issued"]["id"]]*2)

    def test_third_generation(self):
        a,b,c=[self.lib.learn(s) for s in self.stages]
        self.assertEqual(c["issued"]["generation"],3)
        self.assertEqual(c["issued"]["parents"],[b["issued"]["id"]])
        self.assertEqual(c["predictions"],[{"full":(10,32,75),"preferred":(10,32,75)}])

    def test_fresh_cannot_resolve(self):
        for s in self.stages[1:]:
            r=self.lib.learn(s,promote=False)
            self.assertIsNone(r["predictions"][0]["full"])

    def test_frozen_first_cannot_resolve_third(self):
        a=self.lib.learn(self.stages[0]);self.lib.learn(self.stages[1])
        r=self.lib.learn(self.stages[2],allowed={a["issued"]["id"]},promote=False)
        self.assertIsNone(r["predictions"][0]["preferred"])

    def test_deeper_fresh_can_resolve_second(self):
        r=self.lib.learn(self.stages[1],depth=4,promote=False)
        self.assertEqual(r["predictions"][0]["preferred"],(8,13,20))
        self.assertEqual(r["work"]["encodings_considered"],11110)

    def test_budget_withholds(self):
        r=self.lib.learn(self.stages[0],budget=1)
        self.assertTrue(r["search_truncated"])
        self.assertIsNone(r["issued"])
        self.assertIsNone(r["predictions"][0]["preferred"])

    def test_full_and_preferred_audit(self):
        s=copy.deepcopy(self.stages[0]);s["audit"][0]["output"][0]+=100
        r=self.lib.learn(s)
        self.assertFalse(r["preferred_audit_pass"])
        self.assertIsNone(r["issued"]);self.assertIsNone(r["predictions"][0]["full"])

    def test_audit_does_not_refit(self):
        s=copy.deepcopy(self.stages[0]);a=self.lib.learn(s,promote=False)
        s["audit"][0]["output"][0]+=100
        b=self.lib.learn(s,promote=False)
        self.assertEqual(a["fit_count"],b["fit_count"])
        self.assertEqual(a["witnesses"],b["witnesses"])

    def test_query_independent_promotion(self):
        s=copy.deepcopy(self.stages[0]);a=self.lib.learn(s)
        s["queries"]=[[9,8,7]]
        b=CapabilityLibrary().learn(s)
        self.assertEqual(a["issued"],b["issued"])

    def test_primitive_not_promoted(self):
        s=copy.deepcopy(self.stages[0])
        for r in s["train"]+s["audit"]:r["output"]=[x+1 for x in r["input"]]
        r=self.lib.learn(s)
        self.assertEqual(r["status"],"primitive_not_promoted")
        self.assertEqual(self.lib.snapshot(),[])

    def test_repeated_expansion_not_promoted(self):
        self.lib.learn(self.stages[0]);r=self.lib.learn(self.stages[0])
        self.assertEqual(r["status"],"already_available")
        self.assertEqual(len(self.lib.snapshot()),1)

    def test_no_promotion(self):
        r=self.lib.learn(self.stages[0],promote=False)
        self.assertEqual(r["status"],"audited")
        self.assertEqual(self.lib.snapshot(),[])

    def test_model_immutable_and_deterministic(self):
        m=lab();before=copy.deepcopy(m)
        self.assertEqual(investigate_capability(m),investigate_capability(m))
        self.assertEqual(m,before)

    def test_parent_challenge_revokes_closure(self):
        a,b,c=[self.lib.learn(s)["issued"] for s in self.stages]
        r=self.lib.challenge({"capability":a["id"],"receipt":{"input":[2,3],"output":[3,99]}})
        self.assertEqual(set(r["revoked"]),{a["id"],b["id"],c["id"]})
        self.assertFalse(self.lib.active)
        self.assertIsNone(self.lib.learn(self.stages[2],promote=False)["predictions"][0]["full"])

    def test_matching_challenge_preserves_library(self):
        a=self.lib.learn(self.stages[0])["issued"]
        r=self.lib.challenge({"capability":a["id"],"receipt":{"input":[2,3],"output":[3,6]}})
        self.assertEqual(r["revoked"],[])
        self.assertEqual(len(self.lib.active),1)

    def test_child_challenge_does_not_revoke_parent(self):
        a,b,c=[self.lib.learn(s)["issued"] for s in self.stages]
        r=self.lib.challenge({"capability":b["id"],"receipt":{"input":[2,3],"output":[99,99]}})
        self.assertEqual(set(r["revoked"]),{b["id"],c["id"]})
        self.assertEqual([x.id for x in self.lib.active],[a["id"]])

    def test_apply_active(self):
        a=self.lib.learn(self.stages[0])["issued"]
        r=self.lib.apply({"capability":a["id"],"input":[4,-3,2]})
        self.assertEqual(r["prediction"],(5,2,4))
        self.assertEqual(r["work"]["apply_primitive_steps"],2)

    def test_apply_revoked_rejected(self):
        a=self.lib.learn(self.stages[0])["issued"]
        self.lib.challenge({"capability":a["id"],"receipt":{"input":[2,3],"output":[3,99]}})
        with self.assertRaises(ValueError):self.lib.apply({"capability":a["id"],"input":[1]})

    def test_invalid_id(self):
        with self.assertRaises(ValueError):self.lib.challenge({"capability":[],"receipt":{"input":[1],"output":[2]}})
        with self.assertRaises(ValueError):self.lib.apply({"capability":"unknown","input":[1]})

    def test_injection_envelope_rejected(self):
        m=lab();m["capability_formation"]["events"][0]["program"]=["eval"]
        with self.assertRaises(ValueError):investigate_capability(m)

    def test_event_limit(self):
        with self.assertRaises(ValueError):investigate_capability({"capability_formation":{"events":[self.stages[0]]*17}})

    def test_replay_challenge_and_apply(self):
        m=lab();r=investigate_capability(m);cid=r["library"][0]["id"]
        m["capability_formation"]["events"].append({"apply":{"capability":cid,"input":[4,-3,2]}})
        self.assertEqual(investigate_capability(m)["events"][-1]["prediction"],(5,2,4))
        m["capability_formation"]["events"].append({"challenge":{"capability":cid,"receipt":{"input":[2,3],"output":[3,99]}}})
        self.assertTrue(all(not x["active"] for x in investigate_capability(m)["library"]))


class InterfaceTests(unittest.TestCase):
    def test_conversation(self):
        a,m=converse("capability lab",None,{})
        self.assertIn("generation 3",a)
        cid=investigate_capability(m)["library"][0]["id"]
        a,n=converse("capability apply: "+json.dumps({"capability":cid,"input":[4,-3,2]}),m,{})
        self.assertIn("[5, 2, 4]",a);self.assertEqual(n,m)

    def test_new_library_and_stage(self):
        a,m=converse("new capability library",None,{})
        self.assertEqual(m,{"capability_formation":{"events":[]}})
        a,m=converse("capability stage: "+json.dumps(lab()["capability_formation"]["events"][0]),m,{})
        self.assertIn("generation 1",a)

    def test_sqlite_persistence(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/"db";store=Store(path);sid=store.create()
            store.message(sid,"capability lab");m=store.read(sid)["model"]
            cid=investigate_capability(m)["library"][0]["id"]
            store.message(sid,"capability challenge: "+json.dumps({"capability":cid,"receipt":{"input":[2,3],"output":[3,99]}}))
            m=Store(path).read(sid)["model"]
            self.assertTrue(all(not c["active"] for c in investigate_capability(m)["library"]))

    def test_http_chat_and_bad_input(self):
        with tempfile.TemporaryDirectory() as d,make_server(0,Path(d)/"db") as server:
            th=threading.Thread(target=server.serve_forever,daemon=True);th.start()
            base=f"http://127.0.0.1:{server.server_port}"
            def req(path,body=None):
                with urlopen(Request(base+path,data=json.dumps(body).encode() if body is not None else None,headers={"Content-Type":"application/json"}),timeout=15) as r:return r.read()
            try:
                self.assertIn(b"Form reusable capabilities",req("/"))
                sid=json.loads(req("/api/session",{}))["session"]
                def ask(x):return json.loads(req("/api/chat",{"session":sid,"message":x}))
                m=ask("capability lab")["model"];cid=investigate_capability(m)["library"][0]["id"]
                r=ask("capability apply: "+json.dumps({"capability":cid,"input":[4,-3,2]}))
                self.assertEqual(r["model"],m)
                with self.assertRaises(HTTPError) as e:ask('capability apply: {"capability":"nope","input":[1]}')
                self.assertEqual(e.exception.code,400)
            finally:server.shutdown();th.join(timeout=5)


if __name__=="__main__":
    unittest.main()
