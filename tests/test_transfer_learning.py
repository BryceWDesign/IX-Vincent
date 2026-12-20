import copy,json,tempfile,threading,unittest
from collections import Counter
from pathlib import Path
from urllib.request import Request,urlopen
from urllib.error import HTTPError
from vincent.transfer_learning import (project,grammar,raw_eval,cost,Instrument,run_target,bound_prior,lab,investigate_transfer_learning,challenge_probe)
from vincent.history_transfer import HistoryInstrument,run_history_target,investigate_history_transfer,lab as history_lab
from vincent.dialogue import converse
from vincent.server import Store,make_server

class ProjectionTests(unittest.TestCase):
    def test_scalar_and_nested_record(self):
        d=project([[2,3,3],4,-5])
        self.assertEqual(d["field:0:sum"],8);self.assertEqual(d["field:0:distinct"],2)
        self.assertEqual(d["field:0:length"],3);self.assertEqual(d["field:2"],-5)
    def test_text_length(self):
        d=project([["red","blue","red"],4])
        self.assertEqual(d,{"field:0:distinct":2,"field:0:length":3,"field:1":4})
    def test_grid(self):
        d=project({"kind":"grid","cells":[[0,2,3],[4,0,1]],"offset":5})
        self.assertEqual((d["grid:height"],d["grid:width"],d["grid:sum"],d["grid:occupied"],d["grid:distinct"]),(2,3,10,4,5))
    def test_graph_components(self):
        d=project({"kind":"graph","weights":[3,2,1,4],"edges":[[0,1],[1,2]],"offset":2})
        self.assertEqual((d["graph:nodes"],d["graph:edges"],d["graph:components"],d["graph:max_degree"]),(4,2,2,2))
    def test_events(self):
        d=project({"kind":"events","events":[{"time":8,"value":2,"category":"a"},{"time":2,"value":7,"category":"a"},{"time":5,"value":1,"category":"b"}],"offset":3})
        self.assertEqual((d["events:count"],d["events:sum"],d["events:span"],d["events:distinct"]),(3,10,6,2))
    def test_rejects_ragged_grid(self):
        with self.assertRaises(ValueError):project({"kind":"grid","cells":[[1],[2,3]],"offset":0})
    def test_graph_rejects_invalid_edges(self):
        for e in ([[0,0]],[[0,2]],[[0,1],[1,0]]):
            with self.assertRaises(ValueError):project({"kind":"graph","weights":[1,2],"edges":e,"offset":0})
    def test_rejects_invalid_feature(self):
        for x in ([True],[],[1.2],[{}],{"kind":"unknown"},["text"],[10**11]):
            with self.assertRaises(ValueError):project(x)
    def test_feature_cap(self):
        with self.assertRaises(ValueError):project([[1,2],[3,4],[5,6]])

