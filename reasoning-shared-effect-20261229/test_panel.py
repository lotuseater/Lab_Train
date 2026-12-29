from collections import Counter, defaultdict
from fractions import Fraction
from pathlib import Path
import re
import tempfile
import unittest

from panel import HERE, LABELS, build, direction, read, score, shortcut_outputs


class SharedEffectTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.keys = read(HERE / "data/held-key.jsonl.gz")
        cls.inputs = {r["id"]: r["prompt"] for r in read(HERE / "data/held-input.jsonl.gz")}

    def test_exact_rebuild(self):
        with tempfile.TemporaryDirectory() as temp:
            out = Path(temp)
            build(out)
            for path in out.iterdir():
                self.assertEqual(path.read_bytes(), (HERE / "data" / path.name).read_bytes())

    def test_balanced_labels_and_binding(self):
        pairs = defaultdict(list)
        for row in self.keys:
            pairs[row["world_id"], row["language"], row["effect"]].append(row)
        self.assertEqual(len(pairs), 288)
        for left, right in pairs.values():
            self.assertEqual(left["probabilities"], right["probabilities"][::-1])
            self.assertEqual(left["priors"], right["priors"])
            token_sets = [sorted(re.findall(r"\w+|[^\w\s]", self.inputs[r["id"]])) for r in (left, right)]
            self.assertEqual(*token_sets)
        for lang in LABELS:
            counts = Counter(r["direction"] for r in self.keys if r["language"] == lang)
            self.assertEqual(counts, {0: 96, 1: 96, 2: 96})

    def test_shortcuts_and_full_output(self):
        gold, ignore_e, ignore_a = [], [], []
        for row in self.keys:
            table, pa, pb = row["table"], *row["priors"]
            rates = table if row["effect"] else [20 - x for x in table]
            off = (20 - pa) * rates[0] + pa * rates[2]
            on = (20 - pa) * rates[1] + pa * rates[3]
            marginal = Fraction(pb * on, pb * on + (20 - pb) * off)
            prior = Fraction(pb, 20)
            lang = row["language"]
            gold.append(dict(id=row["id"], answer="\n".join((*row["probabilities"], LABELS[lang][row["direction"]]))))
            for target, probability in ((ignore_e, prior), (ignore_a, marginal)):
                text = f"{probability.numerator}/{probability.denominator}"
                target.append(dict(id=row["id"], answer=f"{text}\n{text}\n{LABELS[lang][2]}"))
        result = score(self.keys, gold)
        self.assertEqual(result["worlds"]["complete"], 72)
        self.assertEqual(result["pairs"]["complete"], 288)
        for shortcut in (ignore_e, ignore_a):
            self.assertLess(score(self.keys, shortcut)["fields"]["all"]["full"], 576)
            self.assertEqual(score(self.keys, shortcut)["worlds"]["complete"], 0)
        gold[0]["answer"] += "\nContradictory extra text"
        self.assertEqual(score(self.keys, gold)["fields"]["all"]["full"], 575)
        self.assertEqual(direction(Fraction(1, 3), Fraction(1, 2)), 0)

    def test_shortcut_matches_by_gold_direction(self):
        for floor, correct in (("ignore_effect", 0), ("ignore_cause_observation", 192)):
            predictions = [dict(id=r["id"], answer="\n".join(shortcut_outputs(r)[floor])) for r in self.keys]
            metrics = score(self.keys, predictions)
            self.assertEqual(metrics["fields"]["all"]["full"], correct)
            for name in LABELS["en"]:
                counts = metrics["shortcut_matches"][name][floor]
                self.assertEqual(counts["full_match_share"], 1)
                self.assertEqual(counts["incorrect_full_matches"], 0 if name == "same" and correct else 192)

    def test_shortcut_match_denominator(self):
        higher = next(r for r in self.keys if r["direction"] == 0)
        lower = next(r for r in self.keys if r["direction"] == 1)
        floor = "ignore_effect"
        text = "\n".join(shortcut_outputs(higher)[floor])
        metrics = score([higher, lower], [{"id": higher["id"], "answer": text + "\nExtra text"}])
        report = metrics["shortcut_matches"]
        self.assertEqual(report["all"][floor]["submitted"], 1)
        self.assertEqual(report["higher"][floor]["full_match_share"], 0)
        self.assertEqual(report["higher"][floor]["three_lines"], 0)
        self.assertIsNone(report["lower"][floor]["full_match_share"])
