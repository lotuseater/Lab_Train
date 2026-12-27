import unittest,random,itertools,json,re
from collections import Counter,defaultdict
from build import *
from oracle import oracle,extract
from score import parse,score
def S(v):return set(v)-{"-"}
class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.data=make()
    def test_serialized(self):
        seen=set();texts=set();groups=set()
        for s,(r,k) in self.data.items():
            self.assertEqual(r,read(ROOT/f"{s}.jsonl.gz"));self.assertEqual(k,read(ROOT/f"{s}.key.ndjson.gz"))
            idx={x["id"]:x["prompt"] for x in r};self.assertEqual(len(k),576);self.assertEqual(len(idx),576)
            self.assertFalse(seen&set(idx));seen|=set(idx);self.assertEqual(len(set(idx.values())),576);self.assertFalse(texts&set(idx.values()));texts|=set(idx.values())
            gg={x["group"] for x in k};self.assertFalse(groups&gg);groups|=gg
            for x in k:
                pri,rs,a,q=extract(idx[x["id"]],s,x["language"],x["n"]);p,l,A,Q=base(s,x["group"],x["instance"])
                self.assertEqual((pri,rs,a,q),(p,sorted(records(s,l,VARIANTS[x["variant"]])),A,Q))
                self.assertEqual(oracle(pri,rs,a,q),x["answer"])
    def test_counterfactuals(self):
        for s,(r,k) in self.data.items():
            idx={x["id"]:x["prompt"] for x in r};b=defaultdict(list);t=defaultdict(list)
            for x in k:b[x["group"],x["instance"],x["language"]].append(x);t[x["group"],x["instance"],x["variant"]].append(x)
            self.assertEqual(len(b),72)
            for z in b.values():
                self.assertEqual(len(z),8);self.assertEqual({x["variant"] for x in z},set(range(8)))
                self.assertEqual(len({tuple(sorted(Counter(re.findall(r"\w+",idx[x["id"]].casefold())).items())) for x in z}),1)
                zz={tuple(VARIANTS[x["variant"]]):x["answer"] for x in z}
                for a,b in itertools.product(range(2),repeat=2):
                    self.assertEqual(zz[a,b,0],zz[a,b,1])
                    self.assertNotEqual(zz[a,0,0]["active"],zz[a,1,0]["active"])
            for z in t.values():self.assertEqual(z[0]["answer"],z[1]["answer"])
    def test_invariants(self):
        for s,(_,keys) in self.data.items():
            for k in keys:
                a=k["answer"];self.assertTrue(S(a["nf"])<=S(a["rf"])<=S(a["g"])<=S(a["p"]))
                for i,o in enumerate("ABCD"[:k["n"]]):
                    e,f=(tuple(map(F,a[z][i])) for z in ("elig","front"))
                    self.assertTrue(f[0]<=e[0] and f[1]<=e[1])
                    self.assertEqual(e[0]==1,o in a["g"]);self.assertEqual(e[1]>0,o in a["p"])
                    self.assertEqual(f[0]==1,o in a["nf"]);self.assertEqual(f[1]>0,o in a["pf"])
    def test_exhaustive_lr_endpoints(self):
        # 5 interval choices across 4 inputs, both revisions' source/time,
        # and both copy assignments. Fixed values table exercises H0/H1 complements.
        a=(((1,1),(1,1),(0,0)),((0,0),(1,1),(1,1)))
        q=(((4,4),(2,2),(1,1)),((1,1),(2,2),(4,4)))
        for z in itertools.product(LRS[:5],repeat=4):
            for v in VARIANTS:
                rs=records("dev",z,v);self.assertEqual(answer(("1/2","2"),rs,a,q),oracle(("1/2","2"),rs,a,q))
    def test_random_general(self):
        rng=random.Random(2912)
        for i in range(512):
            n=rng.choice((3,4));s="dev" if n==3 else "test";pr=rng.choice(PRIORS);lr=tuple(rng.choices(LRS,k=6));v=rng.choice(VARIANTS)
            a=tuple(tuple(tuple(rng.randrange(2) for _ in range(2)) for _ in range(n)) for _ in range(2))
            q=tuple(tuple(tuple(rng.randrange(1,5) for _ in range(2)) for _ in range(n)) for _ in range(2));rs=records(s,lr,v)
            ans=answer(pr,rs,a,q);self.assertEqual(ans,oracle(pr,rs,a,q));self.assertEqual(ans,answer(pr,list(reversed(rs)),a,q))
            self.assertEqual(ans,answer(pr,[r for r in rs if r[2]!="copy"],a,q))
    def test_known_interval(self):
        ar=[("r1",1,"original","X",("2","4")),("r2",2,"original","Y",("1/2","1")),("r3",3,"revision","X",("3","5")),("r4",4,"copy","r1",None)]
        self.assertEqual(post(("1","2"),active(ar)),(F(3,5),F(10,11)))
        a=(((1,1),)*3,)*2;q=(((2,2),(4,4),(1,1)),((2,2),(1,1),(4,4)))
        x=answer(("1","2"),ar,a,q);self.assertEqual(x["rf"],"ABC");self.assertEqual(x["pf"],"BC");self.assertEqual(x["front"],[["0","0"],["1/11","2/5"],["3/5","10/11"]])
    def test_held(self):
        keys=self.data["test"][1];z=[k for k in keys if k["instance"]==0];self.assertEqual(len(z),96)
        for k in z:self.assertEqual(len(S(k["answer"]["rf"])-S(k["answer"]["pf"])),1)
    def test_point_controls(self):
        for _,(_,keys) in self.data.items():
            z=[k for k in keys if k["instance"]==5]
            self.assertEqual(len(z),96)
            for k in z:
                a=k["answer"]
                self.assertEqual(a["posterior"][0],a["posterior"][1])
                self.assertTrue(all(v[0]==v[1] for f in ("elig","front") for v in a[f]))
    def test_score(self):
        for _,(_,keys) in self.data.items():
            gold=[dict(id=k["id"],raw=json.dumps(k["answer"])) for k in keys];s=score(keys,gold)["all"];self.assertEqual(s["joint"],576);self.assertEqual(s["interval_exact"],s["target_intervals"])
            with self.assertRaises(ValueError):score(keys,gold[:-1])
            with self.assertRaises(ValueError):score(keys,gold+[gold[0]])
            x=json.loads(gold[0]["raw"]);x["posterior"]=["2/4","1"];self.assertIsNone(parse(json.dumps(x),keys[0]["n"]))
            self.assertIsNone(parse(gold[0]["raw"]+" text",keys[0]["n"]))
if __name__=="__main__":unittest.main()
