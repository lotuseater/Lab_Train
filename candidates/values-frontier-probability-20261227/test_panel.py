import unittest,random,itertools,json,re
from collections import Counter,defaultdict
from fractions import Fraction
from build import *
from oracle import extract,oracle
from score import parse,score
def aset(x):return set(x)-{"-"}
class Test(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.data=make()
    def test_serialized(self):
        ids=set();texts=set();groups=set()
        for s,(rows,keys) in self.data.items():
            self.assertEqual(rows,read(ROOT/f"{s}.jsonl.gz"))
            self.assertEqual(keys,read(ROOT/f"{s}.key.ndjson.gz"))
            self.assertEqual(len(rows),672)
            idx={r["id"]:r["prompt"] for r in rows}
            self.assertEqual(len(idx),672);self.assertFalse(ids&set(idx));ids|=set(idx)
            self.assertEqual(len(set(idx.values())),672);self.assertFalse(texts&set(idx.values()));texts|=set(idx.values())
            gg={k["group"] for k in keys};self.assertFalse(groups&gg);groups|=gg
            self.assertEqual({(k["n"],k["m"]) for k in keys},{shape(s)})
            for k in keys:
                a,q,w=extract(idx[k["id"]],s,k["language"],k["n"],k["m"])
                self.assertEqual((a,q),table(s,k["group"],k["instance"]))
                self.assertEqual(w,[*variants(k["m"]),None][k["variant"]])
                self.assertEqual(oracle(a,q,w),k["answer"])
    def test_blocks_and_translation(self):
        for s,(rows,keys) in self.data.items():
            idx={r["id"]:r["prompt"] for r in rows};b=defaultdict(list);t=defaultdict(list)
            for k in keys:
                b[k["group"],k["instance"],k["language"]].append(k)
                t[k["group"],k["instance"],k["variant"]].append(k)
            self.assertEqual(len(b),96)
            for block in b.values():
                self.assertEqual({k["variant"] for k in block},set(range(7)))
                w=[k for k in block if k["known"]]
                self.assertEqual(len({tuple(sorted(Counter(re.findall(r"\w+",idx[k["id"]].casefold())).items())) for k in w}),1)
                self.assertEqual(len({tuple(k["answer"][f] for f in ("g","p","nf","pf","rf")) for k in block}),1)
            for pair in t.values():
                self.assertEqual(len(pair),2);self.assertEqual(pair[0]["answer"],pair[1]["answer"])
    def test_event_properties(self):
        for s,(rows,keys) in self.data.items():
            for k in keys:
                a=k["answer"]
                self.assertTrue(aset(a["nf"])<=aset(a["rf"])<=aset(a["g"])<=aset(a["p"]))
                self.assertTrue(aset(a["nf"])<=aset(a["pf"])<=aset(a["p"]))
                for j,o in enumerate("ABCDE"[:k["n"]]):
                    e,f=(tuple(map(Fraction,a[key][j])) for key in ("elig","front"))
                    self.assertTrue(f[0]<=e[0] and f[1]<=e[1])
                    self.assertEqual(e[0]==1,o in a["g"]);self.assertEqual(e[1]>0,o in a["p"])
                    self.assertEqual(f[0]==1,o in a["nf"]);self.assertEqual(f[1]>0,o in a["pf"])
    def test_held_structure(self):
        for s,(rows,keys) in self.data.items():
            if s!="test":continue
            targeted=[k for k in keys if k["instance"]==0]
            self.assertEqual(len(targeted),84)
            for k in targeted:
                a=k["answer"]
                self.assertEqual(len(aset(a["rf"])-aset(a["pf"])),1)
                self.assertEqual(a["g"],"ABCDE")
                self.assertEqual(a["rf"],"ABCDE")
    def test_exhaustive_tiny(self):
        # 2 hypotheses, 3 alternatives, binary access & common ordinal quality.
        for b in itertools.product((0,1),repeat=6):
            a=tuple(tuple((b[3*h+x],)*3 for x in range(3)) for h in range(2))
            for v in itertools.product((1,2),repeat=6):
                q=tuple(tuple((v[3*h+x],)*3 for x in range(3)) for h in range(2))
                for w in ((1,4),None):
                    self.assertEqual(answer(a,q,w),oracle(a,q,w))
    def test_random_general(self):
        rng=random.Random(27122026)
        for n,m in ((3,2),(4,3),(5,5),(5,6)):
            for _ in range(128):
                a=tuple(tuple(tuple(rng.randrange(2) for _ in range(3)) for x in range(n)) for h in range(m))
                q=tuple(tuple(tuple(rng.randrange(1,5) for _ in range(3)) for x in range(n)) for h in range(m))
                w=tuple(rng.randrange(1,9) for _ in range(m))
                x=answer(a,q,w);u=answer(a,q,None)
                self.assertEqual(x,oracle(a,q,w));self.assertEqual(u,oracle(a,q,None))
                self.assertEqual(x,answer(a,q,tuple(17*v for v in w)))
                order=rng.sample(range(m),m)
                self.assertEqual(x,answer(tuple(a[h] for h in order),tuple(q[h] for h in order),tuple(w[h] for h in order)))
                for f in ("elig","front"):
                    for p,b in zip(x[f],u[f]):
                        self.assertTrue(Fraction(b[0])<=Fraction(p[0])<=Fraction(b[1]))
    def test_compromise_and_unknown(self):
        a=(((1,1,1),)*3,)*2;q=(((2,2,2),(4,4,4),(1,1,1)),((2,2,2),(1,1,1),(4,4,4)))
        r=answer(a,q,(1,3))
        self.assertEqual((r["rf"],r["pf"]),("ABC","BC"))
        self.assertEqual(r["front"],[["0","0"],["1/4","1/4"],["3/4","3/4"]])
        self.assertEqual(answer(a,q,None)["front"],[["0","0"],["0","1"],["0","1"]])
    def test_score_and_proper_regret(self):
        for _,(_,k) in self.data.items():
            gold=[dict(id=x["id"],raw=json.dumps(x["answer"])) for x in k]
            r=score(k,gold)["all"];self.assertEqual(r["joint"],672);self.assertEqual(r["point_coverage"],1);self.assertEqual(r["mean_brier_excess_conditional"],0)
            with self.assertRaises(ValueError):score(k,gold[:-1])
            with self.assertRaises(ValueError):score(k,gold+[gold[0]])
            a=json.loads(gold[0]["raw"]);a["elig"][0]=["2/4","1"];self.assertIsNone(parse(json.dumps(a),k[0]["n"]))
            a=json.loads(gold[0]["raw"]);a["front"][0]=["1","0"];self.assertIsNone(parse(json.dumps(a),k[0]["n"]))
            self.assertIsNone(parse(gold[0]["raw"]+" text",k[0]["n"]))
        k={"id":"one","n":1,"language":"en","group":"synthetic","known":True,"answer":dict(g="-",p="A",nf="-",pf="A",rf="-",elig=[["1/4","1/4"]],front=[["1/4","1/4"]])}
        pred={**k["answer"],"elig":[["3/4","3/4"]],"front":[["3/4","3/4"]]}
        v=score([k],[dict(id="one",raw=json.dumps(pred))])["all"]
        self.assertEqual(v["mean_brier_excess_conditional"],.25)
        self.assertEqual(v["mean_expected_brier_conditional"],.4375)
if __name__=="__main__":unittest.main()
