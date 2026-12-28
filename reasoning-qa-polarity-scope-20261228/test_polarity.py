from collections import defaultdict
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from build import build, parsed
from score import read, score

DATA = Path(__file__).parent / "data"


class PolarityTest(unittest.TestCase):
    def test_rebuild_and_balanced_classes(self):
        with TemporaryDirectory() as tmp:
            build(Path(tmp))
            for file in DATA.iterdir():
                self.assertEqual(
                    file.read_bytes(), (Path(tmp) / file.name).read_bytes()
                )
        keys = read(DATA / "held-key.jsonl.gz")
        for verdict in ("true", "false", "unknown"):
            self.assertEqual(sum(row["verdict"] == verdict for row in keys), 96)

    def test_flipping_both_polarities_preserves_the_formal_record(self):
        keys = {k["id"]: k for k in read(DATA / "held-key.jsonl.gz")}
        groups = defaultdict(dict)
        for row in read(DATA / "held-input.jsonl.gz"):
            k = keys[row["id"]]
            cells = groups[k["group_id"], k["language"], k["swap"], k["target"]]
            cells[k["echo"]] = (
                row["prompt"],
                parsed(row["prompt"], "held", k["language"]),
                k["label"],
            )
        self.assertEqual(len(groups), 144)
        for cell in groups.values():
            self.assertNotEqual(cell[0][0], cell[1][0])
            self.assertEqual(cell[0][1:], cell[1][1:])

    def test_scorer_separates_flip_from_invariance(self):
        keys = read(DATA / "held-key.jsonl.gz")
        results = score(keys, [{"id": k["id"], "answer": k["label"]} for k in keys])
        self.assertEqual(results["complete_worlds"], 12)
        self.assertEqual(results["pairs"]["rule_sign/flip"]["both_correct"], 96)
        self.assertEqual(results["pairs"]["reply_echo/invariant"]["both_correct"], 144)
        shortcut = score(
            keys, [{"id": k["id"], "answer": k["reply_only"]} for k in keys]
        )
        self.assertEqual(shortcut["complete_worlds"], 0)
        self.assertLess(shortcut["pairs"]["reply_echo/invariant"]["both_correct"], 144)


if __name__ == "__main__":
    unittest.main()
