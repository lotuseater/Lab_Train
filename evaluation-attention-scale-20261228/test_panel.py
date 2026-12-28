from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from build import HERE, build, worlds
from score import paired, read, score


class AttentionScreenTest(unittest.TestCase):
    def test_deterministic_worlds_and_splits(self):
        entries = worlds()
        keys = [entry[1] for entry in entries]
        self.assertEqual(len(entries), 4096)
        self.assertEqual(len({key["world_id"] for key in keys}), 4096)
        cells = Counter((k["family"], k["language"], k["length"]) for k in keys)
        self.assertEqual(len(cells), 16)
        self.assertEqual(set(cells.values()), {256})
        with TemporaryDirectory() as tmp:
            target = Path(tmp)
            build(target)
            for expected in (HERE / "data").iterdir():
                self.assertEqual(
                    expected.read_bytes(), (target / expected.name).read_bytes()
                )

    def test_answer_and_record_have_separate_metrics(self):
        k = list(read(HERE / "data/held-key.jsonl.gz").values())[0]
        ident = k["id"]
        keys = {ident: k}
        gold = {ident: {"answer": k["answer"], "record": k["record"]}}
        altered = {
            ident: {"answer": k["answer"] + " because...", "record": k["record"]}
        }
        report = score(keys, {"candidate": gold, "reference": altered})["groups"]["all"]
        self.assertEqual(report["arms"]["reference"]["free_correct"], 0)
        self.assertEqual(report["arms"]["reference"]["record_correct"], 1)
        self.assertEqual(report["free_paired"]["paired_ci95_pp"], [100, 100])
        self.assertEqual(report["record_paired"]["paired_ci95_pp"], [0, 0])

    def test_exact_pair_units_and_strict_row_identity(self):
        r = paired([True, True, True, False], [False, False, True, True])
        self.assertEqual((r["wins"], r["losses"], r["delta_pp"]), (2, 1, 25))
        decisive = paired([True] * 2048, [False] * 2048)
        self.assertIsNone(decisive["mcnemar_exact_p"])
        self.assertLess(decisive["mcnemar_exact_log10_p"], -615)
        k = list(read(HERE / "data/held-key.jsonl.gz").values())[0]
        with self.assertRaisesRegex(ValueError, "exactly the held IDs"):
            score({k["id"]: k}, {"candidate": {"bad": {"answer": "4"}}})
