import unittest,tempfile
from build import *
from inverse_check import check
from score import score,gold,validate,readp
class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.rows=build();cls.stories=load();cls.test=[r for r in cls.rows if r["split"]=="test"]
    def test_counts(self):
        self.assertEqual(Counter(r["split"] for r in self.rows),{"train":768,"dev":384,"test":384})
        self.assertEqual(len({r["group_id"] for r in self.rows}),16)
        self.assertEqual(len({r["case_id"] for r in self.rows}),256)
    def test_isolation_and_unique(self):
        for k in ("group_id","case_id"):
            d=defaultdict(set)
            for r in self.rows:d[r[k]].add(r["split"])
            self.assertTrue(all(len(v)==1 for v in d.values()))
        for k in ("id","prompt"):self.assertEqual(len({norm(r[k]) for r in self.rows}),len(self.rows))
    def test_full_factorial(self):
        d=defaultdict(set)
        for r in self.rows:
            if r["query"]=="ambiguous":d[r["group_id"],r["language"]].add(tuple(r["scope_labels"].values()))
        self.assertTrue(all(v==set(product(LABELS,repeat=2)) for v in d.values()))
    def test_bilingual(self):
        d=defaultdict(list)
        for r in self.rows:d[r["case_id"],r["query"]].append(r)
        self.assertTrue(all(len(m)==2 and gold(m[0])==gold(m[1]) and m[0]["signs"]==m[1]["signs"] for m in d.values()))
    def test_three_queries(self):
        d=defaultdict(dict)
        for r in self.rows:d[r["case_id"],r["language"]][r["query"]]=r
        for m in d.values():
            self.assertEqual(m["ambiguous"]["scope_labels"],{**m["first"]["scope_labels"],**m["second"]["scope_labels"]})
            self.assertTrue(m["ambiguous"]["scope_ambiguous"]);self.assertFalse(m["first"]["scope_ambiguous"] or m["second"]["scope_ambiguous"])
            self.assertEqual(len({tuple(r["prompt"].splitlines()[:4]) for r in m.values()}),1)
    def test_inverse(self):
        for r in self.rows:check(r,self.stories[r["group_id"],r["language"]])
    def test_mutation(self):
        r=self.rows[0];f=self.stories[r["group_id"],r["language"]]
        with self.assertRaises(ValueError):check(dict(r,prompt=r["prompt"].replace(f["clauses"][0]["p"],f["clauses"][0]["n"],1)),f)
    def test_gold(self):
        s=score(self.test,{r["id"]:gold(r) for r in self.test})
        self.assertEqual(s["overall"]["full_exact"],384)
        self.assertEqual(s["by_stratum"]["ambiguous_divergent"]["total"],96)
        self.assertEqual(s["by_stratum"]["ambiguous_same_status"]["total"],32)
        self.assertEqual(s["all_three_queries"]["all_full_exact"],128)
        self.assertEqual(s["bilingual"]["all_full_exact"],192)
    def test_unknown_not_ambiguity(self):
        r=next(r for r in self.test if r["query"]=="ambiguous" and r["possible_labels"]==["unknown"])
        self.assertTrue(r["scope_ambiguous"]);self.assertFalse(r["label_underdetermined"])
        r=next(r for r in self.test if r["query"]=="ambiguous" and r["possible_labels"]==["conflicting"])
        self.assertTrue(r["scope_ambiguous"]);self.assertFalse(r["label_underdetermined"])
        r=next(r for r in self.test if r["query"]=="ambiguous" and r["possible_labels"]==["supported","refuted"])
        self.assertTrue(r["label_underdetermined"]);self.assertNotIn("conflicting",r["possible_labels"])
    def test_missing_invalid(self):
        r=self.test[0];p=gold(r)
        self.assertFalse(validate(dict(p,possible_labels=["unknown","unknown"])))
        self.assertFalse(validate(dict(p,scope_ambiguous=1)))
        self.assertFalse(validate(dict(p,scope_labels={"3":"unknown"})))
        s=score(self.test,{r["id"]:dict(p,scope_ambiguous=1)});self.assertEqual(s["overall"]["valid"],0);self.assertEqual(s["overall"]["full_exact"],0)
        with self.assertRaises(ValueError):score(self.test,{"bad":p})
    def test_duplicate_json(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"p.jsonl";p.write_text('{"id":"x","id":"y"}\n')
            with self.assertRaises(ValueError):readp(p)
    def test_gzip(self):
        for s in SPLITS:
            with gzip.open(ROOT/f"{s}.jsonl.gz","rt") as f:self.assertEqual([json.loads(l) for l in f],[r for r in self.rows if r["split"]==s])
    def test_template_and_id_isolation(self):
        d=defaultdict(set)
        for (g,l),f in self.stories.items():
            for k in ("context","relay","witnesses","questions"):
                for v in (f[k] if isinstance(f[k],tuple) else (f[k],)):
                    d[l,k,v].add(f["split"])
        self.assertTrue(all(len(v)==1 for v in d.values()))
        self.assertTrue(all(re.fullmatch(r"cas26-row-[0-9a-f]{20}",r["id"]) for r in self.rows))
    def test_ambiguity_collapse_oracle(self):
        from diagnostics import collapse
        for m in ("first","pooled"):
            s=score(self.test,{r["id"]:collapse(r,m) for r in self.test})
            self.assertEqual(s["overall"]["full_exact"],288)
            self.assertEqual(s["by_stratum"]["ambiguous_divergent"]["full_exact"],0)
            self.assertEqual(s["by_stratum"]["ambiguous_same_status"]["full_exact"],32)
            self.assertEqual(s["all_three_queries"]["all_full_exact"],32)
if __name__=="__main__":unittest.main()
