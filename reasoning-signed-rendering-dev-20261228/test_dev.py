from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from build import build
from score import read, score


DATA = Path(__file__).parent/"data"


class RenderingTests(unittest.TestCase):
    def test_rebuild(self):
        with TemporaryDirectory() as work:
            build(Path(work))
            for file in DATA.iterdir():
                self.assertEqual(file.read_bytes(), (Path(work)/file.name).read_bytes())

    def test_full_and_one_missing(self):
        keys = read(DATA/"dev-key.jsonl.gz")
        replies = [{"id": k["id"], "answer": k["label"]} for k in keys]
        perfect = score(keys, replies)
        self.assertEqual(perfect["worlds"]["complete_all_cells"], 72)
        self.assertEqual(perfect["contrasts"]["rule_order"]["both_right"], 864)
        self.assertEqual(perfect["contrasts"]["truth_triplet"]["complete"], 576)
        self.assertEqual(score(keys, replies[1:])["worlds"]["complete_all_cells"], 71)

    def test_class_and_format_separate(self):
        keys = read(DATA/"dev-key.jsonl.gz")
        replies = [{"id": k["id"], "answer": k["label"].upper()+"."} for k in keys]
        report = score(keys, replies)
        self.assertEqual(report["rows"]["all"]["class_correct"], 1728)
        self.assertEqual(report["rows"]["all"]["literal_answer"], 0)


if __name__ == "__main__":
    unittest.main()
