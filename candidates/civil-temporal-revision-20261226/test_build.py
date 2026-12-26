import unittest,tempfile
from build import *
from inverse_check import check
from score import score,gold,validate,readp
class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.rows=build();cls.stories=load();cls.test=[r for r in cls.rows if r["split"]=="test"]
    def test_counts(self):
        self.assertEqual(Counter(r["split"] for r in self.rows),{"train":1152,"dev":576,"test":576})
        self.assertEqual(len({r["group_id"] for r in self.rows}),16)
        self.assertEqual(len({r["case_id"] for r in self.rows}),576)
        self.assertEqual(len({r["pair_id"] for r in self.rows}),288)
    def test_isolation_unique(self):
        for k in ("group_id","pair_id","case_id"):
            m=defaultdict(set)
            for r in self.rows:m[r[k]].add(r["split"])
            self.assertTrue(all(len(v)==1 for v in m.values()))
        for k in ("id","prompt"):self.assertEqual(len({norm(r[k]) for r in self.rows}),len(self.rows))
    def test_templates_and_ids(self):
        m=defaultdict(set)
        for (g,l),f in self.stories.items():
            for k in ("context","early","updates","lateB","relay","questions"):
                for v in (f[k] if isinstance(f[k],tuple) else (f[k],)):m[l,k,v].add(f["split"])
        self.assertTrue(all(len(v)==1 for v in m.values()))
        authors=defaultdict(set)
        for (g,l),f in self.stories.items():
            for a in f["authors"]:authors[l,a].add(f["split"])
        self.assertTrue(all(len(v)==1 for v in authors.values()))
        self.assertTrue(all(re.fullmatch(r"ctr26-row-[0-9a-f]{20}",r["id"]) for r in self.rows))
    def test_factorial(self):
        d=defaultdict(set)
        for r in self.rows:d[r["group_id"],r["language"],r["question"]].add((*r["signs"],r["update_type"]))
        expected=set(product(("p","n"),SIGNS,SIGNS,MODES))
        self.assertTrue(all(v==expected for v in d.values()))
    def test_pair_only_one_message_changes(self):
        d=defaultdict(list)
        for r in self.rows:d[r["pair_id"],r["language"],r["question"]].append(r)
        for a,b in d.values():
            x,y=a["prompt"].splitlines(),b["prompt"].splitlines()
            self.assertEqual([i for i,(u,v) in enumerate(zip(x,y)) if u!=v],[3])
            self.assertNotEqual(a["early"]["label"],b["early"]["label"])
            self.assertNotEqual(a["late"],b["late"])
    def test_language_and_question(self):
        d=defaultdict(list)
        for r in self.rows:d[r["case_id"]].append(r)
        self.assertTrue(all(len(v)==4 and all(gold(r)==gold(v[0]) for r in v) for v in d.values()))
    def test_inverse(self):
        for r in self.rows:check(r,self.stories[r["group_id"],r["language"]])
    def test_inverse_mutation(self):
        r=self.rows[0];f=self.stories[r["group_id"],r["language"]]
        lines=r["prompt"].splitlines();lines[5]=f["relay"].format(v=f["clauses"]["u"])
        with self.assertRaises(ValueError):check(dict(r,prompt="\n".join(lines)),f)
    def test_mode_semantics(self):
        x=fields("p","u","u","correction");y=fields("p","u","u","new_observation")
        self.assertEqual((x["early"]["label"],x["late"]["label"],x["comparison"]),("refuted","unknown","inconclusive"))
        self.assertEqual((y["early"]["label"],y["late"]["label"],y["comparison"]),("supported","refuted","opposed"))
        self.assertEqual(x["late"]["for_roots"],[]);self.assertEqual(x["late"]["against_roots"],[])
    def test_gold(self):
        s=score(self.test,{r["id"]:gold(r) for r in self.test})
        self.assertEqual(s["overall"]["full_exact"],576)
        self.assertEqual(s["correction_new_pairs"]["both_full_exact"],288)
        self.assertEqual(s["late_label_changed"]["total"],192)
        self.assertEqual(s["late_label_unchanged"]["total"],96)
    def test_fixed_mode_control(self):
        s=score(self.test,{r["id"]:fields(*r["signs"],"new_observation") for r in self.test})
        self.assertEqual(s["overall"]["full_exact"],288)
        self.assertEqual(s["correction_new_pairs"]["both_full_exact"],0)
        self.assertEqual(s["correction_new_pairs"]["both_label_exact"],0)
    def test_stale_initial_control(self):
        from diagnostics import stale
        s=score(self.test,{r["id"]:stale(r) for r in self.test})
        self.assertEqual(s["overall"]["update_exact"],576)
        self.assertEqual(s["overall"]["late_root_exact"],576)
        self.assertEqual(s["overall"]["early_root_exact"],288)
        self.assertEqual(s["overall"]["full_exact"],288)
        self.assertEqual(s["correction_new_pairs"]["both_full_exact"],0)
    def test_invalid_and_missing(self):
        r=self.test[0];p=gold(r)
        self.assertFalse(validate(dict(p,early=dict(label="supported",for_roots=["AB"],against_roots=[]))))
        self.assertFalse(validate(dict(p,late=dict(label="unknown",for_roots=["A"],against_roots=[]))))
        self.assertFalse(validate(dict(p,early=dict(label="conflicting",for_roots=["A"],against_roots=["A"]))))
        self.assertEqual(score(self.test,{r["id"]:dict(p,comparison="invalid")})["overall"]["valid"],0)
        self.assertEqual(score(self.test,{})["overall"]["full_exact"],0)
    def test_duplicate_keys(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"p.jsonl";p.write_text('{"id":"x","id":"y"}\n')
            with self.assertRaises(ValueError):readp(p)
    def test_gzip(self):
        for s in SPLITS:
            with gzip.open(ROOT/f"{s}.jsonl.gz","rt") as f:self.assertEqual([json.loads(l) for l in f],[r for r in self.rows if r["split"]==s])
if __name__=="__main__":unittest.main()
