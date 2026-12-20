import unittest,copy,json,tempfile,threading
from pathlib import Path
from urllib.request import Request,urlopen
from urllib.error import HTTPError
from vincent.world import World,CorroboratedWorld,Relation,query,receipt,state,lab,investigate_world,add_receipt
from vincent.history import infer,investigate_history,simulate,lab as history_lab,add_trace
from vincent.dialogue import converse
from vincent.server import Store,make_server

def sample(i,a,b,kind="copy",token="zz"):
    s={"a":{"x":a,"y":i},"b":{"x":b,"y":i+5},"c":{"x":i-20,"y":40+i}}
    o=copy.deepcopy(s)
    if kind=="copy":o["b"]["x"]=a
    elif kind=="diff":o["b"]["x"]=a-b
    elif kind=="swap":o["a"]["y"],o["b"]["y"]=o["b"]["y"],o["a"]["y"]
    elif kind=="inc":o["b"]["x"]=b+1
    elif kind=="bad":o["b"]["x"]=9999
    return {"state":s,"action":["a",token,"b"],"observed":o}

def q(r):return {k:r[k] for k in ("state","action")}
def train(kind="copy",token="zz"):
    data=[(3,9),(-5,2),(7,-3),(12,4),(-3,-5),(5,10),(-11,2),(22,5),(2,-3)]
    return [sample(i,a,b,kind,token) for i,(a,b) in enumerate(data)]

class WorldTests(unittest.TestCase):
    def test_opaque_world_lab(self):
        r=investigate_world(lab());self.assertEqual(r["learner"]["actions"]["nex"]["status"],"fitted")
        self.assertEqual(r["predictions"][0]["preferred"],{"u":{"x":5,"y":3},"v":{"x":5,"y":8}})
    def test_validation(self):
        for bad in ({},{"a":{"x":1},"b":{"y":2}},{"a":{"x":True},"b":{"x":2}},{"a":{"x":1000001},"b":{"x":2}}):
            with self.assertRaises(ValueError):state(bad)
    def test_distinct_actor_target(self):
        r=sample(1,3,2);r["action"]=["a","zz","a"]
        with self.assertRaises(ValueError):query(q(r))
    def test_receipt_inventory(self):
        r=sample(1,3,2);r["observed"].pop("c")
        with self.assertRaises(ValueError):receipt(r)
    def test_no_label_across_query_boundary(self):
        with self.assertRaises(ValueError):query(sample(1,3,2))
    def test_predict_gate(self):
        w=World(train()[:2]);self.assertIsNone(w.predict(q(sample(20,5,6)),"preferred"))
        w.observe(train()[2]);self.assertEqual(w.predict(q(sample(20,5,6)),"preferred"),sample(20,5,6)["observed"])
    def test_duplicate_not_corroboration(self):
        w=World();r=train()[0]
        for i in range(5):w.observe(r)
        self.assertEqual(len(w.events),1);self.assertIsNone(w.predict(q(r),"preferred"))
    def test_copy_relabel_entities(self):
        w=World(train());r=sample(20,5,-9)
        out={k+"7":v for k,v in r["state"].items()};qr={"state":out,"action":["a7","zz","b7"]}
        self.assertEqual(w.predict(qr,"preferred"),{k+"7":v for k,v in r["observed"].items()})
    def test_simultaneous_swap(self):
        # y values with variable relationship (constant +5 would permit shortcut).
        rows=train("swap")
        for i,r in enumerate(rows):
            r["state"]["b"]["y"]=i*i-11;r["observed"]["a"]["y"]=i*i-11;r["observed"]["b"]["y"]=i
        w=World(rows);r=sample(20,9,5,"swap")
        self.assertEqual(w.predict(q(r),"preferred"),r["observed"])
    def test_outside_contract(self):
        r=sample(1,3,2);r["observed"]["c"]["x"]=99
        m=Relation([r]);self.assertEqual(m.status,"outside_contract")
    def test_pool_mixed_actions_rejected(self):
        w=World(train())
        with self.assertRaises(ValueError):w.inquiry([q(sample(10,3,2)),q(sample(11,3,2,token="yy"))])
    def test_inquiry_no_label_and_valid_index(self):
        w=World(train()[:3]);pool=[q(sample(21,9,-2)),q(sample(22,-6,25))]
        self.assertIn(w.inquiry(pool)["index"],(0,1))
    def test_unknown_token(self):
        w=World(train());self.assertIsNone(w.predict(q(sample(20,1,2,token="unknown"))))
    def test_schema_change_rejected(self):
        w=World(train());r=sample(21,1,2)
        for s in (r["state"],r["observed"]):
            for v in s.values():v["z"]=3
        with self.assertRaises(ValueError):w.observe(r)
    def test_same_token_change_and_gating(self):
        w=World(train()+train("inc","other"));r=sample(20,10,7,"diff")
        compare=q(sample(21,4,6,"inc","other"));unaffected=w.predict(compare,"preferred")
        event=w.observe(r);self.assertTrue(event["suspected_change"]);self.assertEqual(event["epoch"],1)
        self.assertIsNone(w.predict(q(r),"preferred"));self.assertEqual(w.predict(compare,"preferred"),unaffected)
        for z in [sample(22,-5,6,"diff"),sample(23,13,-2,"diff"),sample(24,7,2,"diff"),sample(25,-2,-4,"diff")]:w.observe(z)
        v=sample(30,55,23,"diff");self.assertEqual(w.predict(q(v),"preferred"),v["observed"])
        self.assertEqual(len(w.history["zz"][0]),9)
    def test_history_replays_deterministically(self):
        w=World(train())
        for r in [sample(20,10,7,"diff"),sample(22,-5,6,"diff"),sample(23,13,-2,"diff")]:w.observe(r)
        replay=World(w.events);self.assertEqual(w.summary(),replay.summary())
    def test_false_receipt_failure_retained(self):
        w=World(train());w.observe(sample(20,10,7,"bad"))
        for i,r in enumerate(train(),30):
            w.observe(sample(i,r["state"]["a"]["x"],r["state"]["b"]["x"]))
        self.assertIsNone(w.predict(q(sample(100,4,6)),"preferred"))
    def test_plan_replay_condition(self):
        w=World(train());r=sample(20,10,7)
        p=w.plan(r["state"],{"b":{"x":10}},"preferred")
        self.assertEqual(p["status"],"conditional_plan");self.assertEqual(p["actions"],[["a","zz","b"]])
        self.assertEqual(p["final"]["b"]["x"],10)
    def test_plan_limit(self):
        w=World(train());s=sample(20,10,7)["state"]
        p=w.plan(s,{"b":{"x":999}},"preferred",3,1);self.assertEqual(p["status"],"limit")
    def test_bad_policy(self):
        w=World(train())
        with self.assertRaises(ValueError):w.predict(q(sample(20,1,2)),"guess")
    def test_world_envelope_immutability(self):
        m=lab();before=copy.deepcopy(m);investigate_world(m)
        self.assertEqual(m,before);n=add_receipt(m,m["world"]["receipts"][0]);self.assertEqual(m,before);self.assertNotEqual(n,m)

