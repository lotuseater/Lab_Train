from collections import defaultdict
from pathlib import Path
import tempfile
import unittest

from extension import build, score
from panel import HERE, read, response


class RestorationTest(unittest.TestCase):
    def test_frozen_outputs(self):
        with tempfile.TemporaryDirectory() as temporary:
            out = Path(temporary)
            build(out)
            for file in out.iterdir():
                self.assertEqual(file.read_bytes(), (HERE / "restoration" / file.name).read_bytes(),
                                 file.name)

    def test_cutoffs_twins_and_nuisance_invariance(self):
        rows = read(HERE / "restoration/held-key.jsonl.gz")
        positions = defaultdict(set)
        comparisons = defaultdict(dict)
        for row in rows:
            world, obs, eff, arm = (row[k] for k in ("world_id", "observed", "effective", "arm"))
            positions[world, obs, eff, arm].add((row["answer"], tuple(row["evidence"]), tuple(row["equations"])))
            comparisons[world, obs, eff][arm] = row["answer"]
            if obs == 5:
                self.assertFalse({"END1", "NEW1"} & set(row["evidence"]))
            elif eff == 5 or row["mode"] == "withdrawn":
                self.assertIn("END1", row["evidence"])
                x = next(step for step in row["worked"] if step["id"] == "X")
                self.assertEqual(x["value"], 0)
            else:
                self.assertIn("NEW1", row["evidence"])
                self.assertNotIn("END1", row["evidence"])
            self.assertEqual(sum(n["field"].startswith("U") for n in row["statements"]), row["load"])
        self.assertEqual(len(positions), 48 * 4 * 3)
        self.assertTrue(all(len(results) == 1 for results in positions.values()))
        for only in comparisons.values():
            self.assertEqual(only["base"], only["stale"])
            self.assertNotEqual(only["base"], only["current"])

    def test_full_score(self):
        keys = read(HERE / "restoration/held-key.jsonl.gz")
        predictions = [dict(id=r["id"], answer=response(r["language"], r["equations"], r["evidence"], r["answer"]))
                       for r in keys]
        correct = score(keys, predictions)
        for group, count in (("bilingual_worlds", 48), ("cutoff_quartets", 288), ("value_twins", 384)):
            self.assertEqual(len(correct[group]), 6)
            self.assertTrue(all(totals["complete"] == count for totals in correct[group].values()))
        predictions[0]["answer"] += "\nextra explanation"
        self.assertEqual(score(keys, predictions)["rows"]["all"]["complete"], 6911)
