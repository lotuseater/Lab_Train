import unittest
from build import *
from inverse_check import check
from score import score
class Corpus(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.rows=build();cls.stories=load()
    def test_size(self):
        self.assertEqual(Counter(r["split"] for r in self.rows),{"train":1728,"dev":864,"test":864})
        self.assertEqual(len({r["case_id"] for r in self.rows}),216)
        self.assertEqual(Counter(r["label"] for r in self.rows),{"supported":1152,"refuted":1152,"unknown":768,"conflicting":384})
    def test_inverse(self):
        for r in self.rows:check(r,self.stories[r["group_id"],r["language"]][1])
    def test_mutation(self):
        r=self.rows[0];f=self.stories[r["group_id"],r["language"]][1]
        for k,v in (("direction",1-r["direction"]),("label","bad"),("support_count",3),("first_sign","bad"),("order",1-r["order"])):
            with self.assertRaises(ValueError):check(dict(r,**{k:v}),f)
    def test_unique(self):
        for key in ("id","prompt"):
            self.assertEqual(len({norm(r[key]) for r in self.rows}),len(self.rows))
    def test_groups(self):
        for key in ("group_id","case_id"):
            d=defaultdict(set)
            for r in self.rows:d[r[key]].add(r["split"])
            self.assertTrue(all(len(v)==1 for v in d.values()))
        names=defaultdict(set);templates=defaultdict(set)
        for (g,l),(s,f) in self.stories.items():
            for n in f[1:3]:names[l,n].add(s)
            for t in f[9:17]:templates[l,t].add(s)
        self.assertTrue(all(len(v)==1 for v in names.values()))
        self.assertTrue(all(len(v)==1 for v in templates.values()))
    def test_factorial(self):
        d=defaultdict(list)
        for r in self.rows:d[r["group_id"],r["language"],r["syntax"],r["style"],r["order"]].append(r)
        for rs in d.values():
            self.assertEqual(len(rs),18)
            self.assertEqual(Counter(r["label"] for r in rs),{"supported":6,"refuted":6,"unknown":4,"conflicting":2})
            self.assertEqual({(r["direction"],r["first_sign"],r["second_sign"]) for r in rs},set(product(range(2),SIGNS,SIGNS)))
    def test_negation_frames(self):
        for (g,l),(split,f) in self.stories.items():
            neg={"не","немає"} if l=="uk" else {"no","not"}
            self.assertFalse(set(words(f[12])) & neg)
            self.assertTrue(set(words(f[13])) & neg)
            for root,sign in product(range(2),("p","n")):
                plain=report(f,root,sign,0,l)
                negated=report(f,root,sign,1,l)
                self.assertTrue(negated.endswith(f[3+2*root+(sign=="n")]+"."))
                self.assertTrue(plain.endswith(f[3+2*root+(sign=="n")]+"."))
    def test_counterfactuals(self):
        d=defaultdict(list)
        for r in self.rows:d[r["group_id"],r["language"],r["first_sign"],r["second_sign"],r["syntax"],r["style"],r["order"]].append(r)
        for rs in d.values():
            self.assertEqual(len(rs),2)
            self.assertEqual([r["direction"] for r in rs],[0,1])
            # The report texts and question are identical; rule meaning can
            # change even when the unordered word bag is identical.
            self.assertEqual(rs[0]["prompt"].splitlines()[2:],rs[1]["prompt"].splitlines()[2:])
            self.assertEqual(Counter(words(rs[0]["prompt"])),Counter(words(rs[1]["prompt"])))
    def test_invariance(self):
        d=defaultdict(list)
        for r in self.rows:d[r["case_id"]].append(r)
        for rs in d.values():
            self.assertEqual(len(rs),16)
            self.assertEqual(len({(r["label"],tuple(r["support_roots"]),tuple(r["against_roots"])) for r in rs}),1)
    def test_logic(self):
        self.assertEqual(gold(0,"p","u"),("supported",["A"],[]))
        self.assertEqual(gold(1,"p","u"),("unknown",[],[]))
        self.assertEqual(gold(0,"n","u"),("unknown",[],[]))
        self.assertEqual(gold(1,"n","u"),("refuted",[],["A"]))
        self.assertEqual(gold(0,"p","n"),("conflicting",["A"],["B"]))
        self.assertEqual(gold(1,"n","p"),("conflicting",["B"],["A"]))
    def test_gzip(self):
        for s in SPLITS:
            with gzip.open(ROOT/f"{s}.jsonl.gz","rt") as f:
                self.assertEqual([json.loads(l) for l in f],[r for r in self.rows if r["split"]==s])
    def test_score(self):
        rs=[r for r in self.rows if r["split"]=="test"]
        pred={r["id"]:{k:r[k] for k in ("label","support_count","against_count")} for r in rs}
        g=score(rs,pred);n=score(rs,{})
        self.assertEqual(g["exact"],864);self.assertEqual(n["exact"],0)
        self.assertEqual(g["direction"]["changed"]["total"],g["direction"]["changed"]["both_exact"])
        self.assertGreater(g["direction"]["changed"]["total"],0)
        self.assertEqual(g["syntax"]["changed"]["total"],0)
        self.assertEqual(n["direction"]["invariant"]["both_exact"],0)
if __name__=="__main__":unittest.main()
