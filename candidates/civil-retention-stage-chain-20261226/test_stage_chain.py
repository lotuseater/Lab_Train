"""Synthetic regression of exact-origin, trajectory and alignment gates."""
import copy,unittest
from stage_chain import *
from stage_controls import receipts

class Stage(unittest.TestCase):
    def test_source_pins(self):
        verify_sources()
    def test_moving_loss_aggregate(self):
        x=report(receipts("moving_loss"));q=x["chain"]
        self.assertTrue(x["common_original_raw_exact"])
        self.assertEqual(q["trajectories"]["whole_correct"]["patterns"],{"1011":16,"1101":16,"1110":16,"1111":48})
        for a,b in (("parent","child"),("child","long")):
            t=q["trained_pairwise"][a+"_to_"+b]["metrics"]["whole_correct"]
            self.assertEqual((t["rows"]["before"],t["rows"]["after"],t["rows"]["regressed"],t["rows"]["improved"]),(80,80,16,16))
            self.assertEqual(t["authored_groups"]["both_gain_and_regression"],16)
        self.assertEqual(q["whole_pair_trajectories"]["base_changed"]["patterns"],{"1001":16,"1111":16})
    def test_original_drift_block_even_equal_score(self):
        x=report(receipts("original_drift"))
        self.assertFalse(x["common_original_raw_exact"]);self.assertIsNone(x["chain"])
        self.assertEqual(x["original_exact"]["child"]["exact_rows"],80)
        self.assertEqual(x["original_drift"]["child"]["metrics"]["whole_correct"]["rows"]["regressed"],0)
        self.assertEqual(x["original_drift"]["child"]["metrics"]["whole_correct"]["rows"]["before"],96)
    def test_prefix_and_gap(self):
        r=receipts("moving_loss")
        self.assertEqual(report({"parent":r["parent"],"child":r["child"]})["missing_stages"],["long"])
        self.assertIsNone(report({"parent":r["parent"]})["chain"])
        with self.assertRaises(ValueError):report({"parent":r["parent"],"long":r["long"]})
        with self.assertRaises(ValueError):report({"child":r["child"]})
    def test_format_separate(self):
        x=report(receipts("format_repair"));c=x["chain"]
        self.assertEqual(c["trajectories"]["whole_correct"]["patterns"],{"1101":16,"1111":80})
        self.assertEqual(c["trajectories"]["first_correct"]["patterns"],{"1111":96})
        self.assertTrue(x["stop_metrics_omitted"])
    def test_gain_then_loss(self):
        x=report(receipts("return_loss"));t=x["chain"]["trajectories"]["whole_correct"]
        self.assertEqual(t["rows_gain_then_loss"],16)
        self.assertEqual(t["rows_loss_then_gain"],32)
    def test_reject_cut_missing_and_duplicates(self):
        for mode in ("cut","missing","duplicate","reference","foreign"):
            r=receipts("moving_loss");s=r["child"]["compare"]["text"]["samples"]
            if mode=="cut":s[0]["prompt"]=s[0]["prompt"].split("\n")[-1]
            elif mode=="missing":s.pop()
            elif mode=="duplicate":s.append(copy.deepcopy(s[0]))
            elif mode=="reference":s[0]["reference_answer"]="\nwrong"
            elif mode=="foreign":s[0]["id"]="foreign"
            with self.subTest(mode=mode),self.assertRaises(ValueError):report(r)
    def test_pointer(self):
        import json
        r=receipts("moving_loss")
        r["child"]={"result":json.dumps(r["child"])}
        self.assertIsNotNone(report(r,{"child":"/result/compare"})["chain"])
        with self.assertRaises(ValueError):report(r)
if __name__=="__main__":unittest.main()
