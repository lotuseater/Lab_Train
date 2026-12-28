from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from build import build, generate, parse, enumerate_tickets, quantities
from score import parse_fraction, read, score


DATA = Path(__file__).parent / "data"


class ConditionalTests(unittest.TestCase):
    def test_frozen_build(self):
        with TemporaryDirectory() as directory:
            out = Path(directory)
            build(out)
            for file in DATA.iterdir():
                self.assertEqual(file.read_bytes(), (out / file.name).read_bytes())

    def test_all_text_keys(self):
        count = 0
        for split, row, _, key in generate():
            groups, include = parse(row["prompt"], key["language"], split)
            self.assertEqual(quantities(groups, include), enumerate_tickets(groups, include))
            count += 1
        self.assertEqual(count, 1728)

    def test_reduced_fraction(self):
        self.assertIsNone(parse_fraction("2/4"))
        self.assertIsNone(parse_fraction("1/0"))
        self.assertEqual(parse_fraction("1/2"), "1/2")

    def test_scoring_pair_invariance_and_denominators(self):
        keys = read(DATA / "held-key.jsonl.gz")
        predictions = [{"id": k["id"], "answer": "\n".join(k["fractions"] + [" ".join(map(str, k["counts"]))])}
                       for k in keys]
        summary = score(keys, predictions)
        self.assertEqual(summary["worlds"]["complete"], 144)
        self.assertEqual(summary["pairs"]["both_complete"], 288)
        self.assertEqual(score(keys, predictions[1:])["worlds"]["complete"], 143)
        reversed_predictions = [
            {**prediction, "answer": "\n".join(k["fractions"][1::-1] + k["fractions"][2:])}
            for k, prediction in zip(keys, predictions, strict=True)]
        self.assertEqual(score(keys, reversed_predictions)["rows"]["all"]["both_conditionals"], 0)


if __name__ == "__main__":
    unittest.main()
