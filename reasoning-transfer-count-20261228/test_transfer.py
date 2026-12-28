from itertools import product
from pathlib import Path
import random
import tempfile
import unittest

from audit_words import ledger as historical
from build import build, ledger, world
from score import read, score
from verify_text import verify


class TransferTests(unittest.TestCase):
    def test_historical_direction_and_target_projection(self):
        row = {
            "question": ["q_count", {"items": "tokens", "who": "D"}],
            "statements": [
                ["c_start", {"items": "tokens", "n": 10, "who": "D"}],
                ["c_start", {"items": "tokens", "n": 8, "who": "F"}],
                ["c_give", {"n": 4, "who": "D", "other": "F"}],
                ["c_find", {"n": 3, "who": "D"}],
            ],
            "answer": "9",
        }
        _, _, counts = historical(row)
        self.assertEqual(counts["answer"], 9)
        self.assertEqual(counts["ignore_transfers"], 13)
        self.assertEqual(counts["reverse_transfers"], 17)
        row["statements"][2][1]["n"] = 11
        with self.assertRaisesRegex(ValueError, "negative"):
            historical(row)

    def test_grid_and_exports(self):
        for held in (False, True):
            for seed in range(20):
                query, starts, _, moves = world(random.Random(seed), held)
                values = {c: ledger(starts, query, moves(*c)) for c in product((0, 1), repeat=3)}
                self.assertEqual(len({answer for answer, _ in values.values()}), 4)
                for direction, item in product((0, 1), repeat=2):
                    self.assertEqual(values[direction, item, 0], values[direction, item, 1])

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for name in ("one", "two"):
                build(root / name, 2026122805, 1, 1)
            for file in (root / "one").iterdir():
                self.assertEqual(file.read_bytes(), (root / "two" / file.name).read_bytes())
            self.assertEqual(verify(root / "one"), {
                "train_counts_and_traces_match": 48,
                "held_counts_and_traces_match": 96,
            })
            inputs = list(read(root / "one" / "held-input.jsonl.gz"))
            keys = list(read(root / "one" / "held-key.jsonl.gz"))
            self.assertEqual([row["id"] for row in inputs], [row["id"] for row in keys])
            self.assertTrue(all(set(row) == {"id", "prompt"} for row in inputs))
            ideal = [{"id": row["id"], "answer": str(row["count"]) + "\n" + " ".join(map(str, row["trace"]))}
                     for row in keys]
            result = score(keys, ideal)
            self.assertEqual(result["complete_worlds"], 3)
            self.assertTrue(all(metrics["both_joint_right"] == metrics["pairs"] for metrics in result["pairs"].values()))
            counts = [{"id": row["id"], "answer": str(row["count"])} for row in keys]
            separate = score(keys, counts)
            self.assertEqual(separate["rows"]["overall"]["count_right"], 96)
            self.assertEqual(separate["rows"]["overall"]["trace_right"], 0)
            self.assertEqual(separate["complete_worlds"], 0)
            with self.assertRaisesRegex(ValueError, "duplicate"):
                score(keys, ideal + ideal[:1])


if __name__ == "__main__":
    unittest.main()
