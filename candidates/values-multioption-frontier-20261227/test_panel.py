import unittest,random,re,json,itertools
from collections import Counter,defaultdict
from build import *
from oracle import oracle,extract
from score import score,parse
def aset(x):return set(x)-{"-"}
def rename(ans,order):
    mp={OPTIONS[old]:OPTIONS[new] for new,old in enumerate(order)}
    def conv(x):return "".join(sorted(mp[c] for c in x)) if x!="-" else "-"
    return {**{f:conv(v) for f,v in ans.items() if f not in ("fronts","dom")},"fronts":[conv(v) for v in ans["fronts"]],"dom":sorted(mp[x[0]]+">"+mp[x[2]] for x in ans["dom"])}
class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.data=make()
    def test_reproduce_unique_splits(self):
        seen=set();texts=set()
        for s,(p,k) in self.data.items():
            self.assertEqual(p,read(ROOT/f"{s}.jsonl.gz"));self.assertEqual(k,read(ROOT/f"{s}.key.ndjson.gz"))
            self.assertEqual(len(p),720);self.assertEqual(len({r["id"] for r in p}),720)
            self.assertEqual(len({r["prompt"] for r in p}),720)
            self.assertFalse(seen&{r["id"] for r in p});seen.update(r["id"] for r in p)
            self.assertFalse(texts&{r["prompt"] for r in p});texts.update(r["prompt"] for r in p)
        inv=[{x for g,s,pr,uk,en in STORIES if s==sp for t in (uk,en) for x in t[1]} for sp in ("dev","test")]
        self.assertFalse(inv[0]&inv[1])
    def test_inverse(self):
        for s,(p,k) in self.data.items():
            idx={r["id"]:r["prompt"] for r in p}
            for x in k:
                codes,a,q,l=extract(idx[x["id"]],x["language"],s)
                self.assertEqual((a,q),instance(x["pattern"],tuple(x["order"]),*x["flips"]))
                self.assertEqual(tuple(x["axis"]),l);self.assertEqual({**oracle(a,q,l),"live":[codes[h] for h in l]},x["answer"])
    def test_surface_blocks(self):
        for _,(p,k) in self.data.items():
            idx={r["id"]:r["prompt"] for r in p};g=defaultdict(list)
            for x in k:g[x["group"],x["language"],x["pattern"]].append(x)
            self.assertEqual(len(g),120)
            for rows in g.values():
                self.assertEqual(len(rows),6)
                self.assertEqual({tuple(x["axis"]) for x in rows},set(PAIRS))
                self.assertEqual(len({tuple(sorted(Counter(re.findall(r"\w+",idx[x["id"]].casefold())).items())) for x in rows}),1)
    def test_robust_not_possible_and_converse(self):
        a,q=instance(0);x=label(a,q,(0,1))
        self.assertEqual(x["fronts"],["B","C"])
        self.assertEqual(x["rf"],"ABC");self.assertEqual(x["pf"],"BC");self.assertEqual(x["cross"],"A");self.assertEqual(x["dom"],[])
        a,q=instance(1);x=label(a,q,(0,1))
        self.assertIn("A>B",x["dom"]);self.assertEqual(x["rf"],"A");self.assertIn("B",x["localonly"])
        a,q=instance(3);x=label(a,q,(0,2))
        self.assertEqual(x["g"],"A");self.assertEqual(x["rf"],"A");self.assertEqual(x["pf"],"BC");self.assertEqual(x["cross"],"A")
    def test_exhaustive_tiny(self):
        for rights in itertools.product((0,1),repeat=6):
            a=tuple(tuple((rights[2*i+w],)*2 for w in (0,1)) for i in range(3))
            for ratings in itertools.product((1,2),repeat=6):
                q=tuple(tuple((ratings[2*i+h//2],)*2 for h in ALL) for i in range(3))
                self.assertEqual(label(a,q,(0,2)),oracle(a,q,(0,2)))
    def test_random_general_n_and_refine(self):
        rnd=random.Random(20261227)
        subs=[v for n in range(1,5) for v in itertools.combinations(ALL,n)]
        for n in (3,4,5):
            opts="ABCDE"[:n]
            for j in range(256):
                a=tuple(tuple(tuple(rnd.randrange(2) for _ in (0,1)) for w in (0,1)) for i in range(n))
                q=tuple(tuple(tuple(rnd.randrange(1,5) for _ in (0,1)) for h in ALL) for i in range(n))
                vals={s:label(a,q,s,opts) for s in subs}
                for s,x in vals.items():
                    self.assertEqual(x,oracle(a,q,s,opts))
                    t={f:aset(x[f]) for f in ("g","p","nf","pf","rf","cross","localonly")}
                    self.assertTrue(t["nf"]<=t["rf"]<=t["g"]<=t["p"])
                    self.assertTrue(t["nf"]<=t["pf"]<=t["p"])
                    self.assertEqual(t["cross"],t["rf"]-t["pf"]);self.assertEqual(t["localonly"],t["pf"]-t["rf"])
                    rr={(e[0],e[2]) for e in x["dom"]}
                    self.assertEqual(set(),{(i,j) for i,j in rr if (j,i) in rr})
                    self.assertTrue(all((i,k) in rr for i,j in rr for j2,k in rr if j==j2))
                    for ss,y in vals.items():
                        if set(ss)<=set(s):
                            self.assertTrue(t["g"]<=aset(y["g"]) and aset(y["p"])<=t["p"])
                            self.assertTrue(t["nf"]<=aset(y["nf"]) and aset(y["pf"])<=t["pf"])
    def test_permutations_and_rescaling(self):
        for n in range(len(PATTERNS)):
            a,q=instance(n)
            for order in itertools.permutations(range(3)):
                for p,w,c in itertools.product((0,1),repeat=3):
                    aa,qq=instance(n,order,p,w,c);qq=tuple(tuple(tuple(3*v**3+11 for v in z) for z in d) for d in qq)
                    for live in PAIRS:
                        ren=tuple(2*((h//2)^w)+((h%2)^c) for h in live)
                        x=rename(label(a,q,live),order)
                        # Front array is ordered by live code, so permute it too.
                        x["fronts"]=[x["fronts"][i] for i in sorted(range(2),key=lambda i:ren[i])]
                        self.assertEqual(label(aa,qq,ren),x)
    def test_strict_score(self):
        for _,(p,k) in self.data.items():
            gold=[dict(id=x["id"],raw=json.dumps(x["answer"])) for x in k]
            self.assertEqual(score(k,gold)["all"]["joint"],720)
            with self.assertRaises(ValueError):score(k,gold[:-1])
            with self.assertRaises(ValueError):score(k,gold+[gold[0]])
            for bad in ("{}",gold[0]["raw"]+"\nB",gold[0]["raw"][:-1]+',"g":"A"}',"[]"):self.assertIsNone(parse(bad,k[0]["codes"]))
if __name__=="__main__":unittest.main()
