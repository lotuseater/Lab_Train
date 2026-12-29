from collections import Counter, defaultdict
from fractions import Fraction
from pathlib import Path
import re
from tempfile import TemporaryDirectory
import unittest

from panel import HERE, build, fields, read, score, ROW

DATA = HERE / "data"


def oracle_predictions(keys):
    for key in keys:
        fractions = [Fraction(value) for value in key["rates"]]

        def as_unreduced(x):
            return f"{2*x.numerator}/{2*x.denominator}"

        response = "\n".join(
            (
                " ".join(map(as_unreduced, fractions[:2])),
                " ".join(map(as_unreduced, fractions[2:])),
                " ".join(key["winners"]),
            )
        )
        yield {"id": key["id"], "answer": response}


class WeightedRateTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.keys = read(DATA / "held-key.jsonl.gz")
        cls.inputs = {r["id"]: r["prompt"] for r in read(DATA / "held-input.jsonl.gz")}

    def test_matched_design_and_pooled_only(self):
        by_pair = defaultdict(list)
        census = Counter()
        pooled_only = Counter()
        for key in self.keys:
            label = key["equal_winner"]
            census[
                key["behavior"], key["language"], label, key["scene"], key["arm"]
            ] += 1
            by_pair[key["language"], key["world_id"]].append(key)
            pooled_only[label] += key["winners"][0] == key["winners"][1]
        self.assertEqual({v for k, v in census.items() if k[0] == "flip"}, {6})
        self.assertEqual({v for k, v in census.items() if k[0] == "stable"}, {3})
        self.assertEqual(len(by_pair), 192)
        self.assertEqual(pooled_only, {"A": 96, "B": 96, "=": 0})
        profiles = set()
        size_only = Counter()
        size_complete = Counter()
        for (language, _), pair in by_pair.items():
            a, b = pair
            self.assertEqual(a["behavior"], b["behavior"])
            self.assertEqual(
                a["winners"][0] != b["winners"][0], a["behavior"] == "flip"
            )
            self.assertEqual(a["winners"][1], b["winners"][1])
            self.assertEqual(a["rates"][2:], b["rates"][2:])
            views = []
            for key in pair:
                lines = self.inputs[key["id"]].splitlines()[2:4]
                matches = [
                    tuple(map(int, re.fullmatch(ROW, line).groups())) for line in lines
                ]
                n, m = matches[0], matches[1]
                self.assertEqual((n[1], n[3]), (m[3], m[1]))
                matrix = (
                    (Fraction(n[0], n[1]), Fraction(n[2], n[3])),
                    (Fraction(m[0], m[1]), Fraction(m[2], m[3])),
                )
                views.append((matrix, n[1], n[3]))
            self.assertEqual(views[0], (views[1][0], views[1][2], views[1][1]))
            correct = []
            for key, (matrix, n, m) in zip(pair, views, strict=True):
                observed = "A" if (sum(matrix[0]) > sum(matrix[1])) == (n > m) else "B"
                correct.append(observed == key["winners"][0])
            size_only[a["behavior"]] += sum(correct)
            size_complete[a["behavior"]] += all(correct)
            if language == "en":
                strata = sorted(tuple(sorted(row)) for row in views[0][0])
                # The generator makes the easier category unambiguous. Canonicalize
                # the category order, then remove a joint A/B rename.
                matrix = sorted(views[0][0], key=lambda row: sum(row))
                self.assertLess(max(strata[0]), min(strata[1]))
                profile = tuple(sorted(zip(*matrix)))
                self.assertNotIn(profile, profiles)
                profiles.add(profile)

        self.assertEqual(size_only, {"flip": 288, "stable": 48})
        self.assertEqual(size_complete, {"flip": 144, "stable": 0})

    def test_raw_response_and_pair_scoring(self):
        predictions = list(oracle_predictions(self.keys))
        report = score(self.keys, predictions)
        self.assertEqual((report["worlds"], report["complete_worlds"]), (96, 96))
        for key, response in zip(self.keys, predictions, strict=True):
            raw = response["answer"]
            self.assertEqual(fields(raw, key), (True,) * 4)
            self.assertEqual(fields(raw + "\nThe opposite wins.", key), (False,) * 4)
            wrong = raw.replace("/", "/0", 1)
            self.assertEqual(fields(wrong, key), (False, True, True, True))

    def test_frozen_build(self):
        with TemporaryDirectory() as temp:
            out = Path(temp)
            build(out)
            for file in DATA.iterdir():
                self.assertEqual(file.read_bytes(), (out / file.name).read_bytes())


if __name__ == "__main__":
    unittest.main()
