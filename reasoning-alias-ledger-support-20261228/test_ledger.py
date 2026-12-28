from collections import defaultdict
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from build import build
from score import encode, ignore_withdrawals, read, score

DATA = Path(__file__).parent / "data"


class LedgerTests(unittest.TestCase):
    def test_reproducible(self):
        with TemporaryDirectory() as tmp:
            out = Path(tmp)
            build(out)
            for path in DATA.iterdir():
                self.assertEqual((out / path.name).read_bytes(), path.read_bytes())

    def test_oracle_and_bad_support(self):
        keys = read(DATA / "held-key.jsonl.gz")
        answers = [
            {
                "id": k["id"],
                "answer": encode(k["status"], k["amount"], k["support"], k["language"]),
            }
            for k in keys
        ]
        self.assertEqual(score(keys, answers)["complete_worlds"], 24)
        a = next(a for a, k in zip(answers, keys, strict=True) if k["support"])
        a["answer"] = a["answer"].rsplit("\n", 1)[0] + "\nP99"
        report = score(keys, answers)
        self.assertEqual(report["rows"]["all"]["amount"], 960)
        self.assertEqual(report["rows"]["all"]["complete"], 959)

    def test_query_twins_and_single_status_edits(self):
        keys = {row["id"]: row for row in read(DATA / "held-key.jsonl.gz")}
        queries = defaultdict(set)
        cells = defaultdict(dict)
        for row in read(DATA / "held-input.jsonl.gz"):
            key = keys[row["id"]]
            group = key["group_id"], key["language"]
            link, amount = key["link_withdrawn"], key["amount_withdrawn"]
            queries[group, link, amount].add(row["prompt"].rsplit("\n", 1)[0])
            cells[group, key["task"]][link, amount] = row["prompt"].splitlines()
        self.assertTrue(all(len(prefixes) == 1 for prefixes in queries.values()))
        for cell in cells.values():
            for a, b in (
                ((0, 0), (1, 0)),
                ((0, 1), (1, 1)),
                ((0, 0), (0, 1)),
                ((1, 0), (1, 1)),
            ):
                changes = [
                    (x, y) for x, y in zip(cell[a], cell[b], strict=True) if x != y
                ]
                self.assertEqual(len(changes), 1)
                self.assertEqual(changes[0][0].replace(" Y", " N"), changes[0][1])

    def test_ignored_withdrawals(self):
        report = ignore_withdrawals(
            read(DATA / "held-input.jsonl.gz"), read(DATA / "held-key.jsonl.gz")
        )
        self.assertEqual(report["complete_worlds"], 0)
        self.assertEqual(report["pairs"]["link/changed"]["both_complete"], 0)
        self.assertEqual(report["pairs"]["amount/changed"]["both_complete"], 0)


if __name__ == "__main__":
    unittest.main()
