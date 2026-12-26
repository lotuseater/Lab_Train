import unittest,tempfile
from build import *
from score import score,gold,valid,readpred
from inverse_check import check
from diagnostics import ignore_aggregate,always_included,attribute_only
class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows=build();cls.stories=load();cls.test=[r for r in cls.rows if r["split"]=="test"]
    def test_sizes(self):
        self.assertEqual(Counter(r["split"] for r in self.rows),{"train":3456,"dev":1728,"test":1728})
        for k,n in (("group_id",16),("family_id",432),("case_id",1728),("id",6912)):
            self.assertEqual(len({r[k] for r in self.rows}),n)
        self.assertEqual(Counter(f["domain"] for f in self.stories.values()),{"science":16,"ethics":16})
    def test_split(self):
        for k in ("group_id","family_id","case_id"):
            m=defaultdict(set)
            for r in self.rows:m[r[k]].add(r["split"])
            self.assertTrue(all(len(x)==1 for x in m.values()))
        self.assertEqual(len(set(norm(r["prompt"]) for r in self.rows)),6912)
    def test_templates(self):
        for k in ("context","person","authors","attributes","direct","aggregate","relay","questions","principle"):
            m=defaultdict(set)
            for (g,l),f in self.stories.items():
                for v in f[k] if isinstance(f[k],tuple) else (f[k],):m[l,v].add(f["split"])
            self.assertTrue(all(len(x)==1 for x in m.values()),k)
        actors=defaultdict(set)
        for (_,l),f in self.stories.items():
            for person in (f["person"],*f["authors"]):actors[l,person].add(f["split"])
        self.assertTrue(all(len(x)==1 for x in actors.values()))
    def test_factorial(self):
        m=defaultdict(set)
        for r in self.rows:m[r["group_id"],r["language"],r["wording"]].add((*r["direct_signs"],r["aggregate_count"],r["scope"],r["attribute"]))
        self.assertTrue(all(x==set(product(SIGNS,SIGNS,COUNTS,SCOPES,range(2))) for x in m.values()))
    def test_attribute_counterfactual(self):
        m=defaultdict(list)
        for r in self.rows:m[r["family_id"],r["scope"],r["language"],r["wording"]].append(r)
        for a,b in m.values():
            self.assertEqual(gold(a),gold(b))
            self.assertEqual([i for i,(x,y) in enumerate(zip(a["prompt"].splitlines(),b["prompt"].splitlines())) if x!=y],[1])
    def test_scope_counterfactual(self):
        m=defaultdict(list)
        for r in self.rows:m[r["family_id"],r["attribute"],r["language"],r["wording"]].append(r)
        for a,b in m.values():
            self.assertEqual([i for i,(x,y) in enumerate(zip(a["prompt"].splitlines(),b["prompt"].splitlines())) if x!=y],[5])
            self.assertEqual(a["aggregate_count"],b["aggregate_count"])
            if a["aggregate_count"]==2:
                self.assertEqual({k:v for k,v in gold(a).items() if k!="scope"},{k:v for k,v in gold(b).items() if k!="scope"})
            else:
                self.assertNotEqual(a["aggregate_implication"],b["aggregate_implication"])
                self.assertNotEqual((a["for_roots"],a["against_roots"]),(b["for_roots"],b["against_roots"]))
    def test_language_wording(self):
        m=defaultdict(list)
        for r in self.rows:m[r["case_id"]].append(r)
        self.assertTrue(all(len(v)==4 and all(gold(r)==gold(v[0]) for r in v) for v in m.values()))
    def test_inverse(self):
        for r in self.rows:self.assertTrue(check(r,self.stories[r["group_id"],r["language"]]))
    def test_inverse_mutations(self):
        r=self.rows[0];f=self.stories[r["group_id"],r["language"]]
        a=r["prompt"].splitlines();a[6]=f["relay"].format(n=4)
        with self.assertRaises(ValueError):check(dict(r,prompt="\n".join(a)),f)
        with self.assertRaises(ValueError):check(dict(r,scope="excluded"),f)
        with self.assertRaises(ValueError):check(dict(r,for_roots=["C"]),f)
    def test_semantics(self):
        for c in COUNTS:self.assertEqual(evidence("u","u",c,"excluded")["label"],"unknown")
        self.assertEqual(evidence("u","u",0,"included")["against_roots"],["G"])
        self.assertEqual(evidence("u","u",2,"included")["label"],"unknown")
        self.assertEqual(evidence("u","u",4,"included")["for_roots"],["G"])
        self.assertEqual(evidence("p","u",0,"included")["label"],"conflicting")
        self.assertEqual(evidence("p","u",4,"included")["for_roots"],["A","G"])
    def test_gold_score(self):
        s=score(self.test,{r["id"]:gold(r) for r in self.test})
        self.assertEqual(s["overall"]["full"],1728);self.assertEqual(s["scope_pairs"]["both_full"],864)
        self.assertEqual(s["scope_extreme"]["total"],576);self.assertEqual(s["scope_mixed"]["total"],288)
        self.assertEqual(s["scope_label_change"]["total"],256);self.assertEqual(s["scope_label_same"]["total"],608)
    def test_controls(self):
        a=score(self.test,{r["id"]:ignore_aggregate(r) for r in self.test})
        self.assertEqual(a["overall"]["label"],1472);self.assertEqual(a["overall"]["full"],1152)
        self.assertEqual(a["scope_extreme"]["both_full"],0);self.assertEqual(a["scope_mixed"]["both_full"],288)
        self.assertEqual(a["attribute_pairs"]["invariant"],864)
        b=score(self.test,{r["id"]:always_included(r) for r in self.test})
        self.assertEqual(b["overall"]["full"],864);self.assertEqual(b["scope_pairs"]["both_full"],0)
        c=score(self.test,{r["id"]:attribute_only(r) for r in self.test})
        self.assertEqual(c["attribute_pairs"]["both_full"],0);self.assertEqual(c["attribute_pairs"]["invariant"],0)
    def test_invalid(self):
        r=self.test[0];p=gold(r)
        self.assertFalse(valid(dict(p,for_roots=["AG"])))
        self.assertFalse(valid(dict(p,scope="excluded",aggregate_implication="positive",label="supported",for_roots=["G"],against_roots=[])))
        self.assertFalse(valid(dict(p,for_roots=["A"],against_roots=["A"],label="conflicting")))
        self.assertFalse(valid(dict(p,aggregate_implication="undetermined",for_roots=["G"],against_roots=[],label="supported")))
        self.assertEqual(score(self.test,{})["overall"]["full"],0)
        with self.assertRaises(ValueError):score(self.test,{"other":p})
    def test_duplicate_json(self):
        with tempfile.TemporaryDirectory() as d:
            f=Path(d)/"p";f.write_text('{"id":"x","id":"y"}\n')
            with self.assertRaises(ValueError):readpred(f)
    def test_gzip(self):
        for s in SPLITS:self.assertEqual(readrows(s),[r for l in LANGS for r in self.rows if r["split"]==s and r["language"]==l])
if __name__=="__main__":unittest.main()
