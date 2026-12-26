import unittest,copy,json,tempfile
from pathlib import Path
from collections import Counter
from panel import build_panel,original,verify_sources,verify_supplied,CLARIFY,atom
from score_views import report,read,parse_trace,parse_supplied,BAD,missing_category
from controls import controls,run
class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.p,cls.w=build_panel()
        cls.gold,cls.ori=controls(cls.p,cls.w,"gold")
    def test_exact_coverage_and_dedup(self):
        self.assertEqual({k:len(v) for k,v in self.p.items()},{"trace":1536,"supplied":234,"missing_scope":768})
        self.assertEqual(len(self.w),1536)
        self.assertEqual(len({w["old_select"] for w in self.w}),1536)
        self.assertEqual(len({w["old_compute"] for w in self.w}),1536)
        self.assertEqual(set(Counter(w["missing_scope"] for w in self.w).values()),{2})
        self.assertGreater(max(Counter(w["supplied"] for w in self.w).values()),1)
        self.assertEqual(len({w["group_id"] for w in self.w}),6)
    def test_gold(self):
        q=report(self.p,self.w,self.gold,self.ori);c=q["counts"]
        self.assertEqual(c["all:trace_joint"],[1536,1536])
        self.assertEqual(c["all:trace_arithmetic_given_correct_selection"],[1536,1536])
        self.assertEqual(c["supplied_unique"],[234,234])
        self.assertEqual(c["missing_scope_clarification"],[768,768])
        self.assertEqual(q["original_frozen_score"]["counts"]["rows"],[3072,3072])
        self.assertEqual(c["withdrawal_applies:trace_missing_recall"],[192,192])
    def test_source_and_derived_context(self):
        old=original();src={x["id"]:x for z in old.values() for x in z.values()}
        p={a:{r["id"]:r["prompt"] for r in rr} for a,rr in self.p.items()}
        for w in self.w:
            expect=src[w["old_select"]]["prompt"].rsplit("\n",1)[0]
            for a in ("trace","missing_scope"):
                self.assertEqual(p[a][w[a]].rsplit("\n",1)[0],expect)
            self.assertNotIn("«",p["missing_scope"][w["missing_scope"]].splitlines()[-1])
            self.assertEqual(verify_supplied(p["supplied"][w["supplied"]]),(tuple(w["selected"]),w["operation"],w["result"]))
    def test_wrong_selection_consistent_vs_correct_result(self):
        pred,ori=controls(self.p,self.w,"stale_trace");q=report(self.p,self.w,pred,ori)["counts"]
        self.assertEqual(q["all:trace_selection"],[1152,1536])
        self.assertEqual(q["all:trace_arithmetic_given_correct_selection"],[1152,1152])
        self.assertEqual(q["all:trace_consistency_given_wrong_selection"],[384,384])
        self.assertEqual(q["all:original_result_given_separate_correct_selection"],[1536,1536])
        pred,ori=controls(self.p,self.w,"reverse_selected_gold_result");q=report(self.p,self.w,pred,ori)["counts"]
        self.assertEqual(q["all:trace_selection"],[0,1536])
        self.assertEqual(q["all:trace_result"],[1536,1536])
        self.assertEqual(q["all:trace_correct_result_given_wrong_selection"],[1536,1536])
        self.assertLess(q["all:trace_consistency_given_wrong_selection"][0],1536)
    def test_missing_scope_not_withdrawal(self):
        pred,ori=controls(self.p,self.w,"missing_scope_all_unknown");q=report(self.p,self.w,pred,ori)
        self.assertEqual(q["missing_scope_categories"],{"all_unknown":768})
        self.assertEqual(q["counts"]["withdrawal_applies:trace_missing_recall"],[192,192])
        self.assertEqual(q["counts"]["missing_scope_clarification"],[0,768])
        pred,ori=controls(self.p,self.w,"guess_scope");q=report(self.p,self.w,pred,ori)
        self.assertEqual(q["missing_scope_categories"],{"guessed_values":768})
    def test_grammar(self):
        self.assertEqual(parse_trace("uk","уточніть"),("clarify",None,BAD))
        self.assertEqual(parse_trace("en","? 2 ?"),("triple",(None,2),None))
        self.assertEqual(parse_trace("en","1 2 extra"),("triple",(1,2),BAD))
        self.assertEqual(parse_trace("en","P=1 Q=2 3"),("triple",None,3))
        self.assertEqual(parse_trace("en","1 2 3 because"),("invalid",None,BAD))
        self.assertIs(parse_supplied("5 because"),BAD)
        self.assertEqual(missing_category("uk","clarify"),"invalid")
        for s in ("P=1; Q=2. no expression","P=1; P=2. P + Q","P=1; Q=2. P + Q P - Q"):
            with self.assertRaises(ValueError):verify_supplied(s)
    def test_incomplete_and_duplicate(self):
        x=copy.deepcopy(self.gold);x["supplied"].pop(next(iter(x["supplied"])))
        with self.assertRaises(ValueError):report(self.p,self.w,x)
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"x"
            for v in ['{"id":"a","id":"b","answer":"1"}','{"id":"a","answer":"1"}\n{"id":"a","answer":"2"}']:
                p.write_text(v)
                with self.assertRaises(ValueError):read(p)
    def test_group_macro(self):
        q=report(self.p,self.w,self.gold)
        self.assertEqual(q["descriptive_group_macro"]["trace_joint"],dict(groups=6,macro=1.,leave_one_group_out_range=[1.,1.]))
        self.assertEqual(len(q["per_form"]),2)
        self.assertEqual(sum(x["trace_joint"][1] for x in q["per_group"].values()),1536)
    def test_pins(self):verify_sources()
if __name__=="__main__":unittest.main()
