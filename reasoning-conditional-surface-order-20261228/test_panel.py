from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from build import HERE, build
from score import read, score


class SurfaceOrderTest(unittest.TestCase):
    def test_static_predictions_and_full_contrasts(self):
        keys = read(HERE / "data/held-key.jsonl.gz")
        gold = score(keys, {i: {"answer": k["answer"]} for i, k in keys.items()})
        quick = score(
            keys, {i: {"answer": k["position_only"]} for i, k in keys.items()}
        )
        self.assertEqual(
            Counter(k["verdict"] for k in keys.values()),
            {"true": 576, "false": 576, "unknown": 1152},
        )
        self.assertEqual(gold["complete_worlds"], 48)
        self.assertEqual(gold["pairs"]["flip/only_if"]["both_correct"], 384)
        self.assertEqual(quick["rows"]["all"]["correct"], 1536)
        self.assertEqual(quick["pairs"]["invariant/whenever"]["both_correct"], 0)
        self.assertEqual(quick["complete_worlds"], 0)

    def test_rebuild(self):
        with TemporaryDirectory() as out:
            target = Path(out)
            build(target)
            for source in (HERE / "data").iterdir():
                self.assertEqual(
                    source.read_bytes(), (target / source.name).read_bytes()
                )
