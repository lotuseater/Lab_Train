import unittest
from collections import Counter
from order_audit import rows,score,load_dev,variants,requirement,stratum,inverse
from order_controls import predict
class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.rs=rows()
    def test_sources_and_variants(self):
        for r in load_dev():
            v=list(variants(r))
            self.assertEqual(len({x["prompt"] for x in v}),4)
            self.assertTrue(all(inverse(x["prompt"])==inverse(r["prompt"]) for x in v))
            self.assertTrue(all(x["eval_only"] and x["split"]=="dev" for x in v))
    def test_strata(self):
        self.assertEqual(Counter(r["requirement"] for r in self.rs if r["variant"]=="original"),
                         {"A_only":320,"B_only":320,"both":80,"neither":432})
    def test_gold(self):
        x=score(self.rs,{r["id"]:r["answer"] for r in self.rs})["counts"]
        self.assertEqual(x["rows"],[4608,4608])
        self.assertEqual(x["A_changed_pair"],[1344,1344])
        self.assertEqual(x["B_changed_pair"],[1344,1344])
        self.assertEqual(x["AB_joint_changing_quartet"],[704,704])
        self.assertEqual(x["A_changed_pair_all_orders"],[336,336])
        self.assertEqual(x["all_order_correct"],[1152,1152])
        self.assertEqual(x["two_languages_all_order_correct"],[576,576])
    def test_last_A_and_agreement(self):
        x=score(self.rs,{r["id"]:predict(r,"last_A_in_presentation") for r in self.rs})["counts"]
        self.assertEqual(x["order:chronological"],[1152,1152])
        self.assertLess(x["order:reverse_chronological"][0],1152)
        self.assertEqual(x["all_order_agreement"],x["all_order_correct"])
        x=score(self.rs,{r["id"]:predict(r,"always_inconsistent") for r in self.rs})["counts"]
        self.assertEqual(x["all_order_agreement"],[1152,1152])
        self.assertLess(x["all_order_correct"][0],1152)
    def test_both_and_omit(self):
        x=score(self.rs,{r["id"]:predict(r,"omit_B") for r in self.rs})["counts"]
        self.assertEqual(x["stratum:both"],[0,320])
        self.assertEqual(x["B_changed_pair"],[0,1344])
        self.assertGreater(x["A_changed_pair"][0],0)
    def test_invalid_not_agreement(self):
        x=score(self.rs,{r["id"]:"??" for r in self.rs})["counts"]
        self.assertEqual(x["invalid"],[4608,4608])
        self.assertEqual(x["bilingual_agreement"],[0,2304])
        self.assertEqual(x["all_order_agreement"],[0,1152])
    def test_partial_refused(self):
        p={r["id"]:r["answer"] for r in self.rs};p.pop(next(iter(p)))
        with self.assertRaises(ValueError):score(self.rs,p)
if __name__=="__main__":unittest.main()
