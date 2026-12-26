import unittest
from rule_bridge import RuleDev,PAIR_NAMES,pair_members,grade_arm,compare,bridge,GOLD
from rule_controls import control
class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.d=RuleDev()
    def test_pairs(self):
        self.assertEqual({k:len(list(pair_members(self.d,k))) for k in PAIR_NAMES},
                         dict(base_changed=32,base_irrelevant=32,missing_partial_decided=32,permutation_all=32,
                              permutation_asymmetric=20,permutation_symmetric=12))
    def test_receipt_exact(self):
        d=self.d;receipt={"compare":{"text":{"samples":[dict(id=r["id"],prompt=r["prompt"],reference_answer="\n"+r["answer"],
                   original=r["answer"],trained=r["answer"]) for r in reversed(d.rows)]}}}
        a,b=bridge.lab_arms(receipt,d.rows)
        self.assertEqual(set(a),set(d.by));self.assertTrue(all(x["finish_reason"]=="unknown" for x in a.values()))
        receipt["compare"]["text"]["samples"][0]["prompt"]+=" "
        with self.assertRaises(ValueError):bridge.lab_arms(receipt,d.rows)
        receipt["compare"]["text"]["samples"].pop()
        with self.assertRaises(ValueError):bridge.lab_arms(receipt,d.rows)
    def test_frozen_whole(self):
        d=self.d;a=control(d,"gold");r={i:GOLD[d.by[i]["answer"]] for i in a}
        g=grade_arm(d,a,r)
        self.assertEqual(sum(x["whole_correct"] for x in g.values()),224)
        self.assertEqual(compare(d,g,g)["paired"]["whole_correct"]["rows"]["regressed"],0)
        a.pop(next(iter(a)))
        with self.assertRaises(ValueError):grade_arm(d,a,r)
if __name__=="__main__":unittest.main()
