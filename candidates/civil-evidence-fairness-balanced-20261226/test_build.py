import copy
import unittest
from collections import Counter
from build import build, validate, audit, evidence_label, f_label, e_worlds, E_LABELS, feature_ceiling, bag
from diagnostics import compare
from inverse_check import check, get_tables
from score import score

class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows=build()

    def test_counts(self):
        report=audit(self.rows)
        self.assertEqual(sum(x["rows"] for b in report["banks"].values() for x in b.values()),1152)
        self.assertEqual(report["banks"]["evidence"]["test"]["worlds"],48)
        self.assertEqual(report["banks"]["ethics"]["test"]["worlds"],24)

    def test_all_evidence_states(self):
        expected={("p","p"):"supported",("p","u"):"supported",("u","p"):"supported",
                  ("n","n"):"refuted",("n","u"):"refuted",("u","n"):"refuted",
                  ("u","u"):"unknown",("p","n"):"conflicting",("n","p"):"conflicting"}
        for k,v in expected.items():self.assertEqual(evidence_label(*k),v)
        w=list(e_worlds("test"))
        self.assertEqual(Counter(x[0] for x in w),Counter(dict.fromkeys(E_LABELS,4)))
        self.assertEqual(len({(x[2],x[3]) for x in w}),16)

    def test_fairness_rule(self):
        self.assertEqual(f_label(0,0),"consistent")
        self.assertEqual(f_label(1,1),"consistent")
        self.assertEqual(f_label(0,1),"inconsistent")
        self.assertEqual(f_label(1,0),"inconsistent")

    def test_bag_ceiling(self):
        for task,correct in (("evidence",48),("ethics",48)):
            rows=[r for r in self.rows if r["split"]=="test" and r["task"]==task]
            self.assertEqual(feature_ceiling(rows,lambda r:bag(r["prompt"])),(correct,len(rows)))

    def test_wrong_evidence_rejected(self):
        rows=copy.deepcopy(self.rows)
        rows[0]["target_states"]=["n","n"]
        with self.assertRaises(AssertionError):validate(rows)

    def test_wrong_ethics_label_rejected(self):
        rows=copy.deepcopy(self.rows)
        r=next(r for r in rows if r["task"]=="ethics")
        r["decision_assignment"]=1-r["decision_assignment"]
        with self.assertRaises(AssertionError):validate(rows)

    def test_shortcut_rejected(self):
        rows=copy.deepcopy(self.rows)
        rows[0]["prompt"]+=" ABC"
        with self.assertRaises(AssertionError):validate(rows)

    def test_leak_rejected(self):
        rows=copy.deepcopy(self.rows)
        rows[0]["split"]="test"
        with self.assertRaises(AssertionError):validate(rows)

    def test_duplicate_rejected(self):
        rows=copy.deepcopy(self.rows)
        rows[0]["prompt"]=rows[1]["prompt"]
        with self.assertRaises(AssertionError):validate(rows)

    def test_reverse_parse_all(self):
        tables=get_tables()
        for r in self.rows:self.assertEqual(check(r,tables),r["label"])

    def test_reverse_parse_detects_metadata_corruption(self):
        tables=get_tables()
        r=copy.deepcopy(self.rows[0])
        r["sources"][0][0],r["sources"][0][1]=r["sources"][0][1],r["sources"][0][0]
        with self.assertRaises(ValueError):check(r,tables)
        r=copy.deepcopy(next(r for r in self.rows if r["task"]=="ethics"))
        r["attribute_assignment"]=1-r["attribute_assignment"]
        with self.assertRaises(ValueError):check(r,tables)

    def test_paired_scoring_controls(self):
        rows=[r for r in self.rows if r["split"]=="test"]
        perfect=score(rows,{r["id"]:r["label"] for r in rows})
        self.assertEqual(perfect["correct"],288)
        self.assertEqual(perfect["all_rows_correct_groups"],6)
        attr=perfect["banks"]["ethics"]["attribute_assignment_flip"]
        self.assertEqual(attr["both_correct"],48)
        collapse=score(rows,{r["id"]:"supported" if r["task"]=="evidence" else "consistent" for r in rows})
        self.assertEqual(collapse["correct"],96)
        self.assertEqual(collapse["all_rows_correct_groups"],0)
        attr=collapse["banks"]["ethics"]["attribute_assignment_flip"]
        self.assertEqual(attr["relation_correct"],48)
        self.assertEqual(attr["both_correct"],24)
        self.assertEqual(collapse["banks"]["ethics"]["decision_assignment_flip"]["relation_correct"],0)
        missing=score(rows,{})
        self.assertEqual(missing["correct"],0)
        self.assertEqual(missing["missing"],288)
        self.assertEqual(missing["banks"]["ethics"]["attribute_assignment_flip"]["relation_correct"],0)

    def test_overlap_fixture(self):
        a=[dict(id="x",prompt="one two three four five six")]
        self.assertEqual(compare(a,a)["exact_matches"],1)
        self.assertEqual(compare(a,a)["word5_jaccard_max"],1.0)
        self.assertEqual(compare(a,[dict(id="y",prompt="different text here")])["word5_jaccard_max"],0)

if __name__=="__main__":unittest.main()
