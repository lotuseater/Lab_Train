import gzip,json,tempfile,unittest
from pathlib import Path
from collections import Counter,defaultdict
from build import *
from inverse_check import check
from score import exact,summarize,compare,predictions
class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows=build();cls.test=[r for r in cls.rows if r["split"]=="test"]
        cls.gold={r["id"]:r["answer"] for r in cls.test}
    def test_counts(self):
        self.assertEqual(Counter(r["split"] for r in self.rows),{"dev":180,"test":180})
        self.assertEqual(len({r["group_id"] for r in self.rows}),30)
        self.assertEqual(Counter((r["split"],r["skill"]) for r in self.rows),{(s,k):36 for s in SPLITS for k in SKILLS})
    def test_isolation(self):
        a,b=({r["group_id"] for r in self.rows if r["split"]==s} for s in SPLITS)
        self.assertFalse(a&b)
        self.assertTrue(all(r["eval_only"] for r in self.rows));self.assertFalse((ROOT/"train.jsonl.gz").exists())
    def test_unique(self):
        self.assertEqual(len({r["id"] for r in self.rows}),360)
        self.assertEqual(len({norm(r["prompt"]) for r in self.rows}),360)
    def test_pairs(self):
        d=defaultdict(dict)
        for r in self.rows:d[r["group_id"],r["language"],r["question"]][r["world"]]=r
        for m in d.values():
            self.assertEqual(set(m),set(WORLDS))
            self.assertEqual(m["base"]["accepted"],m["irrelevant"]["accepted"])
            self.assertFalse({norm(a) for a in m["base"]["accepted"]}&{norm(a) for a in m["changed"]["accepted"]})
    def test_gzip(self):
        for s in SPLITS:
            with gzip.open(ROOT/f"{s}.jsonl.gz","rt") as f:self.assertEqual([json.loads(l) for l in f],[r for r in self.rows if r["split"]==s])
    def test_inverse(self):self.assertEqual(check(self.rows),360)
    def test_inverse_mutation(self):
        r=next(r for r in self.rows if r["group_id"]=="seed-packets" and r["world"]=="base" and r["language"]=="uk")
        with self.assertRaises(ValueError):check([dict(r,prompt=r["prompt"].replace("8 однакових","7 однакових"))])
    def test_gold(self):
        s=summarize(self.test,exact(self.test,self.gold))
        self.assertEqual(s["overall"],{"correct":180,"total":180})
        self.assertEqual(s["pairs"]["changed"],{"correct":60,"total":60})
        self.assertEqual(s["pairs"]["irrelevant"],{"correct":60,"total":60})
        self.assertEqual(s["group_macro"],1)
    def test_stale(self):
        b={(r["group_id"],r["language"],r["question"]):r["answer"] for r in self.test if r["world"]=="base"}
        p={r["id"]:b[r["group_id"],r["language"],r["question"]] for r in self.test}
        s=compare(self.test,self.gold,p,1000)
        self.assertEqual((s["improved"],s["regressed"],s["unchanged"]),(0,60,120))
        self.assertAlmostEqual(s["group_macro_delta"],-1/3)
        self.assertEqual(s["after"]["pairs"]["changed"],{"correct":0,"total":60})
        self.assertEqual(s["after"]["pairs"]["irrelevant"],{"correct":60,"total":60})
        self.assertTrue(all(abs(x+1/3)<1e-9 for x in s["group_bootstrap_95"]))
    def test_equal(self):
        s=compare(self.test,self.gold,self.gold,100)
        self.assertEqual(s["group_bootstrap_95"],[0,0])
    def test_missing_and_extra(self):
        p=dict(self.gold);p.pop(next(iter(p)))
        with self.assertRaises(ValueError):exact(self.test,p)
        self.assertEqual(sum(exact(self.test,p,False).values()),179)
        with self.assertRaises(ValueError):exact(self.test,dict(self.gold,unexpected="answer"))
    def test_alias(self):
        p={r["id"]:r["accepted"][-1].upper()+'.' for r in self.test}
        self.assertTrue(all(exact(self.test,p).values()))
    def test_duplicate_prediction(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"p.jsonl";p.write_text('{"id":"x","answer":"a"}\n{"id":"x","answer":"b"}\n')
            with self.assertRaises(ValueError):predictions(p)
    def test_matched_budget_manifest(self):
        from protocol import evaluate,digest
        from copy import deepcopy
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/"p.jsonl"
            path.write_text("".join(json.dumps({"id":i,"answer":v})+"\n" for i,v in self.gold.items()))
            data=ROOT/"test.jsonl.gz"
            env=dict(split="test",dataset_sha256=digest(data),tokenizer_sha256="a"*64,prompt_wrapper_sha256="b"*64,decoding_config_sha256="c"*64,max_new_tokens=16,max_input_tokens=512)
            arms={k:dict(checkpoint=k,parent_checkpoint="before",training_tokens=0 if k=="before" else 100,
                optimizer_updates=0 if k=="before" else 5,receipt="synthetic-test-only",eval=dict(env),input_truncated=0,output_truncated=0,seed=42,training_config_sha256="d"*64,training_data_sha256=("e" if k=="specialized" else "f")*64,predictions="p.jsonl",predictions_sha256=digest(path)) for k in ("before","specialized","general")}
            manifest=dict(eval=env,arms=arms)
            s=evaluate(manifest,d,self.test,data)
            self.assertEqual(s["specialized_vs_general"]["group_macro_delta"],0)
            for key,value in (("training_tokens",101),("optimizer_updates",6),("parent_checkpoint","other"),("predictions_sha256","0"*64),("eval",dict(env,max_new_tokens=8)),("input_truncated",1),("seed",43),("training_data_sha256","e"*64)):
                bad=deepcopy(manifest);bad["arms"]["general"][key]=value
                with self.assertRaises(ValueError):evaluate(bad,d,self.test,data)
            bad=deepcopy(manifest);bad["eval"]["dataset_sha256"]="0"*64
            with self.assertRaises(ValueError):evaluate(bad,d,self.test,data)
if __name__=="__main__":unittest.main()
