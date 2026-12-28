from collections import defaultdict
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from build import build, read, sql_answer
from score import score

DATA = Path(__file__).parent / "data"


class MultiplicityTests(unittest.TestCase):
    def test_rebuild(self):
        with TemporaryDirectory() as scratch:
            build(Path(scratch))
            for path in DATA.iterdir():
                self.assertEqual(
                    path.read_bytes(), (Path(scratch) / path.name).read_bytes()
                )

    def test_pair_grid_and_scorer(self):
        keys = read(DATA / "key.jsonl.gz")
        cells = defaultdict(dict)
        for k in keys:
            cells[k["group_id"], k["language"]][
                k["fanout"], k["new_payment"], k["duplicate"]
            ] = k
        for cell in cells.values():
            unchanged = cell[0, False, False]
            newer = cell[0, True, False]
            self.assertEqual(newer["support"], [*unchanged["support"], "P99"])
            self.assertGreater(newer["amount"], unchanged["amount"])
            for cow, key in cell.items():
                expected = newer if cow[1] else unchanged
                self.assertEqual(
                    (key["amount"], key["support"]),
                    (expected["amount"], expected["support"]),
                )
        gold = [
            {"id": k["id"], "answer": f"{k['amount']}\n{' '.join(k['support'])}"}
            for k in keys
        ]
        result = score(keys, gold)
        self.assertEqual(result["rows"]["all"]["complete"], 768)
        self.assertEqual(result["complete_worlds"], 24)
        self.assertEqual(result["pairs"]["fanout/0-to-64"]["pairs"], 192)
        base_only = [
            {"id": k["id"], "answer": f"{b['amount']}\n{' '.join(b['support'])}"}
            for k in keys
            for b in (cells[k["group_id"], k["language"]][0, False, False],)
        ]
        self.assertEqual(
            score(keys, base_only)["pairs"]["new_payment"]["both_correct"], 0
        )

    def test_repeat_id_is_exactly_once_and_conflicts_fail(self):
        keys = {k["id"]: k for k in read(DATA / "key.jsonl.gz")}
        row = next(
            row for row in read(DATA / "input.jsonl.gz") if keys[row["id"]]["duplicate"]
        )
        key = keys[row["id"]]
        lines = row["prompt"].splitlines()
        payment = lines[-3]
        corrupt = payment.rstrip(".").rsplit(" ", 1)[0] + " 999."
        lines[-3] = corrupt
        with self.assertRaisesRegex(ValueError, "conflicting publications"):
            sql_answer("\n".join(lines), key["language"])
        answer = {
            "id": key["id"],
            "answer": f"{key['amount']}\n{' '.join([*key['support'],key['duplicate_id']])}",
        }
        report = score(list(keys.values()), [answer])
        self.assertEqual(report["rows"]["all"]["amount"], 1)
        self.assertEqual(report["rows"]["all"]["complete"], 0)


if __name__ == "__main__":
    unittest.main()
