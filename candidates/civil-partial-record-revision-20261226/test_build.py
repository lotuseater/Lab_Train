import unittest, tempfile
from build import *
from inverse_check import check
from score import *
from diagnostics import wrong_scope,wrong_target
class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows=build();cls.stories=load();cls.test=[r for r in cls.rows if r["split"]=="test"]
    def test_sizes(self):
        self.assertEqual(Counter(r["split"] for r in self.rows),{"train":2304,"dev":1152,"test":1152})
        for k,n in (("group_id",16),("family_id",288),("case_id",1152),("id",4608)):
            self.assertEqual(len({r[k] for r in self.rows}),n)
        self.assertEqual(Counter(f["domain"] for f in self.stories.values()),{"science":16,"ethics":16})
    def test_split(self):
        for k in ("group_id","family_id","case_id"):
            m=defaultdict(set)
            for r in self.rows:m[r[k]].add(r["split"])
            self.assertTrue(all(len(x)==1 for x in m.values()))
        self.assertEqual(len(set(norm(r["prompt"]) for r in self.rows)),4608)
    def test_templates(self):
        for k in ("authors","fields","context","reports","updates","questions","principle"):
            m=defaultdict(set)
            for (g,l),f in self.stories.items():
                for v in f[k] if isinstance(f[k],tuple) else (f[k],):m[l,v].add(f["split"])
            self.assertTrue(all(len(x)==1 for x in m.values()),k)
    def test_factorial(self):
        m=defaultdict(set)
        for r in self.rows:m[r["group_id"],r["language"],r["wording"]].add((tuple(r["a"]),tuple(r["b"]),r["target"],r["mode"]))
        target=set(product((("p","n"),("n","p")),product(SIGNS,repeat=2),FIELDS,MODES))
        self.assertTrue(all(v==target for v in m.values()))
    def test_scope_and_target_line(self):
        m=defaultdict(list)
        for r in self.rows:m[r["family_id"],r["language"],r["wording"]].append(r)
        for rs in m.values():
            self.assertEqual(len(rs),4)
            self.assertEqual(len({r["prompt"].splitlines()[4] for r in rs}),4)
            self.assertEqual(len({tuple(r["prompt"].splitlines()[:4]+r["prompt"].splitlines()[5:]) for r in rs}),1)
            for t in FIELDS:
                p,n=sorted((r for r in rs if r["target"]==t),key=lambda r:r["mode"])
                other=FIELDS[1-FIELDS.index(t)]
                self.assertEqual(p[t],n[t]);self.assertNotEqual(p[other],n[other])
                self.assertIn("A",p[other]["for_roots"]+p[other]["against_roots"])
                self.assertNotIn("A",n[other]["for_roots"]+n[other]["against_roots"])
    def test_language_wording(self):
        d=defaultdict(list)
        for r in self.rows:d[r["case_id"]].append(r)
        self.assertTrue(all(len(v)==4 and all(gold(r)==gold(v[0]) for r in v) for v in d.values()))
    def test_inverse(self):
        for r in self.rows:self.assertTrue(check(r,self.stories[r["group_id"],r["language"]]))
    def test_inverse_mutations(self):
        r=self.rows[0];f=self.stories[r["group_id"],r["language"]]
        x=r["prompt"].splitlines();x[5]=f["reports"][2].format(x=f["clauses"][0]["u"],y=f["clauses"][1]["u"])
        with self.assertRaises(ValueError):check(dict(r,prompt="\n".join(x)),f)
        other=FIELDS[1-FIELDS.index(r["target"])]
        with self.assertRaises(ValueError):check(dict(r,target=other),f)
        with self.assertRaises(ValueError):check(dict(r,mode="replace"),f)
    def test_semantics(self):
        p=revised(("p","n"),("u","u"),"X","patch")
        x=revised(("p","n"),("u","u"),"X","replace")
        self.assertEqual(p["X"],x["X"])
        self.assertEqual(p["Y"],dict(label="refuted",for_roots=[],against_roots=["A"]))
        self.assertEqual(x["Y"],dict(label="unknown",for_roots=[],against_roots=[]))
        y=revised(("p","n"),("n","p"),"Y","patch")
        self.assertEqual(y["X"]["label"],"conflicting")
        self.assertEqual(y["Y"]["for_roots"],["A","B"])
    def test_gold(self):
        s=score(self.test,{r["id"]:gold(r) for r in self.test})
        self.assertEqual(s["overall"]["full"],1152)
        self.assertEqual(s["scope_pairs"]["both_full"],576)
        self.assertEqual(s["scope_labels_change"]["total"],384)
        self.assertEqual(s["scope_labels_same"]["total"],192)
        self.assertEqual(s["target_pairs"]["both_full"],576)
    def test_scope_controls(self):
        for mode in MODES:
            s=score(self.test,{r["id"]:wrong_scope(r,mode) for r in self.test})
            for k in ("target_roots","target_exact","mode_exact"):self.assertEqual(s["overall"][k],1152)
            self.assertEqual(s["overall"]["other_roots"],576)
            self.assertEqual(s["overall"]["full"],576)
            self.assertEqual(s["scope_pairs"]["both_full"],0)
    def test_target_control(self):
        s=score(self.test,{r["id"]:wrong_target(r) for r in self.test})
        self.assertEqual(s["overall"]["full"],0)
    def test_invalid_predictions(self):
        r=self.test[0];p=gold(r)
        self.assertFalse(validate(dict(p,X=dict(label="supported",for_roots=["AB"],against_roots=[]))))
        self.assertFalse(validate(dict(p,Y=dict(label="conflicting",for_roots=["A"],against_roots=["A"]))))
        self.assertFalse(validate(dict(p,X=dict(label="unknown",for_roots=["A"],against_roots=[]))))
        self.assertEqual(score(self.test,{})["overall"]["full"],0)
        with self.assertRaises(ValueError):score(self.test,{"foreign":p})
    def test_duplicate_json(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/"p.jsonl";path.write_text('{"id":"x","id":"y"}\n')
            with self.assertRaises(ValueError):readpred(path)
    def test_gzip(self):
        for s in SPLITS:
            self.assertEqual(readrows(s),[r for l in LANGS for r in self.rows if r["split"]==s and r["language"]==l])
if __name__=="__main__":unittest.main()
