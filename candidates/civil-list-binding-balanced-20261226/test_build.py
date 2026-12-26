import tempfile,unittest
from copy import deepcopy
from build import *
from inverse_check import check
from score import score,gold,valid,readpred,AXES
from surface import audit,cube_ceiling,cubes
class CivilListBindingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows=build();cls.stories=load();cls.test=[r for r in cls.rows if r["split"]=="test"]
    def test_counts(self):
        self.assertEqual(Counter(r["split"] for r in self.rows),{"train":2304,"dev":1152,"test":1152})
        self.assertEqual(len({r["case_id"] for r in self.rows}),1152)
        self.assertEqual(len({r["family_id"] for r in self.rows}),144)
        self.assertEqual(len({r["group_id"] for r in self.rows}),16)
        self.assertEqual(Counter(r["domain"] for r in self.rows),{"science":2304,"ethics":2304})
    def test_ids_and_prompt_uniqueness(self):
        for k in ("id","prompt"):
            self.assertEqual(len({norm(r[k]) for r in self.rows}),len(self.rows))
    def test_split_isolation(self):
        for key in ("group_id","family_id","case_id"):
            d=defaultdict(set)
            for r in self.rows:d[r[key]].add(r["split"])
            self.assertTrue(all(len(s)==1 for s in d.values()))
        for k in ("context","persons","authors","lists","member","audit","count","direct","relay","questions","principle","clauses"):
            d=defaultdict(set)
            for (_,l),f in self.stories.items():
                val=f[k];vs=val if isinstance(val,tuple) else val.values() if isinstance(val,dict) else (val,)
                for v in vs:d[l,norm(v)].add(f["split"])
            self.assertTrue(all(len(s)==1 for s in d.values()),k)
        # Person and author names not reused in another split even across roles.
        d=defaultdict(set)
        for (_,l),f in self.stories.items():
            for v in (*f["persons"],*f["authors"]):d[l,norm(v)].add(f["split"])
        self.assertTrue(all(len(s)==1 for s in d.values()))
    def test_inverse_every_record(self):
        self.assertTrue(all(check(r,self.stories[r["group_id"],r["language"]]) for r in self.rows))
    def test_counterfactual_locality(self):
        for rs in cubes(self.rows).values():
            by={tuple(r["flips"]):r for r in rs}
            self.assertEqual(set(by),set(product(range(2),repeat=3)))
            for f,r in by.items():
                for i in range(3):
                    other=list(f);other[i]^=1;v=by[tuple(other)]
                    changed={j for j,(x,y) in enumerate(zip(r["prompt"].splitlines(),v["prompt"].splitlines())) if x!=y}
                    self.assertEqual(changed,{3+2*i,4+2*i})
                    self.assertNotEqual(gold(r),gold(v))
    def test_surface_invariance(self):
        d=audit(self.rows);self.assertEqual(d["cubes"],576)
        for k in ("word1","word2","word3","character_bag","position_shape","byte_length"):
            self.assertEqual(d["unmatched"][k],0,k)
        self.assertGreater(d["unmatched"]["word5"],0)
    def test_ceiling(self):
        x=cube_ceiling(self.test)
        self.assertEqual(x["binding"],[144,1152]);self.assertEqual(x["full"],[144,1152])
        self.assertEqual(x["label"],[704,1152]);self.assertEqual(x["roots"],[480,1152])
    def test_gold_and_edge_counts(self):
        s=score(self.test,{r["id"]:gold(r) for r in self.test})
        self.assertEqual(s["overall"]["full"],1152)
        self.assertEqual(s["cubes"],{"total":144,"all_full":144,"all_labels":144})
        for x in s["axis_pairs"].values():
            self.assertEqual(x["all"]["both_full"],576)
            self.assertEqual(x["label_changed"]["total"]+x["label_same"]["total"],576)
        self.assertEqual(s["bilingual"]["both_full"],576);self.assertEqual(s["wording"]["both_full"],576)
    def test_fixed_axes(self):
        for i,k in enumerate(AXES):
            def predict(r):
                f=list(r["flips"]);f[i]=0
                return mapped(r["direct_sign"],r["count_pair"],*f)
            s=score(self.test,{r["id"]:predict(r) for r in self.test})
            self.assertEqual(s["overall"]["full"],576)
            self.assertEqual(s["axis_pairs"][k]["all"]["both_full"],0)
            self.assertEqual(s["cubes"]["all_full"],0)
    def test_inverse_mutations(self):
        r=self.rows[0];f=self.stories[r["group_id"],r["language"]]
        for k,v in (("relevant_count",99),("audit_root","C" if r["audit_root"]=="B" else "B"),("label","bad")):
            other=dict(r,**{k:v})
            with self.assertRaises(ValueError):check(other,f)
        for i in (3,5,7):
            lines=r["prompt"].splitlines();lines[i+1]=lines[i]
            with self.assertRaises(ValueError):check(dict(r,prompt="\n".join(lines)),f)
    def test_invalid_outputs_and_missing(self):
        r=next(r for r in self.test if r["relevant_count"]==4)
        g=gold(r);self.assertTrue(valid(g))
        self.assertFalse(valid(dict(g,relevant_count=True)))
        self.assertFalse(valid(dict(g,aggregate_implication="undetermined")))
        self.assertFalse(valid(dict(g,for_roots=["A","A"])))
        self.assertFalse(valid(dict(g,for_roots=["C" if g["audit_root"]=="B" else "B"])))
        s=score(self.test,{})
        self.assertEqual(s["overall"]["present"],0);self.assertEqual(s["overall"]["full"],0)
        with self.assertRaises(ValueError):score(self.test,{"unknown":g})
    def test_json_duplicates(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/"pred.jsonl"
            for s in ('{"id":"abc","id":"def"}','{"id":"abc"}\n{"id":"abc"}'):
                p.write_text(s)
                with self.assertRaises(ValueError):readpred(p)
    def test_reproducible_gzip(self):
        paths=[ROOT/f"{s}.{l}.jsonl.gz" for s,l in product(SPLITS,LANGS)]
        before={p:hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}
        write(self.rows)
        self.assertEqual(before,{p:hashlib.sha256(p.read_bytes()).hexdigest() for p in paths})
        self.assertEqual({r["id"]:r for r in self.rows},{r["id"]:r for s in SPLITS for r in readrows(s)})
if __name__=="__main__":unittest.main()
