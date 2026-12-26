"""Regression reproducing board 3281: identical counts can hide wrong roots."""
import unittest
from itertools import combinations
from build import build,ROOTS
from score import score
KEYS=("label","support_count","against_count","support_roots","against_roots")
def alternative(r):
    for p in combinations(ROOTS,r["support_count"]):
        for n in combinations(tuple(x for x in ROOTS if x not in p),r["against_count"]):
            if (set(p),set(n))!=(set(r["support_roots"]),set(r["against_roots"])):
                return list(p),list(n)
    return r["support_roots"],r["against_roots"]
class RootScore(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows=[r for r in build() if r["split"]=="test"]
        cls.pred={r["id"]:{k:r[k] for k in KEYS} for r in cls.rows}
    def test_gold(self):
        p={i:dict(v,support_roots=list(reversed(v["support_roots"])),against_roots=list(reversed(v["against_roots"]))) for i,v in self.pred.items()}
        s=score(self.rows,p)
        self.assertEqual(s["root_set_exact"],576)
        self.assertEqual(s["full_structured_exact"],576)
        self.assertEqual(s["both_languages_both_questions"]["full_exact"],144)
        self.assertEqual(s["snapshot_same_label_counts_changed"]["total"],56)
        self.assertEqual(s["snapshot_identity_only"]["total"],0)
    def test_wrong_roots(self):
        p={}
        for r in self.rows:
            a,b=alternative(r);p[r["id"]]=dict(self.pred[r["id"]],support_roots=a,against_roots=b)
        s=score(self.rows,p)
        self.assertEqual(s["label_and_counts_correct"],576)
        self.assertEqual(s["root_set_exact"],176)
        self.assertEqual(s["full_structured_exact"],176)
        self.assertLess(s["both_languages_both_questions"]["full_exact"],144)
    def test_missing(self):
        p={i:{k:v[k] for k in KEYS[:3]} for i,v in self.pred.items()}
        s=score(self.rows,p)
        self.assertEqual(s["label_and_counts_correct"],576)
        self.assertEqual(s["root_predictions_missing"],576)
        self.assertEqual(s["root_set_exact"],0)
        self.assertEqual(s["both_languages_both_questions"]["root_consistent"],0)
        self.assertEqual(score(self.rows,{})["root_predictions_missing"],576)
    def test_invalid(self):
        r=next(r for r in self.rows if r["support_count"]==1 and r["against_count"]==1)
        i=r["id"];base=self.pred[i]
        for mods in (dict(support_roots=["D"]),dict(support_roots=["A","A"]),dict(support_roots=[]),
                     dict(support_roots=["A"],against_roots=["A"]),dict(against_roots="B"),dict(support_roots=[{}])):
            with self.assertRaises(ValueError):score(self.rows,{i:dict(base,**mods)})
        incomplete={k:v for k,v in base.items() if k!="against_roots"}
        with self.assertRaises(ValueError):score(self.rows,{i:incomplete})
if __name__=="__main__":unittest.main()