class CorroborationTests(unittest.TestCase):
    def test_single_bad_restores_after_distinct_good(self):
        w=CorroboratedWorld(train());r=sample(20,10,7,"bad")
        self.assertTrue(w.observe(r)["suspected_change"])
        self.assertIsNone(w.predict(q(sample(21,4,6)),"preferred"))
        good=sample(21,5,-3)
        w.observe(good);w.observe(good);self.assertIn("zz",w.pending)
        w.observe(sample(22,-5,6));e=w.observe(sample(23,13,-2))
        self.assertEqual(e["decision"],"restore_old_after_isolated_conflict")
        v=sample(30,55,23);self.assertEqual(w.predict(q(v),"preferred"),v["observed"])
        self.assertEqual(len(w.events),13);self.assertEqual(w.summary()["corroboration"]["decisions"][0]["source_truth_verified"],False)
    def test_true_shift_commits_with_two_conflicts(self):
        w=CorroboratedWorld(train());w.observe(sample(20,10,7,"diff"))
        w.observe(sample(22,-5,6,"diff"));e=w.observe(sample(23,13,-2,"diff"))
        self.assertEqual(e["decision"],"adopt_corroborated_new_epoch");self.assertEqual(e["epoch"],1)
        self.assertEqual(w.events[-1]["observed"]["b"]["x"],15)
    def test_other_token_survives_quarantine(self):
        w=CorroboratedWorld(train()+train("inc","other"));v=sample(21,5,7,"inc","other")
        baseline=w.predict(q(v),"preferred");w.observe(sample(20,10,7,"bad"))
        self.assertEqual(w.predict(q(v),"preferred"),baseline)
    def test_same_input_conflict_stays_pending(self):
        w=CorroboratedWorld(train());bad=sample(20,10,7,"bad");w.observe(bad)
        w.observe(sample(20,10,7));w.observe(sample(21,5,-3));w.observe(sample(22,-5,6));w.observe(sample(23,13,-2))
        self.assertIn("zz",w.pending);self.assertIsNone(w.predict(q(bad),"preferred"))

