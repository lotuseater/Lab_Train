from collections import defaultdict
from fractions import Fraction
from pathlib import Path
import re
import tempfile
import unittest

from panel import LABELS, build, read, score


class StoppingPanelTest(unittest.TestCase):
    def test_frozen_payload_and_matched_worlds(self):
        with tempfile.TemporaryDirectory() as temporary:
            regenerated = Path(temporary)
            build(regenerated)
            for file in regenerated.iterdir():
                frozen = Path(__file__).resolve().parent / "data" / file.name
                self.assertEqual(file.read_bytes(), frozen.read_bytes(), file.name)
            prompts = {row["id"]: row["prompt"] for row in read(regenerated / "held-input.jsonl.gz")}
            groups = defaultdict(list)
            for row in read(regenerated / "held-key.jsonl.gz"):
                groups[row["world"], row["language"]].append(row)
            self.assertEqual(len(groups), 216)
            self.assertEqual(len(prompts), 432)
            for left, right in groups.values():
                self.assertEqual(set((left["marker"], right["marker"])), {"M", "N"})
                for row in (left, right):
                    self.assertEqual(set(prompts[row["id"]]) & {"M", "N"}, {"M", "N"})
                self.assertEqual(
                    sorted(re.findall(r"\w+|[^\w\s]", prompts[left["id"]])),
                    sorted(re.findall(r"\w+|[^\w\s]", prompts[right["id"]])),
                )
                self.assertNotEqual(left["gold"][1], right["gold"][1])
                self.assertEqual(left["gold"][0] == right["gold"][0], left["target"] == 2)

    def test_full_answers_and_missing_distinguished(self):
        key = read(Path(__file__).resolve().parent / "data" / "held-key.jsonl.gz")
        predictions = []
        for row in key:
            first, second = LABELS[row["language"]]
            x, y = map(Fraction, row["gold"])
            predictions.append({"id": row["id"], "answer": (
                f"{first}: {2*x.numerator}/{2*x.denominator}\n"
                f"{second}: {y.numerator}/{y.denominator}"
            )})
        self.assertEqual(score(key, predictions)["bilingual"]["both"], 108)
        predictions[0]["answer"] += "\nextra material"
        scored = score(key, predictions[1:])
        self.assertEqual(scored["fields"][key[0]["language"]]["missing"], 1)
        self.assertEqual(score(key, predictions)["bilingual"]["both"], 107)
        with self.assertRaises(ValueError):
            score(key, predictions + [predictions[0]])