class ProgramTests(unittest.TestCase):
    def test_depth_and_unique_programs(self):
        bank=grammar(3,2)
        self.assertEqual(len(bank),len(set(bank)));self.assertTrue(all(cost(e)<=2 for e in bank))
    def test_floor_signed(self):
        self.assertEqual(raw_eval(("floor",("v",0),("v",1)),(-5,2)),-3)
    def test_division_undefined(self):
        self.assertIsNone(raw_eval(("floor",("v",0),("v",1)),(5,0)))
        self.assertIsNone(raw_eval(("mod",("v",0),("v",1)),(5,0)))
    def test_overflow_withholds(self):
        self.assertIsNone(raw_eval(("mul",("v",0),("v",1)),(10**9,10**9)))
    def test_source_instrument_from_labels(self):
        src=Instrument(lab()["knowledge_transfer"]["source"])
        self.assertEqual(len(src.programs),1)
        self.assertEqual(src.forecast([[13,-6,2]])["predictions"],[{"full":3,"preferred":3}])
    def test_source_conflict(self):
        src=Instrument([{"input":[1,2,3],"output":2},{"input":[1,2,3],"output":3}])
        self.assertEqual(src.programs,())
    def test_same_alias_preserved(self):
        # A repeated source variable stays one bound role, not two independently permuted roles.
        e=("sub",("v",0),("v",0))
        out=bound_prior([e],3,Counter())
        self.assertEqual(len(out),3)
        self.assertTrue(all(r[1]==r[2] for r in out))
    def test_undefined_source_prediction(self):
        src=Instrument(lab()["knowledge_transfer"]["source"])
        self.assertIsNone(src.forecast([[1,2,0]])["predictions"][0]["full"])
    def test_schema_change_rejected(self):
        with self.assertRaises(ValueError):Instrument([{"input":[1,2],"output":0},{"input":[1,2,3],"output":0}])
    def test_labels_cannot_enter_query(self):
        src=Instrument(lab()["knowledge_transfer"]["source"])
        with self.assertRaises(ValueError):run_target(src,[],[{"input":[1,2,3],"output":1}])
    def test_knowledge_transfer_lab(self):
        r=investigate_transfer_learning(lab())
        self.assertEqual(r["transfer"]["predictions"],[{"full":3,"preferred":3},{"full":7,"preferred":7}])
        self.assertFalse(r["transfer"]["adapted"])
    def test_cross_structure_projection_transfer(self):
        src=Instrument(lab()["knowledge_transfer"]["source"])
        # (height + cell sum) // offset, evidence disambiguates role binding.
        data=[]
        for h,w,x,o in [(2,3,2,3),(3,2,4,5),(1,5,3,2),(4,3,1,7),(3,4,5,4),(2,5,6,3),(5,2,3,4)]:
            cells=[[x]*w for _ in range(h)];g={"kind":"grid","cells":cells,"offset":o}
            data.append({"input":g,"output":(h+h*w*x)//o})
        g={"kind":"grid","cells":[[4,3],[5,1],[2,4]],"offset":4}
        r=run_target(src,data,[g]);self.assertEqual(r["predictions"][0]["full"],(3+19)//4)
    def test_incompatible_schema_exact(self):
        src=Instrument(lab()["knowledge_transfer"]["source"])
        r=run_target(src,[],[{"kind":"grid","cells":[[1,2]],"offset":3}],"exact")
        self.assertEqual(r["active_count"],0);self.assertIsNone(r["predictions"][0]["full"])
    def test_fallback_relearn_unrelated(self):
        src=Instrument(lab()["knowledge_transfer"]["source"])
        pairs=[(2,5,3),(6,9,5),(4,2,7),(12,-3,7),(-5,-3,11),(3,2,4)]
        r=run_target(src,[{"input":list(v),"output":v[0]*v[1]-v[2]} for v in pairs],[[3,4,2]],fallback=True)
        self.assertTrue(r["adapted"]);self.assertEqual(r["predictions"][0]["full"],10)
        self.assertGreater(r["work"]["fallback_fit_evaluations"],0)
    def test_composition(self):
        src=Instrument(lab()["knowledge_transfer"]["source"])
        vs=[(2,9,3,7),(-5,3,4,2),(16,5,7,13),(8,1,3,5),(17,-2,7,4),(6,4,2,-3)]
        t=[{"input":list(v),"output":(v[0]+v[1])//v[2]+v[3]} for v in vs]
        p=run_target(src,t,[[6,7,4,3]],compose=True)
        self.assertEqual(p["predictions"][0]["full"],6)
        self.assertGreater(p["work"]["compositions"],0)
    def test_probe_no_labels(self):
        m=lab()["knowledge_transfer"];src=Instrument(m["source"])
        o=challenge_probe(src,[{"input":[3,4,2],"output":3}],[[4,3,2],[-6,3,2]])
        self.assertEqual(o["index"],1);self.assertGreater(o["new_sign_features"],0)
        with self.assertRaises(ValueError):challenge_probe(src,m["target"],[{"input":[1,2,3],"output":1}])
    def test_probe_skips_observed_input(self):
        m=lab()["knowledge_transfer"];src=Instrument(m["source"])
        self.assertIsNone(challenge_probe(src,m["target"],[r["input"] for r in m["target"]]))
    def test_model_immutable(self):
        m=lab();before=copy.deepcopy(m);investigate_transfer_learning(m);self.assertEqual(m,before)
    def test_limit_invalid_depth(self):
        with self.assertRaises(ValueError):grammar(3,4)
    def test_full_prior_not_certificate(self):
        # Source and two positive target receipts agree; hidden target law differs only for negatives.
        src=Instrument(lab()["knowledge_transfer"]["source"])
        r=run_target(src,[{"input":[12,5,3],"output":5},{"input":[5,2,4],"output":1}], [[-6,3,2]])
        self.assertEqual(r["predictions"][0]["full"],-2)
        self.assertNotEqual(r["predictions"][0]["full"],(-6*3)-2)
    def test_node_count_accounting(self):
        r=run_target(Instrument(lab()["knowledge_transfer"]["source"]),lab()["knowledge_transfer"]["target"],[[5,7,11]])
        self.assertGreaterEqual(r["work"]["target_fit_node_evaluations"],r["work"]["target_fit_evaluations"])

class HistoryTransferTests(unittest.TestCase):
    def test_recode_action_and_response(self):
        r=investigate_history_transfer(history_lab())
        self.assertEqual(r["source"]["states"],2)
        self.assertEqual(r["transfer"]["predictions"],[[11,11,11,19],[11,11]])
    def test_exact_binding_fails_renamed_actions(self):
        m=history_lab()["history_transfer"];src=HistoryInstrument(m["source"])
        r=run_history_target(src,m["target"],m["queries"],"exact")
        self.assertEqual(r["status"],"alphabet_mismatch");self.assertEqual(r["predictions"],[None,None])
    def test_novel_action_withholds(self):
        m=history_lab()["history_transfer"];src=HistoryInstrument(m["source"])
        r=run_history_target(src,m["target"],[["novel","g","f"]])
        self.assertEqual(r["predictions"],[None])
    def test_fallback_when_prior_inconsistent(self):
        m=history_lab()["history_transfer"];src=HistoryInstrument(m["source"])
        # Observed response depends on action in stateless target, not the source toggle.
        target=[{"actions":["g","f","g","f"],"outputs":[1,2,1,2]},{"actions":["f","g","f"],"outputs":[2,1,2]}]
        r=run_history_target(src,target,[["f","g","f"]],fallback=True)
        self.assertTrue(r["adapted"]);self.assertEqual(r["predictions"],[[2,1,2]])
    def test_unknown_response_recoding_withholds(self):
        m=history_lab()["history_transfer"];src=HistoryInstrument(m["source"])
        r=run_history_target(src,[{"actions":["g","g"],"outputs":[11,11]}],[["g","f"]])
        self.assertEqual(r["predictions"],[None])
    def test_conflicting_source(self):
        src=HistoryInstrument([{"actions":["x"],"outputs":[0]},{"actions":["x"],"outputs":[1]}])
        r=run_history_target(src,[{"actions":["a"],"outputs":[3]}],[["a"]],fallback=True)
        self.assertTrue(r["adapted"]);self.assertEqual(r["predictions"],[[3]])
    def test_query_labels_invalid(self):
        m=history_lab()["history_transfer"];src=HistoryInstrument(m["source"])
        with self.assertRaises(ValueError):run_history_target(src,m["target"],[{"actions":["g"],"outputs":[1]}])
    def test_bad_source_trace(self):
        with self.assertRaises(ValueError):HistoryInstrument([{"actions":["x"],"outputs":[]}])
    def test_no_source_mutation(self):
        m=history_lab();before=copy.deepcopy(m);investigate_history_transfer(m);self.assertEqual(m,before)

class InterfaceTests(unittest.TestCase):
    def test_native_knowledge_and_history_transfer_chat(self):
        ctx={};a,m=converse("knowledge transfer lab",None,ctx);self.assertIn("Knowledge transfer",a)
        a,n=converse("transfer predict: [5,7,11]",m,ctx);self.assertEqual(n,m);self.assertIn("transfer full 3",a)
        a,m=converse("history transfer lab",m,ctx);self.assertIn("Latent-state transfer",a)
        a,n=converse('history transfer predict: ["f","f"]',m,ctx);self.assertEqual(n,m);self.assertIn("[11, 11]",a)
    def test_store_persists_observation(self):
        with tempfile.TemporaryDirectory() as d:
            s=Store(Path(d)/"db");sid=s.create()
            s.message(sid,"knowledge transfer lab");s.message(sid,'transfer observe: {"input":[5,7,11],"output":3}')
            self.assertEqual(Store(Path(d)/"db").read(sid)["model"]["knowledge_transfer"]["target"][-1],{"input":[5,7,11],"output":3})
    def test_native_http(self):
        with tempfile.TemporaryDirectory() as d,make_server(0,Path(d)/"db") as server:
            th=threading.Thread(target=server.serve_forever,daemon=True);th.start();base=f"http://127.0.0.1:{server.server_port}"
            def req(path,body=None):
                with urlopen(Request(base+path,data=json.dumps(body).encode() if body is not None else None,headers={"Content-Type":"application/json"}),timeout=15) as r:return r.read()
            try:
                self.assertIn(b"Transfer a learned instrument",req("/"));sid=json.loads(req("/api/session",{}))["session"]
                def ask(x):return json.loads(req("/api/chat",{"session":sid,"message":x}))
                self.assertIn("knowledge_transfer",ask("knowledge transfer lab")["model"])
                self.assertIn("history_transfer",ask("history transfer lab")["model"])
                with self.assertRaises(HTTPError) as e:ask('history transfer predict: []')
                self.assertEqual(e.exception.code,400)
            finally:server.shutdown();th.join(timeout=5)
