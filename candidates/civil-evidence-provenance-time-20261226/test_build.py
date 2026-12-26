import unittest
from collections import Counter,defaultdict
from itertools import product
import gzip,json
from build import *
from inverse_check import check
from score import score

class Corpus(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows=build();cls.stories=load()
    def test_count(self):
        self.assertEqual(Counter(r["split"] for r in self.rows),{"train":1152,"dev":576,"test":576})
        self.assertEqual(len({r["case_id"] for r in self.rows}),288)
    def test_no_duplicates(self):
        for key in ("id","prompt"):
            self.assertEqual(len({norm(r[key]) for r in self.rows}),len(self.rows))
    def test_split(self):
        for key in ("group_id","case_id","template_id"):
            d=defaultdict(set)
            for r in self.rows:d[r[key]].add(r["split"])
            self.assertTrue(all(len(v)==1 for v in d.values()))
        ids=defaultdict(set)
        for (g,l),(s,f) in self.stories.items():
            for x in f[:3]:ids[l,x].add(s)
        self.assertTrue(all(len(v)==1 for v in ids.values()))
    def test_balanced_bags(self):
        d=defaultdict(list)
        for r in self.rows:d[r["template_id"],r["cutoff"]].append(r)
        for rs in d.values():
            self.assertEqual(Counter(r["label"] for r in rs),dict.fromkeys(LABELS,6))
            self.assertEqual(len({tuple(sorted(Counter(words(r["prompt"])).items())) for r in rs}),1)
            self.assertEqual(len({tuple(sorted(Counter(r["prompt"]).items())) for r in rs}),1)
    def test_inverse(self):
        for r in self.rows:check(r,self.stories[r["group_id"],r["language"]][1])
    def test_bad_gold(self):
        r=self.rows[0];fields=self.stories[r["group_id"],r["language"]][1]
        for k,v in (("support_count",9),("against_count",9),("label","bogus"),("relay_root","E"),("cutoff","00:00")):
            with self.assertRaises(ValueError):check(dict(r,**{k:v}),fields)
        with self.assertRaises(ValueError):
            check(dict(r,prompt=r["prompt"].replace("11:00","09:00")),fields)
    def test_exhaustive_replay(self):
        for w in product(P,P,P,range(3),SWAPS):
            a,b,c,withdraw,(x,y)=w
            for q in range(3):
                later=(a.index(q) if q!=withdraw else 2,b.index(y if q==x else x if q==y else q),c.index(q))
                before=(a.index(q),b.index(q),c.index(q))
                for t,signs in zip(CUTOFFS,(before,later)):
                    l,s,n,roots=replay(events(w,"A"),t,q)
                    self.assertEqual(s,[r for r,v in zip(ROOTS,signs) if v==0])
                    self.assertEqual(n,[r for r,v in zip(ROOTS,signs) if v==1])
                    self.assertEqual(roots["D"],roots["E"])
                    self.assertEqual(l,("conflicting" if 0 in signs and 1 in signs else "supported" if 0 in signs else "refuted" if 1 in signs else "unknown"))
    def test_stale_relay(self):
        # A supports; B and C missing. A retracts; D/E still copies old A.
        w=((0,1,2),(1,2,0),(2,1,0),0,(1,2))
        self.assertEqual(replay(events(w,"A"),"10:00")[:3],("supported",["A"],[]))
        self.assertEqual(replay(events(w,"A"),"13:00")[:3],("unknown",[],[]))
    def test_pairs(self):
        d=defaultdict(list)
        for r in self.rows:d[r["case_id"]].append(r)
        for rs in d.values():
            self.assertEqual(len(rs),8)
            for cutoff in CUTOFFS:
                self.assertEqual(len({(r["label"],tuple(r["support_roots"]),tuple(r["against_roots"])) for r in rs if r["cutoff"]==cutoff}),1)
            for language,q in product(LANGS,range(2)):
                p=[r for r in rs if r["language"]==language and r["id"].endswith(f"-{q}")]
                self.assertEqual(p[0]["prompt"].rsplit("\n",1)[0],p[1]["prompt"].rsplit("\n",1)[0])
    def test_score(self):
        rs=[r for r in self.rows if r["split"]=="test"]
        p={r["id"]:{k:r[k] for k in ("label","support_count","against_count")} for r in rs}
        full=score(rs,p);empty=score(rs,{})
        self.assertEqual(full["label_and_counts_correct"],576)
        self.assertEqual(full["snapshot_changed"]["total"],full["snapshot_changed"]["both_exact"])
        self.assertEqual(empty["label_and_counts_correct"],0)
        self.assertEqual(empty["snapshot_unchanged"]["both_exact"],0)
        k=next(iter(p));p[k]["support_count"]=4
        with self.assertRaises(ValueError):score(rs,p)
    def test_gzip(self):
        for s in SPLITS:
            with gzip.open(ROOT/f"{s}.jsonl.gz","rt") as f:
                self.assertEqual([json.loads(l) for l in f],[r for r in self.rows if r["split"]==s])

if __name__=="__main__":unittest.main()
