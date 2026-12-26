import unittest
from fractions import Fraction as F
from audit import *
from controls import CASES,predict
class Audit(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rs=load()
        cls.pred={k:{r["id"]:predict(r,k) for r in cls.rs} for k in CASES}
        cls.out={k:score(cls.rs,p) for k,p in cls.pred.items()}
    def test_pins_inverse_and_mass(self):
        self.assertEqual(len(self.rs),864)
        self.assertEqual(len({r["group_id"] for r in self.rs}),3)
        self.assertEqual(sum(F(r["weight"]) for r in self.rs),144)
        self.assertEqual(sum(F(r["weight"])*(1-parse(r["answer"])[2]) for r in self.rs),72)
    def test_gold(self):
        g=self.out["gold"]
        self.assertEqual(g["counts"]["all"]["joint_correct"],864)
        self.assertEqual(g["counts"]["all"]["conditional_batch_consistent"],864)
        for x in g["pairs"].values():self.assertEqual(x["pairs"],x["endpoint_delta_correct"])
    def test_wrong_count_gold(self):
        g=self.out["incorrect_batch_gold_posterior"]["counts"]["all"]
        self.assertEqual(g["counts_wrong_posterior_correct"],864)
        self.assertEqual(g["joint_correct"],0)
        self.assertEqual(g["wrong_batch_consistency_eligible"],864)
        self.assertEqual(g["wrong_batch_consistent"],432)
    def test_alternate_law(self):
        g=self.out["incorrect_batch_recomputed"]["counts"]["all"]
        self.assertEqual(g["wrong_batch_consistent"],864)
        self.assertEqual(g["posterior_correct"],432)
        self.assertEqual(g["joint_correct"],0)
    def test_invalid(self):
        for k in ("unreduced","unparseable"):
            o=self.out[k];g=o["counts"]["all"];m=o["toy_exact_masses"]["all"]
            self.assertEqual(g["probability_valid"],0);self.assertEqual(g["joint_correct"],0)
            self.assertEqual(m["FCR"],"0/1");self.assertIsNone(m["FDR"]);self.assertEqual(m["coverage"],"0/1")
        self.assertEqual(self.out["unreduced"]["counts"]["all"]["counts_correct"],864)
    def test_half_not_calibrated(self):
        m=self.out["constant_half"]["toy_exact_masses"]["all"]
        self.assertEqual(m["coverage"],"1/1");self.assertEqual(m["confirmation_coverage"],"0/1");self.assertIsNone(m["FDR"])
    def test_exact_rates_and_frozen_projection(self):
        # Frozen scorer's original metrics should agree for all controls.
        from score import evaluate
        for k,p in self.pred.items():
            orig=evaluate(self.rs,p);o=self.out[k];g=o["counts"]["all"];m=o["toy_exact_masses"]["all"];f=orig["model_implied"]
            for key,old in (("readings_correct","readings"),("batches_correct","batches"),("posterior_correct","posterior"),("joint_correct","joint")):
                self.assertEqual(g[key],orig["counts"]["all:"+old][0])
            for new,old in (("FCR","false_confirmation_conditional_truth_false"),("FDR","false_among_confirmations"),("confirmation_coverage","confirmation_coverage"),("coverage","valid_probability_mass")):
                self.assertEqual(None if m[new] is None else float(F(m[new])),f[old])
            mass={k:F(v) for k,v in m["mass"].items()}
            self.assertEqual(mass["confirm"],mass["confirm_correct_counts"]+mass["confirm_wrong_counts"])
            self.assertEqual(mass["false_confirm"],mass["false_confirm_correct_counts"]+mass["false_confirm_wrong_counts"])
    def test_delta_complement(self):
        p=self.out["right_counts_complement"]["pairs"]["shared:False->True:posterior:changed"]
        self.assertEqual(p["mask_correct"],p["pairs"]);self.assertEqual(p["delta_correct"],0);self.assertEqual(p["endpoint_delta_correct"],0)
    def test_coverage(self):
        p=self.pred["gold"].copy();p.pop(next(iter(p)))
        with self.assertRaises(ValueError):score(self.rs,p)
    def test_conditional_domain(self):
        g=self.out["count_plus_one_gold_posterior"]["counts"]["all"]
        self.assertEqual(g["conditional_batch_consistency_eligible"],0);self.assertEqual(g["counts_wrong_posterior_correct"],864)
    def test_mass_partition(self):
        # Explicit hand example, FCR and FDR differ and have distinct denominators.
        t=mass_view([(F(3),F(3,4),F(9,10),True),(F(1),F(1,4),None,False)])
        self.assertEqual(t["FCR"],"1/2");self.assertEqual(t["FDR"],"1/4")
        self.assertEqual(t["confirmation_coverage"],"3/4");self.assertEqual(t["coverage"],"3/4")
if __name__=="__main__":unittest.main()
