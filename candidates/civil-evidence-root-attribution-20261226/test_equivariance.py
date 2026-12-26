import unittest
from collections import Counter
from build import build,load
from equivariance import *
class EquivarianceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows=readrows("test");cls.stories=load();cls.cycle=variants(cls.rows,"cycle")
    def test_cycle(self):
        self.assertEqual(len(self.cycle),468)
        self.assertEqual(len({r["id"] for r in self.cycle}),468)
        self.assertTrue(all(r["eval_only"] for r in self.cycle))
    def test_permutations(self):
        self.assertEqual([len(permutations_for(n,"all")) for n in (2,3,4)],[1,5,23])
        for p in ("AA","ABC","","BAA"):
            with self.assertRaises(ValueError):mapping(2,p)
    def test_preserve_content(self):
        for r,q in zip(self.rows,self.cycle):
            a,b=r["prompt"].splitlines(),q["prompt"].splitlines()
            n=r["nprimary"]
            self.assertEqual(a[:2],b[:2])
            self.assertEqual(a[-2:],b[-2:])
            self.assertEqual([x.split(": ",1)[1] for x in a[2:2+n]],[x.split(": ",1)[1] for x in b[2:2+n]])
            self.assertEqual(tuple(r[k] for k in KEYS[:3]),tuple(q[k] for k in KEYS[:3]))
    def test_roundtrip(self):
        for r,q in zip(self.rows,self.cycle):
            inv=mapping(r["nprimary"],q["permutation"])
            p="".join({v:k for k,v in inv.items()}[k] for k in ALL_ROOTS[:r["nprimary"]])
            f=self.stories[r["group_id"],r["language"]][1]
            back=rename(q,p,f)
            self.assertEqual(r["prompt"],back["prompt"])
            self.assertEqual(gold(r),gold(back))
    def test_controls(self):
        c=controls(self.rows,"cycle")
        self.assertEqual(c["gold"]["pairs"]["all"]["both_full_exact"],468)
        self.assertEqual(c["stale_ids"]["pairs"]["all"]["both_full_exact"],36)
        self.assertEqual(c["stale_ids"]["renamed"]["label_counts_correct"],468)
        self.assertEqual(c["constant_unknown"]["pairs"]["all"]["equivariant"],468)
        self.assertEqual(c["constant_unknown"]["pairs"]["all"]["both_full_exact"],12)
    def test_missing_and_invalid(self):
        p={r["id"]:gold(r) for r in self.rows}
        q={r["id"]:gold(r) for r in self.cycle}
        q.pop(next(iter(q)))
        result=evaluate(self.rows,self.cycle,p,q)
        self.assertEqual(result["pairs"]["all"]["equivariant"],467)
        for bad in ("","AB","BC","A ", "D"):
            with self.assertRaises(ValueError):roots(dict(support_count=1,against_count=0,support_roots=[bad],against_roots=[]),3)
    def test_no_global_letter_replacement(self):
        r=next(r for r in self.rows if r["language"]=="en" and "A " in r["prompt"])
        f=self.stories[r["group_id"],r["language"]][1]
        q=rename(r,permutations_for(r["nprimary"],"cycle")[0],f)
        # Source attribution slots can change, but initial context is untouched.
        self.assertEqual(r["prompt"].splitlines()[0],q["prompt"].splitlines()[0])
    def test_exhaustive_count(self):
        v=variants(self.rows,"all")
        self.assertEqual(len(v),8028)
        self.assertEqual(len({r["id"] for r in v}),8028)
if __name__=="__main__":unittest.main()
