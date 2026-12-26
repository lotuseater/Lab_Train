import unittest
from itertools import product
from field_audit import report,dev_rows,predict,status,mask,truth_contract
class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.r=dev_rows()
    def check(self,k):return report(self.r,{r["id"]:predict(r,k) for r in self.r})
    def test_masks_and_counts(self):
        x=self.check("gold")
        self.assertEqual(x["rows"],2304);self.assertEqual(sum(x["edges"].values()),10368)
        for a in x["edges"]:self.assertEqual(x["counts"][a]["mask_correct"],[x["edges"][a],x["edges"][a]])
        for a,e in (("role","010"),("booking","001"),("copy","000"),("attr","000")):
            self.assertEqual(x["transition_tables"][a],{e+"->"+e:1152})
    def test_mask_accuracy_not_correctness(self):
        x=self.check("inverse_valid_labels")
        for a,n in x["edges"].items():
            self.assertEqual(x["counts"][a]["mask_correct"],[n,n])
            self.assertEqual(x["counts"][a]["both_triples_correct"],[0,n])
        self.assertEqual(x["frozen_counts"]["joint"],[0,2304])
    def test_copy_majority(self):
        x=self.check("copy_majority")
        self.assertEqual(x["counts"]["copy"]["evidence:invariant:spillover"],[256,1152])
        self.assertEqual(x["by_subgroup"]["copy:conflict~conflict"]["evidence:invariant:spillover"],[256,256])
        self.assertEqual(x["counts"]["copy"]["duty:invariant:spillover"],[0,1152])
    def test_booking_denial(self):
        x=self.check("deny_supported")
        self.assertEqual(x["counts"]["booking"]["access:changed:missed_change"],[384,1152])
        for a in ("a","b"):self.assertEqual(x["counts"][a]["access:invariant:spillover"],[512,2304])
    def test_duty_and_preference(self):
        x=self.check("duty_from_author");self.assertEqual(x["counts"]["role"]["duty:changed:missed_change"],[1152,1152])
        x=self.check("preference_access");self.assertEqual(x["counts"]["attr"]["access:invariant:spillover"],[1152,1152])
        self.assertEqual(x["counts"]["booking"]["access:changed:missed_change"],[1152,1152])
    def test_invalid_is_not_invariant(self):
        x=self.check("invalid_copy")
        self.assertEqual(x["transition_tables"]["copy"],{"000->???":1152})
        self.assertEqual(x["counts"]["copy"]["full_pair_parse"],[0,1152])
        self.assertEqual(x["counts"]["copy"]["any_spillover"],[0,1152])
        self.assertEqual(x["counts"]["copy"]["possible_spillover"],[1152,1152])
        self.assertNotIn("any_spillover_given_full_parse",x["counts"]["copy"])
    def test_status_exhaustive(self):
        states=("support","refute","open","conflict")
        for g,h,x,y in product(states,states,(*states,None),(*states,None)):
            s=status(g,h,x,y)
            if None in (x,y):self.assertEqual(s,"unresolved")
            elif g==h:self.assertEqual(s,"spillover" if x!=y else "preserved_correct" if x==g else "preserved_wrong")
            else:self.assertEqual(s,"changed_both_correct" if (x,y)==(g,h) else "missed_change" if x==y else "changed_wrong_endpoint")
        self.assertEqual(mask((False,None,"open"),(True,False,"open")),"1?0")
        with self.assertRaises(ValueError):truth_contract("role",("support",False,False),("refute",True,False))
    def test_fail_closed(self):
        p={r["id"]:predict(r,"gold") for r in self.r};p.pop(next(iter(p)))
        with self.assertRaises(ValueError):report(self.r,p)
if __name__=="__main__":unittest.main()
