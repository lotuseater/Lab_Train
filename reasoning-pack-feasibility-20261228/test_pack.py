from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from build import build, brute, dynamic
from score import example, read, score

DATA = Path(__file__).parent / "data"


class PackTests(unittest.TestCase):
    def test_indivisible_and_tie(self):
        vendors = ((3, 3, 2), (6, 6, 1))
        self.assertEqual(dynamic(vendors, 5, 5), (None, []))
        self.assertEqual(dynamic(vendors, 6, 6), (6, [(0, 1), (2, 0)]))
        self.assertEqual(dynamic(vendors, 6, 7), brute(vendors, 6, 7))

    def test_rebuild(self):
        with TemporaryDirectory() as d:
            p = Path(d)
            build(p)
            for file in DATA.iterdir():
                self.assertEqual(file.read_bytes(), (p / file.name).read_bytes())

    def test_any_optimum_and_missing(self):
        keys = read(DATA / "held-key.jsonl.gz")
        obs = [{"id": k["id"], "answer": example(k)} for k in keys]
        i = next(i for i, k in enumerate(keys) if len(k["optimal_plans"]) > 1)
        obs[i]["answer"] = (
            example(keys[i]).rsplit("\n", 1)[0]
            + "\n"
            + ",".join(map(str, keys[i]["optimal_plans"][-1]))
        )
        self.assertEqual(score(keys, obs)["complete_worlds"], 96)
        self.assertEqual(score(keys, obs[1:])["complete_worlds"], 95)


if __name__ == "__main__":
    unittest.main()
