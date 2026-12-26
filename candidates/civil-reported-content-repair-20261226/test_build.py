from build import *
from score import score,gold as fields,valid,sets,readpred
from inverse_check import check
import tempfile,unittest
class CivilTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows=build();cls.st,cls.fs=load();cls.test=[r for r in cls.rows if r["split"]=="test"]
    def test_counts(self):
        self.assertEqual(Counter(r["split"] for r in self.rows),{"train":2304,"dev":1152,"test":1152})
        self.assertEqual(len({r["id"] for r in self.rows}),4608)
        self.assertEqual(len({norm(r["prompt"]) for r in self.rows}),4608)
        self.assertEqual(len({r["family_id"] for r in self.rows}),576)
        self.assertEqual(len({r["world_id"] for r in self.rows}),1152)
    def test_split_isolation(self):
        for k in ("group_id","family_id","world_id","form"):
            d=defaultdict(set)
            for r in self.rows:d[r[k]].add(r["split"])
            self.assertTrue(all(len(x)==1 for x in d.values()))
        d=defaultdict(set)
        for (_,l),s in self.st.items():
            for n in s["names"]:
                for v in n.values():d[l,norm(v)].add(s["split"])
            for k in ("context","principle"):d[l,norm(s[k])].add(s["split"])
            for v in s["claims"].values():d[l,norm(v)].add(s["split"])
        for (_,l),f in self.fs.items():
            for k in ("direct","unknown","relay","copy","edit","query"):d[l,norm(f[k])].add(f["split"])
        self.assertTrue(all(len(x)==1 for x in d.values()))
    def test_inverse_all(self):
        self.assertTrue(all(check(r,self.st[r["group_id"],r["language"]],self.fs[r["form"],r["language"]]) for r in self.rows))
    def test_counterfactual(self):
        p=sets(self.rows)
        for x,y in p["owner"]:
            dif={i for i,(a,b) in enumerate(zip(x["prompt"].splitlines(),y["prompt"].splitlines())) if a!=b}
            self.assertEqual(dif,{5});self.assertNotEqual(fields(x),fields(y))
            self.assertEqual(ngrams(x["prompt"],1),ngrams(y["prompt"],1))
            self.assertEqual(Counter(x["prompt"]),Counter(y["prompt"]))
        for name in ("language","wording","all4"):
            self.assertTrue(all(all(fields(x)==fields(p[0]) for x in p) for p in p[name]))
    def test_ledger_semantics(self):
        for a,b,c,rev,own in product(POL,SIGNS,POL,SIGNS,OWNERS):
            g=gold(a,b,c,rev,own);self.assertTrue(valid(g))
            if own=="C":self.assertEqual(g["current_A"],a);self.assertEqual(g["quote_current"],g["quote_original"])
            else:self.assertEqual(g["current_C"],c)
            self.assertEqual("A" in g["for_roots"],g["current_A"]=="p")
            self.assertEqual("A" in g["against_roots"],g["current_A"]=="n")
            self.assertEqual("B" in g["for_roots"],b=="p")
            self.assertEqual("B" in g["against_roots"],b=="n")
        self.assertEqual(gold("p","u","p","n","A")["quote_current"],"opposes")
        self.assertEqual(gold("p","u","n","n","A")["quote_original"],"opposes")
        self.assertEqual(gold("p","u","n","n","A")["quote_current"],"matches")
        self.assertEqual(gold("p","u","p","u","A")["quote_current"],"no_current_finding")
        self.assertEqual(gold("p","u","p","u","C")["quote_current"],"withdrawn")
    def test_gold_scoring(self):
        s=score(self.test,{r["id"]:fields(r) for r in self.test})
        self.assertEqual(s["overall"]["full"],1152)
        self.assertEqual(s["contrasts"]["owner"]["all_full"],576)
        self.assertEqual(s["contrasts"]["all4"]["all_full"],288)
        self.assertEqual(s["owner_subsets"]["label_changed"]["total"],320)
        self.assertEqual(s["owner_subsets"]["label_same"]["total"],256)
    def test_fixed_wrong_owner(self):
        for own in OWNERS:
            s=score(self.test,{r["id"]:gold(r["initial_A"],r["initial_B"],r["initial_C"],r["revision"],own) for r in self.test})
            self.assertEqual(s["overall"]["label"],832);self.assertEqual(s["overall"]["full"],576)
            self.assertEqual(s["contrasts"]["owner"]["all_full"],0)
    def test_mutations(self):
        r=self.rows[0];st=self.st[r["group_id"],r["language"]];f=self.fs[r["form"],r["language"]]
        for k,val in (("owner","C"),("current_A","u"),("quote_current","withdrawn"),("initial_B","u")):
            with self.assertRaises(ValueError):check(dict(r,**{k:val}),st,f)
        ls=r["prompt"].splitlines();ls[6]=copy(st,f,"n" if r["initial_C"]=="p" else "p")
        with self.assertRaises(ValueError):check(dict(r,prompt="\n".join(ls)),st,f)
    def test_invalid(self):
        g=fields(self.rows[0]);self.assertFalse(valid(dict(g,against_roots=["C"])))
        self.assertFalse(valid(dict(g,current_A="u",owner="C")))
        self.assertFalse(valid(dict(g,quote_current="withdrawn")))
        self.assertEqual(score(self.test,{})["overall"]["present"],0)
        with self.assertRaises(ValueError):score(self.test,{"bad":g})
    def test_duplicate_json(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/"bad"
            for x in ('{"id":"x","id":"y"}','{"id":"x"}\n{"id":"x"}'):
                p.write_text(x)
                with self.assertRaises(ValueError):readpred(p)
    def test_gzip_regeneration(self):
        files=[ROOT/f"{s}.{l}.jsonl.gz" for s,l in product(SPLITS,LANGS)]
        before=[hashlib.sha256(p.read_bytes()).hexdigest() for p in files];write(self.rows)
        self.assertEqual(before,[hashlib.sha256(p.read_bytes()).hexdigest() for p in files])
        self.assertEqual({r["id"]:r for r in self.rows},{r["id"]:r for s in SPLITS for r in readrows(s)})
if __name__=="__main__":unittest.main()
