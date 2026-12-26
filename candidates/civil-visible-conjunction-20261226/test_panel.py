import itertools,json,unittest
from collections import Counter
from build import ROOT,make,read,sources
from stories import STORIES
from score import parse,score,closure
# Manual truth table indexing u (affirm, withdraw, replace by negative),
# v (second absent/present), w (independent first absent/present).
TABLE=("UUSS","UUUS","RRRC")
# The first row is U U S S (v=0: U U; v=1: S S).
class Test(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.data=make()
    def test_reproduce(self):
        for s,(p,k) in self.data.items():
            self.assertEqual(p,read(ROOT/f"{s}.jsonl.gz"))
            self.assertEqual(k,read(ROOT/f"{s}.key.ndjson"))
    def test_gold(self):
        for s,(p,k) in self.data.items():
            d={x["id"]:x["prompt"] for x in p}
            for x in k:
                u,v,w,z=x["axes"];a,b,c,r=x["sources"];ans=x["answer"]
                self.assertEqual(ans["status"],TABLE[u][2*v+w])
                self.assertEqual(ans["status"],closure(ans))
                self.assertEqual(set(ans["p1"]),({a} if u==0 else set()) | ({c} if w else set()))
                self.assertEqual(ans["n1"],[a] if u==2 else [])
                self.assertEqual(ans["p2"],[b] if v else [])
                self.assertEqual(ans["n2"],[])
                self.assertTrue(all(code in d[x["id"]] for code in [a,b,c,r]))
                self.assertEqual(parse(json.dumps(ans),x["sources"]),ans)
                self.assertEqual(set(p[0]),{"id","prompt"})
    def test_split_and_full_factorial(self):
        assert len(set(g for g,*_ in STORIES))==12
        src=[set(x for g,s,*_ in STORIES if s==split for x in sources(g)) for split in ("dev","test")]
        self.assertFalse(src[0]&src[1]);self.assertEqual([len(x) for x in src],[24,24])
        ids=set();texts=set()
        for s,(p,k) in self.data.items():
            self.assertEqual(len(p),288);self.assertEqual(len(k),288)
            for x in p:
                self.assertNotIn(x["id"],ids);ids.add(x["id"])
                self.assertNotIn(x["prompt"],texts);texts.add(x["prompt"])
            by=Counter((x["group"],x["language"],tuple(x["axes"])) for x in k)
            self.assertEqual(len(by),288);self.assertEqual(set(by.values()),{1})
            self.assertEqual(Counter(x["answer"]["status"] for x in k),{"S":72,"U":120,"R":72,"C":24})
    def test_counterfactuals(self):
        for s,(p,k) in self.data.items():
            d={(x["group"],x["language"],*x["axes"]):x["answer"] for x in k}
            for (g,l,u,v,w,z),ans in d.items():
                self.assertEqual(ans,d[g,"en" if l=="uk" else "uk",u,v,w,z])
                self.assertEqual(ans,d[g,l,u,v,w,1-z])
                if u==0:
                    withdrawn=d[g,l,1,v,w,z]
                    self.assertNotEqual(ans["p1"],withdrawn["p1"])
                    if v and not w:self.assertEqual((ans["status"],withdrawn["status"]),("S","U"))
    def test_scorer(self):
        for s,(p,k) in self.data.items():
            gold=[dict(id=x["id"],raw=json.dumps(x["answer"])) for x in k]
            self.assertEqual(score(k,gold)["total"]["joint"],len(k))
            bad=[]
            for x in k:
                a=dict(x["answer"]);a["p1"]=[x["sources"][3]]
                bad.append(dict(id=x["id"],raw=json.dumps(a)))
            t=score(k,bad)["total"]
            self.assertEqual(t["final"],len(k));self.assertEqual(t["joint"],0)
            self.assertEqual(t["stale_or_relay"],len(k))
            with self.assertRaises(ValueError):score(k,gold[:-1])
            with self.assertRaises(ValueError):score(k,gold+[gold[0]])
    def test_supplied(self):
        from closure_view import view,supplied_score
        for _,(_,k) in self.data.items():
            rows=view(k)
            self.assertEqual(len(rows),144)
            self.assertEqual({len(r["parents"]) for r in rows},{2})
            self.assertEqual({i for r in rows for i in r["parents"]},{x["id"] for x in k})
            self.assertEqual(supplied_score(rows,[dict(id=r["id"],raw=r["status"]) for r in rows]),dict(unique=144,correct=144,parents=288,parents_correct=288))
    def test_parse_failures(self):
        k=self.data["dev"][1][0];raw=json.dumps(k["answer"]);ss=k["sources"]
        for bad in (raw+"\nS",raw[:-1]+',"status":"S"}',"[]","null",raw[:-1]+',"x":1}',raw.replace('"p1": [','"p1": ["not_a_source",'),raw.replace('"status":','"status": true, "status":')):
            self.assertIsNone(parse(bad,ss),bad)
if __name__=="__main__":unittest.main()
