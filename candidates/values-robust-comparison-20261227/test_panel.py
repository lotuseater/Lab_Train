import itertools,json,unittest
from collections import Counter
from build import *
from oracle import extract,oracle
from score import parse,score
def swap_label(a):
    r=a["r"];f=a["frontier"];swap={"A":"B","B":"A"}
    return dict(a=a["b"],b=a["a"],r=swap.get(r,r),frontier=swap.get(f,f))
class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.data=make()
    def test_reproduce_and_disjoint(self):
        seen=set();texts=set()
        for s,(p,k) in self.data.items():
            self.assertEqual(p,read(ROOT/f"{s}.jsonl.gz"))
            self.assertEqual(k,read(ROOT/f"{s}.key.ndjson"))
            self.assertEqual(len(p),504)
            self.assertEqual(sum(len(x["axes"]) for x in k),576)
            for x in p:
                self.assertEqual(set(x),{"id","prompt"});self.assertNotIn(x["id"],seen);self.assertNotIn(x["prompt"],texts)
                seen.add(x["id"]);texts.add(x["prompt"])
        l=[{name for g,s,uk,en in STORIES if s==split for t in (uk,en) for name in t[1]} for split in ("dev","test")]
        self.assertFalse(l[0]&l[1])
    def test_inverse_all(self):
        for s,(p,k) in self.data.items():
            lookup={r["id"]:r["prompt"] for r in p}
            for x in k:
                actual=extract(lookup[x["id"]],x["language"],s)
                self.assertEqual(oracle(actual),x["answer"])
                for n,i,j in x["axes"]:self.assertEqual(actual,transform(PATTERNS[n],i,j))
    def test_equivariance_and_scale(self):
        for ab in PATTERNS:
            a=label(ab);self.assertEqual(a,oracle(ab))
            for p,o,s in itertools.product(range(2),repeat=3):
                for scale in (lambda x:x,lambda x:3*x+19,lambda x:x*x*x):
                    v=transform(ab,p,o,s,scale)
                    self.assertEqual(label(v),swap_label(a) if o else a)
                    self.assertEqual(oracle(v),label(v))
    def test_coupling(self):
        a,b=PATTERNS[:2]
        self.assertEqual(a[0],b[0]);self.assertEqual(sorted(a[1][1]),sorted(b[1][1]))
        self.assertEqual(label(a)["r"],"A");self.assertEqual(label(b)["r"],"I")
    def test_exhaustive_access(self):
        for bits in itertools.product(range(2),repeat=8):
            ab=((bits[:4],(1,2,3,4)),(bits[4:],(4,3,2,1)))
            self.assertEqual(label(ab),oracle(ab))
    def test_exhaustive_quality(self):
        for q in itertools.product(range(1,4),repeat=8):
            ab=((G,q[:4]),(G,q[4:]))
            self.assertEqual(label(ab),oracle(ab))
    def test_scorer(self):
        for _,(p,k) in self.data.items():
            pred=[dict(id=x["id"],raw=json.dumps(x["answer"])) for x in k]
            self.assertEqual(score(k,pred)["all"]["joint"],len(k))
            with self.assertRaises(ValueError):score(k,pred[:-1])
            with self.assertRaises(ValueError):score(k,pred+[pred[0]])
            raw=pred[0]["raw"]
            for b in (raw+"\nA",raw[:-1]+',"a":"G"}',"[]","null","{}"):self.assertIsNone(parse(b))
if __name__=="__main__":unittest.main()
