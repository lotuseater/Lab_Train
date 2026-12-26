"""Local regression checks: finite arithmetic, content, split and scoring."""
import gzip,json,unittest
from collections import Counter,defaultdict
from build import ROOT,OPS,SPLITS,answer,load,rows,encoded
from inverse_check import inverse
from score import score,canonical

class TestPanel(unittest.TestCase):
    def setUp(self):
        self.rs=rows();self.ss={s["group_id"]:s for s in load()}

    def test_split_and_determinism(self):
        self.assertEqual(len(self.rs),288)
        self.assertEqual(len(self.ss),48)
        for split,n,g in (("dev",96,16),("test",192,32)):
            rr=[r for r in self.rs if r["split"]==split]
            self.assertEqual(len(rr),n)
            self.assertEqual(len({r["group_id"] for r in rr}),g)
            self.assertEqual((ROOT/f"{split}.jsonl.gz").read_bytes(),encoded(rr))
            self.assertEqual(len({r["prompt"] for r in rr}),n)
            self.assertTrue(all(r["eval_only"] for r in rr))
            self.assertEqual(set(Counter(r["operation"] for r in rr).values()),{n//8})
        self.assertFalse((ROOT/"train.jsonl.gz").exists())

    def test_all_rendered_answers(self):
        for r in self.rs:self.assertEqual(inverse(r,self.ss),r["answer"],r["id"])

    def test_relevant_and_nuisance_mutations(self):
        for id,s in self.ss.items():
            rr=[r for r in self.rs if r["group_id"]==id]
            for lang in ("uk","en"):
                x={r["world"]:r for r in rr if r["language"]==lang}
                self.assertNotEqual(inverse(x["base"],self.ss),inverse(x["changed"],self.ss))
                self.assertEqual(inverse(x["base"],self.ss),inverse(x["irrelevant"],self.ss))
                self.assertNotEqual(x["base"]["prompt"],x["irrelevant"]["prompt"])
            # English and Ukrainian report equivalent meaning; compare binary polarity explicitly.
            a={r["world"]:r["answer"] for r in rr if r["language"]=="en"}
            b={r["world"]:r["answer"] for r in rr if r["language"]=="uk"}
            self.assertEqual({k:{"yes":"так","no":"ні"}.get(v,v) for k,v in a.items()},b)

    def test_known_edge_arithmetic(self):
        for op,p,v,a in (
            ("boundary","cc",(5,5,9),True),("boundary","oc",(5,5,9),False),
            ("boundary","co",(9,5,9),False),("boundary","oo",(9,5,9),False),
            ("unitdiff","km:m",(1,1200),-200),("pp","-",(40,30),-10),
            ("relative","-",(40,30),-25),("rate","-",(42,6),7),
            ("ceil","-",(60,10),6),("ceil","-",(61,10),7),
            ("mean","-",(1,40,3,20),25),("overlap","-",(8,10,10,13),0),
            ("overlap","-",(8,14,10,13),3)):
            with self.subTest(op=op,p=p,v=v):
                self.assertEqual(answer(op,p,v),a)

    def test_inverse_reads_text_not_answer_fields(self):
        r=next(x for x in self.rs if x["group_id"]=="ribbon-mm" and x["world"]=="base" and x["language"]=="en")
        self.assertEqual(inverse({**r,"answer":"999"},self.ss),"7")
        self.assertEqual(inverse({**r,"prompt":r["prompt"].replace("8 centimetres","9 centimetres")},self.ss),"17")
        with self.assertRaises(ValueError):
            inverse({**r,"prompt":r["prompt"].replace("centimetres","millimetres")},self.ss)

    def test_score_complete_and_no_stale_credit(self):
        for split,n in (("dev",96),("test",192)):
            rs=[r for r in self.rs if r["split"]==split]
            gold={r["id"]:r["answer"] for r in rs}
            self.assertEqual(score(rs,gold)["overall"],{"correct":n,"total":n})
            bases={(r["group_id"],r["language"]):r["answer"] for r in rs if r["world"]=="base"}
            stale={r["id"]:bases[r["group_id"],r["language"]] for r in rs}
            q=score(rs,stale);self.assertEqual(q["overall"]["correct"],2*n//3)
            self.assertEqual(q["both_base_changed"],[0,n//3])
            self.assertEqual(q["both_base_irrelevant"],[n//3,n//3])
            with self.assertRaises(ValueError):score(rs,{k:v for i,(k,v) in enumerate(gold.items()) if i})

    def test_whole_answer_contract(self):
        for x,v in ((" +25 ","25"),("-025","-25"),("ТАК","так"),("yes yes",None),
                    ("12 kg",None),("12.0",None),("12 but 8",None),("ні так",None),("1e2",None)):
            self.assertEqual(canonical(x),v)

    def test_matched_boundary_labels(self):
        for split in SPLITS:
            for lang in ("en","uk"):
                r=[r for r in self.rs if r["split"]==split and r["language"]==lang and r["operation"]=="boundary"]
                counts=Counter(x["answer"] for x in r)
                self.assertEqual(len(counts),2)
                self.assertEqual(len(set(counts.values())),1)

if __name__=="__main__":unittest.main()
