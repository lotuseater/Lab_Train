import json
from pathlib import Path
import tempfile
import unittest

from certify_rules import certified
from merge_readout import HERE, branch_merges, build, classify, load, score


def synthetic(rules):
    return dict(statements=[("r_fact", dict(who="Ada", trait="x")), *rules],
                question=["q_logic", dict(who="Ada", trait="q")], answer="true")


def implies(a, b):
    return "r_if", dict(trait=a, trait2=b)


def both(a, b):
    return "r_and", dict(trait=a, trait2=b, trait3="q")


class MergeReadoutTest(unittest.TestCase):
    def setUp(self):
        self.module = load("w72-tollens")

    def analyze(self, row):
        gold, indices = certified(self.module, row)
        return classify(self.module, row, dict(exact_verdict=gold, mandatory_statement_indices=indices))

    def test_distinct_inference_branches_and_serial_conjunction(self):
        diamond = synthetic([implies("x", "a"), implies("x", "b"), both("a", "b")])
        self.assertEqual(self.analyze(diamond)["mandatory_branch_merge_indices"], [3])
        serial = synthetic([implies("x", "a"), implies("a", "b"), both("a", "b")])
        self.assertEqual(branch_merges(serial), {3: "dependent-premises"})
        with_fact = synthetic([implies("x", "a"), both("x", "a")])
        self.assertEqual(branch_merges(with_fact), {2: "fact-premise"})

    def test_alternative_merges_are_required_as_a_class(self):
        row = synthetic([implies("x", a) for a in "abcd"] + [both("a", "b"), both("c", "d")])
        marked = self.analyze(row)
        self.assertEqual(marked["mandatory_branch_merges"], 0)
        self.assertTrue(marked["branch_merge_class_required"])

    def test_rebuild_and_w72_binned_readout(self):
        with tempfile.TemporaryDirectory() as temporary:
            out = Path(temporary)
            build(out)
            for path in out.iterdir():
                self.assertEqual(path.read_bytes(), (HERE / "data" / path.name).read_bytes(), path.name)
        audit = json.loads((HERE / "data/MERGE-READOUT.json").read_text())
        self.assertEqual(audit["followup"]["w72_held_depth_ge_4"],
                         {"rows": 118, "certified": 95, "mean_mandatory_over_stated": 1.0})
        rows = [r for r in self.module.read(HERE / "data/rule-merge-ledger.jsonl.gz")
                if r["source"] == "w72/held_all"]
        results = score(rows, [dict(id=r["id"], answer=r["answer"]) for r in rows])
        self.assertEqual(sum(v["correct"] for k, v in results.items() if k.startswith("mandatory/")), 258)
