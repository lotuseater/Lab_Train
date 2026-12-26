import unittest
from collections import Counter
from itertools import product
from panel import *
from score import score,parse
from controls import predict
class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rs,cls.edges,cls.mult=build_panel();cls.by={r["id"]:r for r in cls.rs}
    def test_counts(self):
        self.assertEqual((len(self.rs),len(self.edges),sum(self.mult.values())),(20736,74880,55872))
        self.assertEqual(len({r["prompt"] for r in self.rs}),20736)
        self.assertEqual(Counter(r["language"] for r in self.rs),{"en":10368,"uk":10368})
        self.assertEqual(Counter(x[0] for x in self.edges),{"reveal":33408,"foil":20736,"orientation":10368,"language":10368})
    def test_unresolved_hidden(self):
        rr=[r for r in self.rs if r["states"]==(STATUS,STATUS)]
        self.assertEqual(len(rr),576);self.assertEqual({r["answer"] for r in rr},{"U U U"})
        self.assertEqual({self.mult[r["id"]] for r in rr},{12})
    def test_semantics(self):
        for op,a,b in product(("+","-","*"),(NA,HIDDEN,STATUS,-2,-1,0,1,2),(NA,HIDDEN,STATUS,-2,-1,0,1,2)):
            self.assertEqual(exact(op,a,b),witnesses(op,a,b))
        self.assertEqual(exact("*",0,HIDDEN),(0,U,0))
        self.assertEqual(exact("*",0,STATUS),(0,U,U))
        self.assertEqual(exact("*",0,NA),(0,NA,NA))
        self.assertEqual(exact("+",STATUS,NA),(U,NA,NA))
    def test_gold(self):
        s=score(self.rs,self.edges,{r["id"]:r["answer"] for r in self.rs})
        self.assertEqual(s["counts"]["all"]["joint"],20736)
        for t in ("foil","reveal","orientation","language"):self.assertEqual(s["pairs"][t]["pairs"],s["pairs"][t]["joint_endpoints"])
    def test_no_latent_leak(self):
        for r in self.rs:
            # Each prompt has a single label, result never comes from hidden original value.
            a,b=r["ordered"];self.assertEqual(tuple(parse(r["answer"])),exact(r["op"],a,b))
            self.assertNotIn("latent",r)
    def test_gold_monotone(self):
        for t,i,j in self.edges:
            a,b=parse(self.by[i]["answer"]),parse(self.by[j]["answer"])
            if t=="reveal":self.assertTrue(all(x==U or x==y for x,y in zip(a,b)))
            if t in ("foil","language"):self.assertEqual(a,b)
    def test_independent_source(self):
        for t,i,j in self.edges:
            if t=="foil":
                self.assertEqual(self.by[i]["states"],self.by[j]["states"])
                self.assertNotEqual(self.by[i]["foilcase"],self.by[j]["foilcase"])
    def test_false_resolution(self):
        s=score(self.rs,self.edges,{r["id"]:predict(r,"unresolved_as_undefined") for r in self.rs})
        g=s["counts"]["all"];self.assertEqual(g["result_false_resolution_undefined"],g["result_unresolved_gold"])
        self.assertEqual(g["result_undefined_as_unresolved"],0)
    def test_false_abstention(self):
        s=score(self.rs,self.edges,{r["id"]:predict(r,"compute_only_if_values_known") for r in self.rs})
        self.assertGreater(s["counts"]["all"]["result_false_unresolved"],0)
    def test_parse(self):
        from score import BAD
        self.assertEqual(parse("U ? -2"),(U,NA,-2));self.assertEqual(parse("unknown"),(BAD,)*3)
        self.assertEqual(parse("0 bad ?"),(0,BAD,NA))
    def test_coverage(self):
        p={r["id"]:r["answer"] for r in self.rs};p.pop(next(iter(p)))
        with self.assertRaises(ValueError):score(self.rs,self.edges,p)
    def test_bad_prompt(self):
        _,st,f=source();p=self.rs[0]["prompt"].splitlines();p[2]=p[2].replace("«","«foreign-",1)
        with self.assertRaises(ValueError):parse_prompt("\n".join(p),st,f)
    def test_export_ids(self):
        self.assertTrue(all(r["id"]=="chad-"+hashlib.sha256(r["prompt"].encode()).hexdigest() for r in self.rs))
if __name__=="__main__":unittest.main()
