import unittest
from trace_audit import evaluate,control_predictions,build_panel,cases,arithmetic
class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.p,cls.w=build_panel()
    def check(self,k):
        v=control_predictions(self.p,self.w,k);return evaluate(self.p,self.w,v["trace"],v["supplied"])
    def test_inventory_and_gold(self):
        x=self.check("gold")
        self.assertEqual(x["worlds"],1536);self.assertEqual(x["partition"]["joint_correct"],1536)
        self.assertEqual(x["inventory"]["undefined"],192);self.assertEqual(x["inventory"]["exchange:commutative"],896)
        self.assertEqual(x["inventory"]["exchange:sub_distinct"],448)
        for k in ("equal_operands","zero_operand","zero_result","exchange:sub_equal"):self.assertEqual(x["inventory"][k],0)
        self.assertEqual(x["unique_supplied_count"],234);self.assertEqual(sum(k*v for k,v in x["unique_supplied_multiplicity"].items()),1536)
    def test_reversed_gold_consistency_by_operator(self):
        x=self.check("reverse_selected_gold_result");self.assertEqual(x["partition"]["joint_correct"],0)
        self.assertEqual(x["partition"]["correct_scalar_wrong_selection_consistent"],1088)
        self.assertEqual(x["partition"]["correct_scalar_wrong_selection_inconsistent"],448)
        self.assertEqual(x["strata"]["op:sub/defined"]["own_consistency"],[0,448])
        for op in ("add","mul"):self.assertEqual(x["strata"]["op:"+op+"/defined"]["own_consistency"],[448,448])
    def test_reversed_own_computation(self):
        x=self.check("reverse_own_result");self.assertEqual(x["partition"]["correct_scalar_wrong_selection_consistent"],1088)
        self.assertEqual(x["partition"]["wrong_scalar_wrong_selection_consistent"],448)
        self.assertEqual(x["strata"]["all"]["own_consistency"],[1536,1536]);self.assertEqual(x["strata"]["all"]["selection_correct"],[0,1536])
    def test_invalid_slots_and_scalar(self):
        x=self.check("bad_slots_gold");self.assertEqual(x["partition"]["correct_scalar_invalid_selection"],1536)
        self.assertEqual(x["strata"]["all"]["scalar_given_invalid_selection"],[1536,1536])
        x=self.check("gold_slots_bad_scalar");self.assertEqual(x["partition"]["invalid_scalar_correct_selection"],1536)
        self.assertEqual(x["strata"]["all"]["scalar_given_correct_selection"],[0,1536])
    def test_absent_coverage_no_false_generalization(self):
        for pair,name in (((4,4),"sub_equal"),((1,0),"sub_distinct"),((None,3),"undefined")):
            self.assertEqual(cases("sub",pair),name)
            self.assertEqual(arithmetic("sub",pair)==arithmetic("sub",pair[::-1]),name!="sub_distinct")
        self.assertEqual(arithmetic("mul",(0,7)),0)
        self.assertEqual(arithmetic("add",(3,-3)),0)
        self.assertEqual(arithmetic("mul",(None,0)),None)
    def test_unique_vs_weighted(self):
        x=self.check("always_add");self.assertEqual(x["strata"]["all"]["supplied_world_correct"],[640,1536])
        self.assertEqual(x["unique_supplied"]["all"]["correct"],[138,234])
    def test_fail_closed(self):
        x=control_predictions(self.p,self.w,"gold");x["trace"].pop(next(iter(x["trace"])))
        with self.assertRaises(ValueError):evaluate(self.p,self.w,x["trace"],x["supplied"])
if __name__=="__main__":unittest.main()
