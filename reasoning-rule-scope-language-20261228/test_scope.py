from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from build import LABELS, build
from score import read, score

DATA = Path(__file__).parent / "data"


class ScopeTests(unittest.TestCase):
    def test_rebuild_and_verdict_balance(self):
        with TemporaryDirectory() as scratch:
            build(Path(scratch))
            for path in DATA.iterdir():
                self.assertEqual(
                    path.read_bytes(), (Path(scratch) / path.name).read_bytes()
                )
        keys = read(DATA / "dev-key.jsonl.gz")
        for d in range(2, 6):
            self.assertEqual(sum(k["matched_depth"] == d for k in keys), 576)
        for verdict in ("true", "false", "unknown"):
            self.assertEqual(sum(k["verdict"] == verdict for k in keys), 768)

    def test_oracles_and_target_aware_bag_control(self):
        keys = read(DATA / "dev-key.jsonl.gz")
        gold = [{"id": k["id"], "answer": k["label"]} for k in keys]
        r = score(keys, gold)
        self.assertEqual(r["complete_worlds"], 48)
        self.assertEqual(r["pairs"]["alternate/relevant/flip"]["both_correct"], 384)
        self.assertEqual(
            r["pairs"]["alternate/distractor/invariant"]["both_correct"], 576
        )
        blind = [
            {
                "id": k["id"],
                "answer": LABELS[k["language"]][2 if k["target"] == 2 else 0],
            }
            for k in keys
        ]
        r = score(keys, blind)
        self.assertEqual(r["rows"]["all"]["correct"], 1536)
        self.assertEqual(r["complete_worlds"], 0)
        self.assertEqual(r["pairs"]["alternate/relevant/flip"]["prediction_changed"], 0)

    def test_wording_specific_failure_detected(self):
        keys = read(DATA / "dev-key.jsonl.gz")
        answers = [
            {
                "id": k["id"],
                "answer": (
                    k["label"] if k["form"] == "canonical" else LABELS[k["language"]][2]
                ),
            }
            for k in keys
        ]
        r = score(keys, answers)
        self.assertEqual(r["pairs"]["wording"]["lost"], 768)
        self.assertEqual(r["rows"]["canonical"]["correct"], 1152)
        self.assertEqual(r["rows"]["alternate"]["correct"], 384)


if __name__ == "__main__":
    unittest.main()
