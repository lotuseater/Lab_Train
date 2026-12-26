from build import *
from inverse_check import check
from score import score,gold as fields,valid,readpred,pair_sets
import tempfile,unittest
class CorpusTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows=build();cls.stories,cls.forms=load();cls.test=[r for r in cls.rows if r["split"]=="test"]
    def test_counts(self):
        self.assertEqual(Counter(r["split"] for r in self.rows),{"train":1152,"dev":576,"test":576})
        self.assertEqual(len({r["world_id"] for r in self.rows}),144)
        self.assertEqual(len({r["case_id"] for r in self.rows}),288)
        self.assertEqual(len({r["id"] for r in self.rows}),2304)
        self.assertEqual(len({norm(r["prompt"]) for r in self.rows}),2304)
    def test_split_isolation(self):
        for k in ("world_id","case_id","group_id","form"):
            d=defaultdict(set)
            for r in self.rows:d[r[k]].add(r["split"])
            self.assertTrue(all(len(x)==1 for x in d.values()),k)
        d=defaultdict(set)
        for (_,l),s in self.stories.items():
            for n in s["names"]:
                for v in n.values():d[l,norm(v)].add(s["split"])
            for k in ("context","relay","principle"):d[l,norm(s[k])].add(s["split"])
            for v in s["claims"].values():d[l,norm(v)].add(s["split"])
        for (_,l),f in self.forms.items():
            for k in ("yes","no"):d[l,norm(f[k])].add(f["split"])
        self.assertTrue(all(len(x)==1 for x in d.values()))
    def test_inverse_all(self):
        self.assertTrue(all(check(r,self.stories[r["group_id"],r["language"]],self.forms[r["form"],r["language"]]) for r in self.rows))
    def test_typed_semantics(self):
        for a,b,q in product(SIGNS,SIGNS,POL):
            g=gold(a,b,q);self.assertTrue(valid(g))
            h=gold(a,b,"n" if q=="p" else "p")
            self.assertEqual(g["for_roots"],h["against_roots"])
            self.assertEqual(g["against_roots"],h["for_roots"])
            self.assertEqual(g["unresolved_roots"],h["unresolved_roots"])
        self.assertEqual(gold("u","u","p")["label"],"unknown")
        self.assertEqual(gold("n","u","p")["label"],"refuted")
        self.assertEqual(gold("p","n","p")["label"],"conflicting")
    def test_contrast_locality(self):
        for k,ps in pair_sets(self.rows).items():
            for x,y in ps:
                xs,ys=x["prompt"].splitlines(),y["prompt"].splitlines()
                dif={i for i,(a,b) in enumerate(zip(xs,ys)) if a!=b}
                if k=="query_sign":self.assertEqual(dif,{5})
                elif k=="order":self.assertEqual(dif,{2,3});self.assertEqual(xs[2:4],ys[2:4][::-1])
                elif k=="style":self.assertEqual(dif,{2,3})
                elif k.startswith("source"):
                    root=k[7]
                    self.assertEqual(dif,{next(i for i in (2,3) if xs[i].startswith(root+": "))})
                if k in ("language","style","order") or k=="query_sign" and x["signs"]==["u","u"]:self.assertEqual(fields(x),fields(y))
                else:self.assertNotEqual(fields(x),fields(y))
    def test_positive_negative_unigram(self):
        for k,ps in pair_sets(self.rows).items():
            if k in ("source_A_pn","source_B_pn"):
                self.assertTrue(all(grams(x["prompt"],1)==grams(y["prompt"],1) for x,y in ps),k)
    def test_gold_score(self):
        s=score(self.test,{r["id"]:fields(r) for r in self.test})
        self.assertEqual(s["overall"]["full"],576);self.assertEqual(s["variants"]["both_full"],72)
        for k,x in s["contrasts"].items():
            self.assertEqual(x["all"]["both_full"],x["all"]["total"])
            self.assertEqual(x["label_changed"]["total"]+x["label_same"]["total"],x["all"]["total"])
    def test_failure_controls(self):
        # False denial: misread nonassertion as explicit negation of P.
        s=score(self.test,{r["id"]:gold(*["n" if x=="u" else x for x in r["signs"]],r["query_sign"]) for r in self.test})
        self.assertEqual(s["overall"]["full"],256)
        for k in ("source_A_nu","source_B_nu"):self.assertEqual(s["contrasts"][k]["all"]["both_full"],0)
        # Ignore negative query: absolute P instead of relative query.
        s=score(self.test,{r["id"]:gold(*r["signs"],"p") for r in self.test})
        self.assertEqual(s["overall"]["full"],320)
    def test_bad_records(self):
        r=self.rows[0];st=self.stories[r["group_id"],r["language"]];f=self.forms[r["form"],r["language"]]
        for rr in (dict(r,label="unknown"),dict(r,query_sign="n"),dict(r,order=1),dict(r,signs=["u","u"])):
            with self.assertRaises(ValueError):check(rr,st,f)
        lines=r["prompt"].splitlines();lines[3]=lines[2]
        with self.assertRaises(ValueError):check(dict(r,prompt="\n".join(lines)),st,f)
        self.assertFalse(valid(dict(fields(r),for_roots=["A","A"])))
        self.assertFalse(valid(dict(fields(r),unresolved_roots=["C"])))
        self.assertEqual(score(self.test,{})["overall"]["present"],0)
        with self.assertRaises(ValueError):score(self.test,{"not-id":fields(r)})
    def test_duplicate_json(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/"bad"
            for x in ('{"id":"x","id":"y"}','{"id":"x"}\n{"id":"x"}'):
                p.write_text(x)
                with self.assertRaises(ValueError):readpred(p)
    def test_reproducibility(self):
        paths=[ROOT/f"{s}.{l}.jsonl.gz" for s,l in product(SPLITS,LANGS)]
        before={p:hashlib.sha256(p.read_bytes()).hexdigest() for p in paths};write(self.rows)
        self.assertEqual(before,{p:hashlib.sha256(p.read_bytes()).hexdigest() for p in paths})
        self.assertEqual({r["id"]:r for r in self.rows},{r["id"]:r for s in SPLITS for r in readrows(s)})
if __name__=="__main__":unittest.main()
