from collections import defaultdict
import unittest

from build import sql_oracle
from score import encode, read
from text_controls import ARMS, OUT, parent, recode, score


class TextControlsTest(unittest.TestCase):
    def test_frozen_arms_preserve_truth_and_positions(self):
        keys = {row["id"]: row for row in read(OUT / "key.jsonl.gz")}
        positions = defaultdict(dict)
        for row in read(OUT / "positions.jsonl.gz"):
            key = keys[row["id"]]
            positions[key["parent"]][key["arm"]] = row
        self.assertEqual(len(positions), 96)
        for arms in positions.values():
            self.assertEqual(set(arms), set(ARMS))
            a, u, s = (arms[arm] for arm in ARMS)
            self.assertEqual(a["prompt_tokens"], u["prompt_tokens"])
            self.assertEqual(a["prompt_tokens"], s["prompt_tokens"])
            self.assertEqual(u["unrelated_replacement"], a["stale"])
            self.assertEqual(s["current"], a["stale"])
            self.assertEqual(s["stale"], a["current"])
        _, source_keys = parent()
        originals = {k["id"]: k for k in source_keys}
        for row in read(OUT / "input.jsonl.gz"):
            key = keys[row["id"]]
            before = originals[key["parent"]]
            gold = (before["included"], before["total"], before["support"])
            self.assertEqual(
                sql_oracle(
                    recode(row["prompt"], key["language"]), "held", key["language"]
                ),
                gold,
            )

    def test_paired_recovery_and_stale_citation(self):
        keys = read(OUT / "key.jsonl.gz")
        rows = []
        for key in keys:
            support = key["support"]
            if key["arm"] == "retained" and key["phase"] == 2:
                support = [key["stale_directive"], support[1]]
            rows.append(
                {
                    "id": key["id"],
                    "answer": encode(key["included"], key["total"], support),
                }
            )
        result = score(keys, rows)
        self.assertEqual(result["rows"]["retained"]["stale_citation"], 48)
        self.assertEqual(result["pairs"]["unrelated"]["gained"], 48)
        self.assertEqual(result["pairs"]["swapped"]["gained"], 48)
        self.assertEqual(result["rows"]["retained"]["total"], 96)
        self.assertEqual(result["complete_worlds"], 0)

    def test_full_receipt_required(self):
        keys = read(OUT / "key.jsonl.gz")
        with self.assertRaisesRegex(ValueError, "one prediction"):
            score(keys, [])


if __name__ == "__main__":
    unittest.main()
