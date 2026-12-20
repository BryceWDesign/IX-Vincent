import unittest, tempfile, threading, json, copy
from pathlib import Path
from urllib.request import Request,urlopen
from urllib.error import HTTPError
from vincent.spatial import (grid,rows,geometry,shape,Scene,program_space,learn_mapping,apply_mapping,
    investigate_spatial,add_spatial_pair,lab,_inquiry)
from vincent.dialogue import converse
from vincent.server import Store,make_server

class GridTests(unittest.TestCase):
    def test_validation(self):
        for bad in ([],[[]],[[0],[1,2]],[[True]],[[10]],[[1.0]],[[0]]*31,[[0]*31],["1"],"123"):
            with self.subTest(bad=bad),self.assertRaises(ValueError):grid(bad)
    def test_grid_immutable(self):
        source=[[1,2],[3,4]];g=grid(source);source[0][0]=9
        self.assertEqual(g,((1,2),(3,4)))
    def test_rectangular_rotations(self):
        g=grid([[1,2,3],[4,5,6]])
        self.assertEqual(geometry(g,"turn90"),((4,1),(5,2),(6,3)))
        self.assertEqual(geometry(g,"turn270"),((3,6),(2,5),(1,4)))
        self.assertEqual(geometry(g,"antitranspose"),((6,3),(5,2),(4,1)))
        for _ in range(4):g=geometry(g,"turn90")
        self.assertEqual(g,((1,2,3),(4,5,6)))
    def test_scaling_and_tiling(self):
        g=grid([[1,2],[3,4]])
        self.assertEqual(geometry(g,"scale2"),((1,1,2,2),(1,1,2,2),(3,3,4,4),(3,3,4,4)))
        self.assertEqual(geometry(g,"scaler2"),((1,2),(1,2),(3,4),(3,4)))
        self.assertEqual(geometry(g,"scalec2"),((1,1,2,2),(3,3,4,4)))
        self.assertEqual(geometry(g,"tilec2"),((1,2,1,2),(3,4,3,4)))
        self.assertEqual(geometry(g,"tiler2"),((1,2),(3,4),(1,2),(3,4)))
        self.assertIsNone(geometry(grid([[1]*16]),"scale2"))
    def test_dedup_and_halves(self):
        g=grid([[1,1,2],[1,1,2],[3,3,4]])
        self.assertEqual(geometry(g,"dedup_both"),((1,2),(3,4)))
        self.assertEqual(geometry(g,"half_bottom"),((3,3,4),))
    def test_color_mapping_unknown(self):
        source=grid([[1,2],[2,1]]);target=grid([[5,6],[6,5]])
        mp=learn_mapping([source],[target]);self.assertEqual(mp,{1:5,2:6})
        self.assertEqual(apply_mapping(source,mp),target)
        self.assertIsNone(apply_mapping(grid([[7]]),mp))
        self.assertIsNone(learn_mapping([source],[grid([[5,6],[7,5]])]))
        self.assertIsNone(learn_mapping([source],[grid([[5]])]))
    def test_program_space_unique(self):
        ps=list(program_space())
        self.assertEqual(len(ps),3731);self.assertEqual(len({p for c,p in ps}),len(ps))

