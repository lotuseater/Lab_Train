from collections import Counter, defaultdict
from fractions import Fraction
import re
from pathlib import Path
import tempfile
import unittest

from panel import HERE, build, read, score, visible

DATA = HERE / "data"


class InverseMixtureTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.train = read(DATA / "train.jsonl.gz")
        cls.inputs = read(DATA / "held-input.jsonl.gz")
        cls.keys = read(DATA / "held-key.jsonl.gz")

    def test_visible_worlds_and_pairs(self):
        inputs = {r["id"]: r["prompt"] for r in self.inputs}
        groups = defaultdict(list)
        for row in self.train:
            self.assertEqual(
                len(visible(row["prompt"], row["language"], "train")),
                int(row["response"].splitlines()[0]),
            )
            self.assertTrue(row["worked"])
        self.assertEqual(len({r["group_id"] for r in self.train}), 144)
        for key in self.keys:
            groups[key["language"], key["group_id"]].append(key)
        self.assertEqual(len(groups), 144)
        labels = Counter()
        shortcut = Counter()
        for rows_ in groups.values():
            a, b = rows_
            self.assertNotEqual(a["expected"], b["expected"])
            self.assertEqual(a["case"], b["case"])
            labels[a["language"], a["case"]] += 1
            prompts = [inputs[k["id"]] for k in rows_]
            self.assertEqual(*(Counter(re.findall(r"\w+|[^\w\s]", p)) for p in prompts))
            for key, prompt in zip(rows_, prompts, strict=True):
                sizes = visible(prompt, key["language"], "held")
                labels_ = [
                    int(key["expected"].splitlines()[0]),
                    tuple(sizes[:1] + sizes[-1:]),
                ]
                self.assertEqual(labels_[0], len(sizes))
                if sizes:
                    self.assertEqual(
                        tuple(map(int, key["expected"].splitlines()[1].split())),
                        labels_[1],
                    )
                if key["case"] == "integer_gap" and not sizes:
                    facts = prompt.splitlines()[1]
                    p, _, q, _, n = map(int, re.findall(r"[0-9]+", facts))
                    (line,) = [
                        s
                        for s in prompt.splitlines()[2:4]
                        if s.startswith(("Retained", "Підтверджений"))
                    ]
                    (k,) = map(int, re.findall(r"[0-9]+", line))
                    candidate = Fraction(12 * k - q * n, p - q)
                    self.assertTrue(0 < candidate < n)
                    shortcut["integer_gap"] += 1
                    shortcut["whole_batch_sizes_but_fractional_marks"] += (
                        candidate.denominator == 1
                    )
        self.assertEqual(set(labels.values()), {24})
        self.assertEqual(shortcut["integer_gap"], 48)
        self.assertGreater(shortcut["whole_batch_sizes_but_fractional_marks"], 0)

    def test_whole_response(self):
        fixtures = [{"id": r["id"], "answer": r["expected"]} for r in self.keys]
        result = score(self.keys, fixtures)
        self.assertEqual((result["worlds"], result["worlds_complete"]), (72, 72))
        for row in fixtures:
            row["answer"] += "\nAn extraneous claim."
        self.assertEqual(score(self.keys, fixtures)["worlds_complete"], 0)

    def test_frozen_rebuild(self):
        with tempfile.TemporaryDirectory() as d:
            out = Path(d)
            build(out)
            for file in DATA.iterdir():
                self.assertEqual(file.read_bytes(), (out / file.name).read_bytes())


if __name__ == "__main__":
    unittest.main()
