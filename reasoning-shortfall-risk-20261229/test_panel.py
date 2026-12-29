from collections import defaultdict
from fractions import Fraction
from pathlib import Path
import re
import tempfile
import unittest

from panel import HERE, LABELS, build, read, score


class ShortfallTest(unittest.TestCase):
    def test_frozen_pairs(self):
        with tempfile.TemporaryDirectory() as temporary:
            out = Path(temporary)
            build(out)
            for file in out.iterdir():
                self.assertEqual(file.read_bytes(), (HERE / "data" / file.name).read_bytes())
        prompts = {r["id"]: r["prompt"] for r in read(HERE / "data" / "held-input.jsonl.gz")}
        groups = defaultdict(list)
        for key in read(HERE / "data" / "held-key.jsonl.gz"):
            groups[key["world"], key["language"]].append(key)
        self.assertEqual(len(groups), 144)
        for first, second in groups.values():
            self.assertEqual(
                sorted(re.findall(r"\w+|[^\w\s]", prompts[first["id"]])),
                sorted(re.findall(r"\w+|[^\w\s]", prompts[second["id"]])),
            )
            self.assertEqual(first["gold"][0] == second["gold"][0], first["stratum"] == "stable_risk")
            self.assertNotEqual(first["gold"][1], second["gold"][1])

    def test_complete_and_missing_answers(self):
        key = read(HERE / "data" / "held-key.jsonl.gz")
        predictions = []
        for row in key:
            labels = LABELS[row["language"]]
            risk, mean = map(Fraction, row["gold"])
            answer = f"{labels[0]}: {2*risk.numerator}/{2*risk.denominator}\n{labels[1]}: {mean}"
            predictions.append(dict(id=row["id"], answer=answer))
        self.assertEqual(score(key, predictions)["bilingual"]["both"], 72)
        predictions[0]["answer"] += "\nAdditional text"
        self.assertEqual(score(key, predictions)["bilingual"]["both"], 71)
        self.assertEqual(score(key, predictions[1:])["fields"][key[0]["language"]]["missing"], 1)
        with self.assertRaises(ValueError):
            score(key, predictions + [predictions[0]])
