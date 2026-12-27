import itertools,json,re,random,unittest
from collections import Counter,defaultdict
from build import *
from oracle import extract,oracle
from score import parse,score
def swap_result(x):
    d={"A":"B","B":"A"}
    return dict(a=x["b"],b=x["a"],r=d.get(x["r"],x["r"]),frontier=d.get(x["frontier"],x["frontier"]))
def words(s):return Counter(re.findall(r"\w+",s.casefold()))
class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.data=make()
    def test_reproduce_unique_splits(self):
        all_ids=set();all_text=set()
        for s,(p,k) in self.data.items():
            self.assertEqual(p,read(ROOT/f"{s}.jsonl.gz"));self.assertEqual(k,read(ROOT/f"{s}.key.ndjson.gz"))
            self.assertEqual(len(p),864)
            self.assertEqual(len({x["id"] for x in p}),864)
            self.assertEqual(len({x["prompt"] for x in p}),864)
            self.assertFalse(all_ids&{x["id"] for x in p});all_ids.update(x["id"] for x in p)
            self.assertFalse(all_text&{x["prompt"] for x in p});all_text.update(x["prompt"] for x in p)
        c=[{x for g,s,p,u,e in STORIES if s==split for z in (u,e) for x in z[1]} for split in ("dev","test")]
        self.assertFalse(c[0]&c[1])
    def test_independent_reader(self):
        for s,(p,k) in self.data.items():
            idx={x["id"]:x["prompt"] for x in p}
            for x in k:
                codes,ab,live,old,mid=extract(idx[x["id"]],x["language"],s)
                a={**oracle(ab,live),"live":[codes[i] for i in live]}
                self.assertEqual(a,x["answer"]);self.assertEqual(label(ab,live),oracle(ab,live))
                self.assertEqual(old,tuple(x["old"]))
                self.assertEqual(live,tuple(x["declared"]) if x["declare_last"] else ALL)
                self.assertEqual(mid,ALL if x["declare_last"] else tuple(x["declared"]))
    def test_surface_match_and_pairs(self):
        for s,(p,k) in self.data.items():
            idx={x["id"]:x["prompt"] for x in p};groups=defaultdict(list)
            for x in k:groups[x["group"],x["language"],x["pattern"]].append(x)
            self.assertEqual(len(groups),72)
            for v in groups.values():
                self.assertEqual(len(v),12);self.assertEqual(len({tuple(sorted(words(idx[x["id"]]).items())) for x in v}),1)
                for d in PAIRS:
                    a,b=[x for x in v if tuple(x["declared"])==d]
                    self.assertNotEqual(a["answer"]["live"],b["answer"]["live"])
                    self.assertNotEqual(a["declare_last"],b["declare_last"])
    def test_all_access_and_subsets(self):
        for flags in itertools.product(range(2),repeat=8):
            d=tuple((flags[2*i:2*i+2],(1,2)) for i in ALL)
            for n in range(1,5):
                for live in itertools.combinations(ALL,n):
                    ab=(d,d)
                    self.assertEqual(label(ab,live),oracle(ab,live))
                    # Any nonempty refinement preserves G or N.
                    a=label(ab,live)["a"]
                    if a in ("G","N"):
                        self.assertTrue(all(label(ab,(i,))["a"]==a for i in live))
    def test_equivariance(self):
        for base in PATTERNS:
            for p,o in itertools.product(range(2),repeat=2):
                for perm in itertools.permutations(ALL):
                    for live in (*PAIRS,ALL):
                        a=label(base,live)
                        ren=tuple(j for j,i in enumerate(perm) if i in live)
                        v=transform(base,p,o,perm,lambda x:x**3+2)
                        self.assertEqual(label(v,ren),swap_result(a) if o else a)
    def test_random_oracle(self):
        r=random.Random(20261227)
        for _ in range(2048):
            ab=tuple(tuple((tuple(r.randrange(2) for j in range(2)),tuple(r.randrange(1,5) for j in range(2))) for i in ALL) for o in (0,1))
            live=tuple(sorted(r.sample(ALL,r.randrange(1,5))))
            self.assertEqual(label(ab,live),oracle(ab,live))
    def test_score(self):
        for s,(p,k) in self.data.items():
            pred=[dict(id=x["id"],raw=json.dumps(x["answer"])) for x in k]
            self.assertEqual(score(k,pred)["all"]["joint"],864)
            with self.assertRaises(ValueError):score(k,pred[:-1])
            with self.assertRaises(ValueError):score(k,pred+[pred[0]])
            for bad in (pred[0]["raw"]+"\nA","{}",'{"a":"G","a":"N"}',"[]"):self.assertIsNone(parse(bad,k[0]["codes"]))
    def test_reader_rejects_missing_or_wrong_source(self):
        for s,(p,k) in self.data.items():
            key={x["id"]:x for x in k}
            for row in p[::100]:
                x=key[row["id"]];q=row["prompt"]
                with self.assertRaises(ValueError):extract(q.replace("10:00","09:00"),x["language"],s)
                with self.assertRaises(ValueError):extract(q.replace(x["codes"][0][:2]+"R","ZZR"),x["language"],s)
if __name__=="__main__":unittest.main()
