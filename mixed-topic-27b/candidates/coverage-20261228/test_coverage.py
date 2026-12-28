import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from build import build
from graph import oracle
from score import ANSWERS, read, score


DATA = Path(__file__).parent / "data"


class CoverageTest(unittest.TestCase):
    def test_signed_logic(self):
        rules = [(("A", "B"), "C"), (("D",), "-C")]
        self.assertEqual(oracle(("A",), rules, "C"), "unknown")
        self.assertEqual(oracle(("A", "B"), rules, "C"), "true")
        self.assertEqual(oracle(("D",), rules, "C"), "false")
        with self.assertRaisesRegex(ValueError, "inconsistent"):
            oracle(("A", "B", "D"), rules, "C")

    def test_frozen_build(self):
        with TemporaryDirectory() as tmp:
            out = Path(tmp)
            build(out)
            self.assertEqual(set(p.name for p in DATA.iterdir()), set(p.name for p in out.iterdir()))
            for path in DATA.iterdir():
                self.assertEqual(path.read_bytes(), (out / path.name).read_bytes(), path.name)

    def test_graph_scoring_missing(self):
        keys = read(DATA / "graph-held-key.jsonl.gz")
        localized = {(lang, verdict): word for lang, labels in ANSWERS.items() for word, verdict in labels.items()}
        outputs = [{"id": row["id"], "answer": localized[row["language"], row["verdict"]]} for row in keys]
        report = score(keys, outputs)
        self.assertEqual(report["complete_worlds"], 60)
        self.assertEqual(report["pairs"]["both_sides_correct"], 960)
        self.assertEqual(score(keys, outputs[1:])["complete_worlds"], 59)

    def test_prose_group_and_critical_error(self):
        keys = read(DATA / "prose-held-key.jsonl.gz")
        outputs = [{"id": row["id"], "criteria": [True] * 3, "critical_error": False} for row in keys]
        self.assertEqual(score(keys, outputs, prose=True)["complete_worlds"], 60)
        outputs[0]["critical_error"] = True
        self.assertEqual(score(keys, outputs, prose=True)["complete_worlds"], 59)

    def test_source_and_held_families_disjoint(self):
        a = read(DATA / "prose-train.jsonl.gz")
        b = read(DATA / "prose-held-key.jsonl.gz")
        self.assertTrue({x["source_family"] for x in a}.isdisjoint(x["family"] for x in b))
        self.assertTrue({x["group_id"] for x in a}.isdisjoint(x["group_id"] for x in b))
        checks = json.loads((DATA / "MANIFEST.json").read_text())
        self.assertEqual(checks["reports"]["graph/held"]["unary_complete_worlds"], 0)


if __name__ == "__main__":
    unittest.main()
