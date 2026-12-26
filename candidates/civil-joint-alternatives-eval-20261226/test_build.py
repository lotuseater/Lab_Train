import collections, gzip, json, tempfile, unittest
from pathlib import Path
from build import *
from score import score, normalized, read_predictions
from controls import controls
from inverse_check import inverse

class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rs=rows();cls.test=[r for r in cls.rs if r["split"]=="test"]
        cls.by={(r["group"],r["variant"],r["language"],r["task"]):r for r in cls.rs}
    def test_counts_and_ids(self):
        self.assertEqual(len(self.rs),672)
        self.assertEqual(len({r["id"] for r in self.rs}),672)
        self.assertEqual(len({r["prompt"] for r in self.rs}),672)
        self.assertEqual(collections.Counter(r["split"] for r in self.rs),{"dev":336,"test":336})
        self.assertEqual(collections.Counter(r["domain"] for r in self.test),{"science":168,"civil":168})
        self.assertEqual(len({r["world"] for r in self.test}),56)
    def test_no_train_and_isolation(self):
        d,t=([s for s in stories() if s["split"]==split] for split in ("dev","test"))
        self.assertFalse({s["id"] for s in d}&{s["id"] for s in t})
        self.assertFalse({v for s in d for v in s["codes"]+[s["fixed"]]}&{v for s in t for v in s["codes"]+[s["fixed"]]})
        for lang in LANGS:
            self.assertFalse({v for s in d for v in s[lang]}&{v for s in t for v in s[lang]})
            for role in (2,5,6):
                self.assertFalse({r["prompt"].splitlines()[role] for r in self.rs if r["language"]==lang and r["split"]=="dev"}&
                                 {r["prompt"].splitlines()[role] for r in self.rs if r["language"]==lang and r["split"]=="test"})
        self.assertFalse(list(ROOT.glob("train*")))
    def test_gzip_determinism(self):
        before={p:p.read_bytes() for p in ROOT.glob("*.jsonl.gz")}
        build()
        self.assertEqual(before,{p:p.read_bytes() for p in ROOT.glob("*.jsonl.gz")})
        for p,content in before.items():
            data=[json.loads(l) for l in gzip.decompress(content).decode().splitlines()]
            self.assertEqual(data,[r for r in self.rs if r["split"]==p.name.split(".")[0]])
    def test_independent_inverse_all(self):
        for r in self.rs:self.assertEqual(normalized(r,inverse(r)),normalized(r,r["gold"]),r["id"])
    def test_variant_localization(self):
        for s in stories():
            for lang,t in itertools.product(LANGS,TASKS):
                base=self.by[s["id"],"base",lang,t]
                for v in VARIANTS[1:]:
                    r=self.by[s["id"],v,lang,t]
                    self.assertEqual([i for i,(x,y) in enumerate(zip(base["prompt"].splitlines(),r["prompt"].splitlines())) if x!=y],[5])
                self.assertEqual(base["gold"],self.by[s["id"],"guess",lang,t]["gold"])
    def test_task_localization_and_bilingual(self):
        for s in stories():
            for v,lang in itertools.product(VARIANTS,LANGS):
                group=[self.by[s["id"],v,lang,t] for t in TASKS]
                self.assertEqual(len({r["prompt"].rsplit("\n",1)[0] for r in group}),1)
                self.assertEqual(len({r["prompt"].splitlines()[-1] for r in group}),3)
                for r in group:self.assertEqual(r["gold"],self.by[s["id"],v,"en" if lang=="uk" else "uk",r["task"]]["gold"])
    def test_scope_and_clarifications(self):
        for s in stories():
            a,b,c=s["codes"]
            expected={"base":3,"guess":3,"first_nonshared":2,"first_shared":1,"second_shared":1,"second_nonshared":2,"both":1}
            for v,n in expected.items():
                ps=possible(s["codes"],v);self.assertEqual(len(ps),n)
                self.assertTrue(all(x!=y for x,y in ps))
            self.assertEqual(answer(possible(s["codes"],"first_nonshared"),s["fixed"],"clarify"),["second","both"])
            self.assertEqual(answer(possible(s["codes"],"second_nonshared"),s["fixed"],"clarify"),["first","both"])
            self.assertEqual(answer(possible(s["codes"],"first_shared"),s["fixed"],"certain")["second"],c)
            self.assertEqual(answer(possible(s["codes"],"second_shared"),s["fixed"],"certain")["first"],a)
    def test_mutation_decoded_not_metadata(self):
        r=dict(self.by["notebook","first_nonshared","uk","alternatives"])
        r["prompt"]=r["prompt"].replace("код першої позиції: N41","код першої позиції: N52")
        self.assertEqual(inverse(r),[["N52","N63"]])
        r=dict(self.by["clay","guess","en","alternatives"])
        r["prompt"]=r["prompt"].replace("A reader suggests code E53 for position 1; it is a guess without access to the records.","Checking the original established code E53 for position 1.")
        self.assertEqual(inverse(r),[["E53","E82"]])
    def test_controls(self):
        d=controls(self.test)
        self.assertEqual(d["gold"]["overall"]["correct"],336)
        self.assertEqual(d["gold"]["all_six_per_world"],[56,56])
        self.assertEqual(d["gold"]["coherence_three"],[112,112])
        self.assertEqual(d["ignore_verified_updates"]["coherence_three"],[112,112])
        self.assertEqual(d["ignore_verified_updates"]["all_six_per_world"],[16,56])
        self.assertEqual(d["assert_one_alternative"]["coherence_three"],[112,112])
        self.assertEqual(d["assert_one_alternative"]["all_six_per_world"],[24,56])
        self.assertEqual(d["wrong_fixed"]["fixed_stability"],[16,16])
        self.assertEqual(d["wrong_fixed"]["fixed_correct_every_variant"],[0,16])
        self.assertEqual(d["cartesian_marginals"]["task"]["alternatives"]["valid"],80)
        self.assertEqual(d["only_joint_clarification"]["coherence_three"],[80,112])
    def test_strict_scoring(self):
        a=next(r for r in self.test if r["task"]=="alternatives")
        for bad in ([],[["E19","E19"]],a["gold"]*2,["E19","E53"],"[]"):
            with self.assertRaises(ValueError):normalized(a,bad)
        self.assertEqual(normalized(a,list(reversed(a["gold"]))),normalized(a,a["gold"]))
        r=next(r for r in self.test if r["task"]=="certain")
        with self.assertRaises(ValueError):normalized(r,{**r["gold"],"alternatives":[]})
        self.assertEqual(score(self.test,{})["overall"]["correct"],0)
        with self.assertRaises(ValueError):score(self.test,{"unknown":[]})
    def test_paired_delta_complete_arms(self):
        from compare import compare
        from controls import control_predictions
        a=control_predictions(self.test,"gold");b=control_predictions(self.test,"ignore_verified_updates")
        d=compare(self.test,a,b)
        self.assertEqual(d["overall"]["regressed"],240)
        self.assertEqual(d["overall"]["improved"],0)
        self.assertEqual(d["complete_worlds"]["regressed"],40)
        self.assertEqual(d["coherence_three"]["before"],d["coherence_three"]["after"])
        self.assertAlmostEqual(d["group_macro_delta"],-240/336)
        with self.assertRaises(ValueError):compare(self.test,{},b)
    def test_predictions_file(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"p.jsonl"
            for bad in ('{"id":"a","id":"b","answer":[]}','{"id":"a","answer":[]}\n{"id":"a","answer":[]}', '{"id":"a","answer":NaN}'):
                p.write_text(bad)
                with self.assertRaises(ValueError):read_predictions(p)
            p.write_text('{"id":"a","answer":[]}')
            self.assertEqual(read_predictions(p),{"a":[]})
if __name__=="__main__":unittest.main()