class HistoryTests(unittest.TestCase):
    def test_reconstruct_two_states(self):
        r=investigate_history(history_lab());self.assertEqual(r["states"],2)
        self.assertEqual(r["predictions"][0]["prediction"],[0,0,0,1])
        self.assertIsNone(r["stateless"][0]["prediction"])
    def test_unknown_action(self):
        m=history_lab();m["history"]["queries"]=[["unknown"]]
        self.assertIsNone(investigate_history(m)["predictions"][0]["prediction"])
    def test_repeat_trace_conflict(self):
        r=infer([{"actions":["a"],"outputs":[0]},{"actions":["a"],"outputs":[1]}])
        self.assertEqual(r["status"],"conflicting_reset_traces")
    def test_state_bound(self):
        r=infer([{"actions":["a"]*5,"outputs":[0,1,2,3,4]}],4)
        self.assertEqual(r["status"],"no_fit_within_state_limit")
    def test_search_cap(self):
        r=infer([{"actions":["a","a"],"outputs":[0,1]}],4,1)
        self.assertEqual(r["status"],"search_limit");self.assertEqual(r["models"],[])
    def test_partial_transition_never_invented(self):
        self.assertIsNone(simulate(((0,"x",1,2),),["x","x"]))
    def test_trace_validation(self):
        for bad in ({"actions":[],"outputs":[]},{"actions":["a"],"outputs":[]},{"actions":["a"],"outputs":[True]}):
            with self.assertRaises(ValueError):infer([bad])
    def test_audit_partial_prefix_contradiction(self):
        m=history_lab();m["history"]["audit"]=[{"actions":["r","unknown"],"outputs":[7,0]}]
        r=investigate_history(m);self.assertTrue(r["audit"]["withdrawn"]);self.assertIsNone(r["predictions"][0]["prediction"])
    def test_audit_overlap(self):
        m=history_lab();m["history"]["audit"]=[m["history"]["traces"][0]]
        with self.assertRaises(ValueError):investigate_history(m)
    def test_audit_seals(self):
        m=history_lab();n=add_trace(m,{"actions":["r","unknown"],"outputs":[0,0]},True)
        with self.assertRaises(ValueError):add_trace(n,{"actions":["r"],"outputs":[0]})
    def test_unknown_candidate_budget_validation(self):
        with self.assertRaises(ValueError):infer([],0)

class InterfaceTests(unittest.TestCase):
    def test_native_world_and_history_chat(self):
        ctx={};a,m=converse("world lab",None,ctx);self.assertIn("Unfamiliar-world learning",a)
        a,n=converse("world predict: "+json.dumps(m["world"]["queries"][0]),m,ctx);self.assertEqual(n,m);self.assertIn("preferred proposal",a)
        a,m=converse("history lab",m,ctx);self.assertIn("Hidden-history reconstruction",a)
        a,n=converse('history predict: ["t","r"]',m,ctx);self.assertEqual(n,m);self.assertIn("[0, 1]",a)
    def test_world_store_persistence(self):
        with tempfile.TemporaryDirectory() as d:
            s=Store(Path(d)/"db");sid=s.create();s.message(sid,"new world");s.message(sid,"world observe: "+json.dumps(train()[0]))
            self.assertEqual(Store(Path(d)/"db").read(sid)["model"]["world"]["receipts"],[train()[0]])
    def test_native_live_http(self):
        with tempfile.TemporaryDirectory() as d,make_server(0,Path(d)/"db") as server:
            th=threading.Thread(target=server.serve_forever,daemon=True);th.start();base=f"http://127.0.0.1:{server.server_port}"
            def req(path,body=None):
                with urlopen(Request(base+path,data=json.dumps(body).encode() if body is not None else None,headers={"Content-Type":"application/json"}),timeout=15) as r:return r.read()
            try:
                self.assertIn(b"Learn an unfamiliar world",req("/"));sid=json.loads(req("/api/session",{}))["session"]
                def ask(x):return json.loads(req("/api/chat",{"session":sid,"message":x}))
                self.assertIn("world",ask("world lab")["model"])
                self.assertIn("history",ask("history lab")["model"])
                with self.assertRaises(HTTPError) as e:ask('history predict: []')
                self.assertEqual(e.exception.code,400)
            finally:server.shutdown();th.join(timeout=5)
