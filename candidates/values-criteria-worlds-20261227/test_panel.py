import itertools,json,re,random,unittest
from collections import Counter,defaultdict
from build import *
from oracle import extract,oracle
from score import parse,score
def aset(x):return set(x)-{"-"}
def swap(x):return {f:{"A":"B","B":"A"}.get(v,v) for f,v in x.items()}
class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.data=make()
    def test_reproduce_disjoint(self):
        ids=set();text=set()
        for s,(p,k) in self.data.items():
            self.assertEqual(p,read(ROOT/f"{s}.jsonl.gz"));self.assertEqual(k,read(ROOT/f"{s}.key.ndjson.gz"))
            self.assertEqual(len(p),720)
            self.assertEqual(len({x["id"] for x in p}),720);self.assertEqual(len({x["prompt"] for x in p}),720)
            self.assertFalse(ids&{x["id"] for x in p});ids.update(x["id"] for x in p)
            self.assertFalse(text&{x["prompt"] for x in p});text.update(x["prompt"] for x in p)
        inv=[{name for g,s,pr,uk,en in STORIES if s==sp for t in (uk,en) for name in t[1]} for sp in ("dev","test")]
        self.assertFalse(inv[0]&inv[1])
    def test_independent_reader(self):
        for s,(p,k) in self.data.items():
            idx={x["id"]:x["prompt"] for x in p}
            for x in k:
                codes,a,q,l=extract(idx[x["id"]],x["language"],s)
                self.assertEqual((a,q),instance(x["pattern"],*x["flips"]))
                self.assertEqual(l,tuple(x["axis"]))
                ans={**oracle(a,q,l),"live":[codes[i] for i in l]}
                self.assertEqual(ans,x["answer"])
    def test_surface_matched(self):
        for _,(p,k) in self.data.items():
            idx={x["id"]:x["prompt"] for x in p};g=defaultdict(list)
            for x in k:g[x["group"],x["language"],x["pattern"]].append(x)
            self.assertEqual(len(g),120)
            for rows in g.values():
                self.assertEqual(len(rows),6)
                self.assertEqual({tuple(x["axis"]) for x in rows},set(PAIRS))
                self.assertEqual(len({tuple(sorted(Counter(re.findall(r"\w+",idx[x["id"]].casefold())).items())) for x in rows}),1)
    def test_marginal_counterexample(self):
        a,q=instance(0)
        left=(0,3);right=(1,2)
        self.assertEqual({h//2 for h in left},{h//2 for h in right});self.assertEqual({h%2 for h in left},{h%2 for h in right})
        self.assertEqual(label(a,q,left)["nf"],"A");self.assertEqual(label(a,q,right)["nf"],"B")
        self.assertEqual(label(a,q,left)["rf"],"A");self.assertEqual(label(a,q,right)["rf"],"B")
        self.assertEqual(label(a,q,ALL)["nf"],"-")
        self.assertEqual(label(a,q,ALL)["rf"],"AB")
    def test_three_frontiers_distinct(self):
        a,q=instance(4)
        self.assertEqual(label(a,q,(0,2)),dict(g="A",p="AB",nf="-",pf="AB",rf="A"))
    def test_random_and_refinement(self):
        r=random.Random(20261227);subsets=[x for n in range(1,5) for x in itertools.combinations(ALL,n)]
        for _ in range(512):
            a=tuple(tuple(tuple(r.randrange(2) for j in (0,1)) for w in (0,1)) for i in (0,1))
            q=tuple(tuple(tuple(r.randrange(1,5) for j in (0,1)) for h in ALL) for i in (0,1))
            values={s:label(a,q,s) for s in subsets}
            for s,x in values.items():
                self.assertEqual(x,oracle(a,q,s))
                z={f:aset(v) for f,v in x.items()}
                self.assertTrue(z["nf"]<=z["rf"]<=z["g"]<=z["p"])
                self.assertTrue(z["nf"]<=z["pf"]<=z["p"])
                self.assertTrue(z["rf"]<=z["pf"]) # two-option property only
                for t,y in values.items():
                    if set(t)<=set(s):
                        self.assertTrue(z["g"]<=aset(y["g"]) and aset(y["p"])<=z["p"])
                        self.assertTrue(z["nf"]<=aset(y["nf"]) and aset(y["pf"])<=z["pf"])
    def test_equivariance(self):
        for n in range(len(PATTERNS)):
            a,q=instance(n)
            for p,o,w,c in itertools.product((0,1),repeat=4):
                aa,qq=instance(n,p,o,w,c)
                qq=tuple(tuple(tuple(9*v**3+4 for v in row) for row in d) for d in qq)
                for live in PAIRS:
                    renamed=tuple(2*((h//2)^w)+((h%2)^c) for h in live)
                    x=label(a,q,live)
                    self.assertEqual(label(aa,qq,renamed),swap(x) if o else x)
    def test_scorer(self):
        for _,(p,k) in self.data.items():
            pred=[dict(id=x["id"],raw=json.dumps(x["answer"])) for x in k]
            self.assertEqual(score(k,pred)["all"]["joint"],720)
            with self.assertRaises(ValueError):score(k,pred[:-1])
            with self.assertRaises(ValueError):score(k,pred+[pred[0]])
            for bad in ("{}",pred[0]["raw"]+"\nAB",pred[0]["raw"][:-1]+',"g":"A"}',"[]"):self.assertIsNone(parse(bad,k[0]["codes"]))
if __name__=="__main__":unittest.main()
