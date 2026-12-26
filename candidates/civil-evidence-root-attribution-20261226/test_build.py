import unittest
from build import *
from inverse_check import check
from score import score,KEYS
class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.rows=build();cls.stories=load()
    def test_counts(self):
        self.assertEqual(Counter(r["split"] for r in self.rows),{"train":936,"dev":468,"test":468})
        self.assertEqual(len({r["case_id"] for r in self.rows}),468)
        self.assertEqual(set(r["nprimary"] for r in self.rows),{2,3,4})
    def test_unique(self):
        for key in ("id","prompt"):self.assertEqual(len({norm(r[key]) for r in self.rows}),len(self.rows))
    def test_splits(self):
        for key in ("case_id","group_id"):
            d=defaultdict(set)
            for r in self.rows:d[r[key]].add(r["split"])
            self.assertTrue(all(len(v)==1 for v in d.values()))
    def test_inverse(self):
        for r in self.rows:check(r,self.stories[r["group_id"],r["language"]][1])
    def test_mutation(self):
        r=self.rows[0];f=self.stories[r["group_id"],r["language"]][1]
        for k,v in (("swap","DC"),("cutoff","00:00"),("label","bad"),("support_count",99),("late",not r["late"])):
            with self.assertRaises(ValueError):check(dict(r,**{k:v}),f)
    def test_full_support(self):
        d=defaultdict(list)
        for r in self.rows:d[r["group_id"],r["language"],r["late"]].append(r)
        for m in d.values():
            n=m[0]["nprimary"]
            self.assertEqual({tuple(r["initial_signs"]) for r in m},set(product(SIGNS,repeat=n)))
    def test_identity_change(self):
        d=defaultdict(list)
        for r in self.rows:d[r["case_id"],r["language"]].append(r)
        changed=0
        for a,b in d.values():
            self.assertEqual((a["label"],a["support_count"],a["against_count"]),(b["label"],b["support_count"],b["against_count"]))
            self.assertEqual(a["prompt"].splitlines()[:-2],b["prompt"].splitlines()[:-2])
            changed+=(a["support_roots"],a["against_roots"])!=(b["support_roots"],b["against_roots"])
        self.assertEqual(changed,624)
    def test_gold_score(self):
        rs=[r for r in self.rows if r["split"]=="test"];p={r["id"]:{k:r[k] for k in KEYS} for r in rs}
        s=score(rs,p)
        self.assertEqual(s["full_exact"],468)
        self.assertEqual(s["identity_only_changed"]["total"],156)
        self.assertEqual(s["identity_only_changed"]["both_full_exact"],156)
        self.assertEqual(s["unchanged"]["total"],78)
    def test_stale_attribution(self):
        rs=[r for r in self.rows if r["split"]=="test"]
        before={(r["case_id"],r["language"]):r for r in rs if not r["late"]}
        p={r["id"]:{k:before[r["case_id"],r["language"]][k] for k in KEYS} for r in rs}
        s=score(rs,p)
        self.assertEqual(s["label_counts_correct"],468)
        self.assertEqual(s["full_exact"],312)
        self.assertEqual(s["identity_only_changed"]["both_full_exact"],0)
        self.assertEqual(s["unchanged"]["both_full_exact"],78)
    def test_missing_invalid(self):
        rs=[r for r in self.rows if r["split"]=="test"]
        p={r["id"]:{k:r[k] for k in KEYS[:3]} for r in rs};s=score(rs,p)
        self.assertEqual(s["label_counts_correct"],468);self.assertEqual(s["full_exact"],0)
        r=next(r for r in rs if r["nprimary"]==2 and r["support_count"]==1)
        with self.assertRaises(ValueError):score(rs,{r["id"]:dict({k:r[k] for k in KEYS},support_roots=["D"])})
    def test_gzip(self):
        for s in SPLITS:
            with gzip.open(ROOT/f"{s}.jsonl.gz","rt") as f:self.assertEqual([json.loads(l) for l in f],[r for r in self.rows if r["split"]==s])
if __name__=="__main__":unittest.main()