class ObjectTests(unittest.TestCase):
    def test_connectivity_lenses(self):
        s=Scene(grid([[1,0,0],[0,1,2],[0,0,0]]))
        self.assertEqual(len(s.objects(0,"mono4")),3)
        self.assertEqual(len(s.objects(0,"mono8")),2)
        self.assertEqual(len(s.objects(0,"multi4")),2)
        self.assertEqual(len(s.objects(0,"palette")),2)
    def test_orientation_canonicalization(self):
        s=Scene(grid([[2,0,0,0,0,0],[2,2,0,0,3,3],[0,0,0,0,3,0]]))
        self.assertEqual(len(s.selected(0,"mono4","repeated_oriented_motif")),2)
        self.assertEqual(len(s.selected(0,"mono4","repeated_motif")),0)
    def test_orientation_extension_count(self):
        self.assertEqual(len(list(program_space(True))),4195)
    def test_background_tie(self):
        s=Scene(grid([[1,2],[2,1]]))
        self.assertIsNone(s.background("mode"))
        self.assertIsNone(s.render("mode","mono4","all","crop"))
    def test_translation_motif(self):
        s=Scene(grid([[2,2,0,0,0],[0,0,0,0,0],[0,0,0,3,3],[4,0,0,0,0]]))
        self.assertEqual(len(s.selected(0,"mono4","repeated_motif")),2)
        self.assertEqual(s.render("zero","mono4","unique_motif","crop"),((4,),))
    def test_ties_keep_all(self):
        s=Scene(grid([[2,0,0],[0,0,0],[0,0,3]]))
        self.assertEqual(len(s.selected(0,"mono4","largest")),2)
    def test_box_fill_and_collision(self):
        s=Scene(grid([[2,2,0],[2,0,0],[0,0,0]]))
        self.assertEqual(s.render("zero","mono4","all","box"),((2,2,0),(2,2,0),(0,0,0)))
        s=Scene(grid([[2,2],[2,3]]))
        self.assertIsNone(s.render("zero","mono4","all","box"))
    def test_hole_fill(self):
        s=Scene(grid([[2,2,2],[2,0,2],[2,2,2]]))
        self.assertEqual(s.render("zero","mono4","all","fill_holes"),((2,2,2),(2,2,2),(2,2,2)))
        s=Scene(grid([[2,0,2],[2,0,2],[2,2,2]]))
        self.assertEqual(s.render("zero","mono4","all","fill_holes"),s.g)
    def test_palette_group_distinct(self):
        s=Scene(grid([[2,0,2],[0,0,0],[0,3,0]]))
        self.assertEqual(len(s.objects(0,"palette")),2)
        self.assertEqual(len(s.objects(0,"mono4")),3)

class InferenceTests(unittest.TestCase):
    def test_lab_object_inference(self):
        r=investigate_spatial(lab())
        self.assertEqual(r["status"],"fitted")
        self.assertEqual(r["expanded"]["predictions"][0]["full"],[[8,8],[8,0]])
        self.assertIsNone(r["pixel"]["predictions"][0]["preferred"])
    def test_optional_expanded_representation(self):
        m=lab();m["spatial"]["representation"]="orientation"
        r=investigate_spatial(m)
        self.assertEqual(r["attempted_programs"],4195)
        self.assertEqual(r["expanded"]["predictions"][0]["full"],[[8,8],[8,0]])
    def test_invalid_representation_rejected(self):
        m=lab();m["spatial"]["representation"]="unguarded"
        with self.assertRaises(ValueError):investigate_spatial(m)
    def test_empty_withholds(self):
        r=investigate_spatial({"spatial":{"train":[],"queries":[[[1]]]}})
        self.assertEqual(r["status"],"no_evidence")
        self.assertIsNone(r["expanded"]["predictions"][0]["preferred"])
    def test_conflicting_duplicate_abstains(self):
        m=lab();x=m["spatial"]["train"][0]["input"];m["spatial"]["train"].append({"input":x,"output":[[9]]})
        r=investigate_spatial(m);self.assertEqual(r["status"],"conflicting_training")
        self.assertIsNone(r["expanded"]["predictions"][0]["full"])
    def test_no_fit(self):
        m={"spatial":{"train":[{"input":[[1,1],[1,1]],"output":[[1,2],[3,4]]}],"queries":[[[1,1]]]}}
        self.assertEqual(investigate_spatial(m)["status"],"no_fit")
    def test_reject_labels_in_query(self):
        m=lab();m["spatial"]["queries"]=[{"input":[[1]],"output":[[2]]}]
        with self.assertRaises(ValueError):investigate_spatial(m)
    def test_audit_separation_and_withdrawal(self):
        m=lab();q=m["spatial"]["queries"][0]
        original=investigate_spatial(m)
        sealed=add_spatial_pair(m,q,[[9]],audit=True);r=investigate_spatial(sealed)
        self.assertEqual(r["fitting_programs"],original["fitting_programs"])
        self.assertTrue(r["expanded"]["audit"]["withdrawn"])
        self.assertEqual(r["expanded"]["pre_audit_predictions"],original["expanded"]["predictions"])
        self.assertIsNone(r["expanded"]["predictions"][0]["preferred"])
        with self.assertRaises(ValueError):add_spatial_pair(sealed,[[1]],[[1]])
    def test_audit_train_overlap_rejected(self):
        m=lab();r=m["spatial"]["train"][0];m["spatial"]["audit"]=[r]
        with self.assertRaises(ValueError):investigate_spatial(m)
    def test_inquiry_excludes_query_inputs(self):
        m=lab();m["spatial"]["eligible"]=[m["spatial"]["queries"][0],m["spatial"]["train"][0]["input"]]
        self.assertIsNone(investigate_spatial(m)["next_inquiry"])
    def test_partition_inquiry(self):
        a=grid([[1]]);b=grid([[2]]);c=grid([[3]])
        # First candidate input splits the target ambiguity; second does not.
        v=[(a,a,c),(b,b,c)]
        q=_inquiry(v,1,[a,b])
        self.assertEqual(q["input"],[[1]]);self.assertEqual(q["worst_case_eliminated"],1)
        self.assertEqual(q["expected_resolved_numerator"],2)
    def test_no_unsafe_partial_undefined_consensus(self):
        a=grid([[1]]);b=grid([[2]])
        self.assertIsNone(_inquiry([(a,a),(b,None)],1,[a]))
    def test_no_model_mutation(self):
        m=lab();orig=copy.deepcopy(m);investigate_spatial(m)
        self.assertEqual(m,orig)
    def test_color_permutation_transfer(self):
        m=lab();mapping={0:0,2:5,3:8,4:3,7:2,9:7,6:4,1:6,8:9,5:1}
        remap=lambda g:[[mapping[c] for c in row] for row in g]
        for p in m["spatial"]["train"]:
            p["input"]=remap(p["input"]);p["output"]=remap(p["output"])
        m["spatial"]["queries"]=[remap(q) for q in m["spatial"]["queries"]]
        self.assertEqual(investigate_spatial(m)["expanded"]["predictions"][0]["full"],remap([[8,8],[8,0]]))

