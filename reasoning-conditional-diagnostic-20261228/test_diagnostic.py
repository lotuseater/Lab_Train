from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from audit import update_mass
from build import build, enumerate_draws, generate, measures, parse
from score import example, read, score


DATA = Path(__file__).parent / "data"


class DiagnosticTests(unittest.TestCase):
    def test_frozen_rebuild(self):
        with TemporaryDirectory() as directory:
            out = Path(directory)
            build(out)
            for f in DATA.iterdir():
                self.assertEqual(f.read_bytes(), (out / f.name).read_bytes())

    def test_visible_enumeration(self):
        for row, key in generate():
            lots, eligible = parse(row["prompt"], key["language"])
            self.assertEqual(measures(lots, eligible), enumerate_draws(lots, eligible))

    def test_scoring_and_missing(self):
        keys = read(DATA / "dev-key.jsonl.gz")
        rows = [{"id": k["id"], "answer": example(k)} for k in keys]
        report = score(keys, rows)
        self.assertEqual(report["worlds"]["complete"], 96)
        self.assertEqual(report["pairs"]["complete"], 192)
        self.assertEqual(score(keys, rows[1:])["worlds"]["complete"], 95)

    def test_update_normalization_differs_from_raw_label_mass(self):
        lengths = Counter({1: 0.5, 3: 0.5})
        selected = Counter({3: 0.5})
        self.assertAlmostEqual(update_mass(lengths, selected, 2), 0.625)
        self.assertAlmostEqual(update_mass(lengths, lengths, 8), 1.0)

    def test_scope_is_checked_independently(self):
        keys = read(DATA / "dev-key.jsonl.gz")
        rows = [{"id": k["id"], "answer": example(k)} for k in keys]
        rows[0]["answer"] = rows[0]["answer"].rsplit("\n", 1)[0] + "\nZZ9"
        report = score(keys, rows)
        self.assertEqual(report["worlds"]["all_conditionals"], 96)
        self.assertEqual(report["worlds"]["complete"], 95)
        self.assertEqual(report["rows"]["all"]["scope"], 383)


if __name__ == "__main__":
    unittest.main()
