from collections import defaultdict
from pathlib import Path
import re
import tempfile
import unittest

from panel import HERE, LABELS, bounds, build, enumerate_counts, read, score


class RoundedRateTest(unittest.TestCase):
    def test_boundaries(self):
        for total in (34, 50, 80, 99, 100, 199, 200, 400, 424):
            for reported in range(1, 100):
                for nearest in (True, False):
                    self.assertEqual(
                        bounds(total, reported, nearest),
                        enumerate_counts(total, reported, "up" if nearest else "floor"),
                    )

    def test_frozen_pairs(self):
        with tempfile.TemporaryDirectory() as directory:
            out = Path(directory)
            build(out)
            for file in out.iterdir():
                self.assertEqual(file.read_bytes(), (HERE / "data" / file.name).read_bytes())
        prompts = {r["id"]: r["prompt"] for r in read(HERE / "data/held-input.jsonl.gz")}
        pairs = defaultdict(list)
        for row in read(HERE / "data/held-key.jsonl.gz"):
            pairs[row["world"], row["language"]].append(row)
        self.assertEqual(len(pairs), 160)
        for first, second in pairs.values():
            tokens = [sorted(re.findall(r"\w+|[^\w\s]", prompts[r["id"]]))
                      for r in (first, second)]
            self.assertEqual(tokens[0], tokens[1])
            self.assertEqual(first["gold"] == second["gold"], first["stratum"] == "stable")
            self.assertNotEqual(first["rule"], second["rule"])

    def test_scorer(self):
        keys = read(HERE / "data/held-key.jsonl.gz")
        predictions = []
        for r in keys:
            lang = r["language"]
            labels = LABELS[lang]
            lo, hi, count = r["gold"]
            joiner = "до" if lang == "uk" else "to"
            output = f"{lo} {joiner} {hi}" if count else labels[2]
            predictions.append(dict(id=r["id"], answer=f"{labels[0]}: {output}\n{labels[1]}: {count}"))
        self.assertEqual(score(keys, predictions)["worlds"]["all"]["both"], 80)
        predictions[0]["answer"] += "\nincorrect extra line"
        self.assertEqual(score(keys, predictions)["worlds"]["all"]["both"], 79)
        self.assertEqual(score(keys, predictions[1:])["fields"]["all"]["missing"], 1)
        with self.assertRaises(ValueError):
            score(keys, predictions + [predictions[0]])