class SpatialInterfaceTests(unittest.TestCase):
    def test_native_chat(self):
        ctx={};a,m=converse("spatial lab",None,ctx);self.assertIn("Spatial structure discovery",a)
        a,n=converse("grid predict: [[1,0],[0,2]]",m,ctx);self.assertIn("preferred proposal",a);self.assertEqual(m,n)
        a,n=converse("what can I verify?",m,ctx);self.assertIn("discriminating",a)
        a,n=converse("mountain",m,ctx);self.assertIn("actions",n)
    def test_chat_persistence(self):
        with tempfile.TemporaryDirectory() as d:
            s=Store(Path(d)/"db");sid=s.create()
            s.message(sid,"new spatial rule");s.message(sid,'grid sample: {"input":[[1]],"output":[[2]]}')
            n=Store(Path(d)/"db").read(sid)["model"]
            self.assertEqual(n["spatial"]["train"],[{"input":[[1]],"output":[[2]]}])
    def test_http(self):
        with tempfile.TemporaryDirectory() as d,make_server(0,Path(d)/"db") as server:
            thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
            base=f"http://127.0.0.1:{server.server_port}"
            def req(path,body=None):
                with urlopen(Request(base+path,data=json.dumps(body).encode() if body is not None else None,headers={"Content-Type":"application/json"}),timeout=15) as r:return r.read()
            try:
                self.assertIn(b"Discover a grid rule",req("/"))
                sid=json.loads(req("/api/session",{}))["session"]
                def ask(x):return json.loads(req("/api/chat",{"session":sid,"message":x}))
                self.assertIn("spatial",ask("spatial lab")["model"])
                self.assertIn("preferred proposal",ask("grid predict: [[1,0],[0,2]]")["messages"][-1]["text"])
                with self.assertRaises(HTTPError) as e:ask("grid predict: [[1],[2,3]]")
                self.assertEqual(e.exception.code,400)
            finally:server.shutdown();thread.join(timeout=5)
