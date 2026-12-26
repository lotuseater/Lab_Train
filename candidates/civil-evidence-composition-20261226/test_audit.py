import collections
import copy
import unittest
from build_audit import load_groups, materialize, audit, oracle, LABELS, words

class AuditTests(unittest.TestCase):
    def setUp(self):
        self.rows=materialize(load_groups())

    def test_four_states(self):
        self.assertEqual([oracle(x) for x in (["a+"],["a-"],[],["a+","b-"])],list(LABELS))

    def test_duplicate_root_rejected(self):
        with self.assertRaises(AssertionError): oracle(["a+","a+"])
        with self.assertRaises(AssertionError): oracle(["a+","a-"])

    def test_wrong_label_rejected(self):
        bad=copy.deepcopy(self.rows)
        bad[0]["label"]="unknown"
        with self.assertRaises(AssertionError): audit(bad)

    def test_split_leak_rejected(self):
        bad=copy.deepcopy(self.rows)
        bad[0]["split"]="test"
        with self.assertRaises(AssertionError): audit(bad)

    def test_duplicate_prompt_rejected(self):
        bad=copy.deepcopy(self.rows)
        bad[0]["prompt"]=bad[1]["prompt"]
        with self.assertRaises(AssertionError): audit(bad)

    def test_equal_bag_controls_and_full_audit(self):
        result=audit(self.rows)
        self.assertEqual(result["equal_bag_opposite_label_pairs"],12)
        self.assertEqual(result["rows"],{"train":112,"dev":64,"test":64})
        for lang in ("uk","en"):
            self.assertEqual(result["shortcuts"]["question_only"]["test_"+lang],[8,32])

if __name__=="__main__": unittest.main()
