from collections import Counter, defaultdict
from fractions import Fraction
from pathlib import Path
import re
import tempfile
import unittest

from panel import HERE, KINDS, QUERIES, build, fields, probability, read, score

DATA = HERE / "data"


def oracle(keys):
    for k in keys:
        f = [Fraction(c) for c in k["range"]]
        response = "\n".join(
            (
                " ".join(f"{2*v.numerator}/{2*v.denominator}" for v in f),
                " ".join(map(str, k["overlap"])),
                "yes" if k["independent"] else "no",
            )
        )
        yield {"id": k["id"], "answer": response}


class OverlapIdentificationTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.keys = read(DATA / "held-key.jsonl.gz")
        cls.prompts = {r["id"]: r["prompt"] for r in read(DATA / "held-input.jsonl.gz")}

    def test_balanced_exact_pairs(self):
        pairs = defaultdict(list)
        for k in self.keys:
            pairs[k["language"], k["world_id"]].append(k)
        self.assertEqual(len(pairs), 144)
        strata = Counter()
        same_range_if_notes_dropped = Counter()
        integrality_shortcut = 0
        for a, b in pairs.values():
            self.assertEqual(a["margins"], b["margins"])
            self.assertEqual(a["query"], b["query"])
            self.assertEqual(a["compatibility_cell"], b["compatibility_cell"])
            strata[a["query"], a["compatibility_cell"]] += 1
            n, x, y = a["margins"]
            low, high = max(0, x + y - n), min(x, y)
            ignored = [str(probability(n, x, y, k, a["query"])) for k in (low, high)]
            for row in (a, b):
                same_range_if_notes_dropped[row["query"]] += ignored == row["range"]
                self.assertLess(*row["overlap"])
                integrality_shortcut += ((x * y) % n == 0) == row["independent"]
            self.assertEqual(
                sum(r["independent"] for r in (a, b)),
                a["compatibility_cell"] == "one_possible",
            )
            low_arm = next(r for r in (a, b) if r["active_bound"] == "upper")
            high_arm = next(r for r in (a, b) if r["active_bound"] == "lower")
            self.assertLess(low_arm["overlap"][1], high_arm["overlap"][0])
            tokens = [
                Counter(re.findall(r"\w+|[^\w\s]", self.prompts[r["id"]]))
                for r in (a, b)
            ]
            self.assertEqual(*tokens)
        self.assertEqual(strata, {(q, c): 16 for q in QUERIES for c in KINDS})
        self.assertEqual(same_range_if_notes_dropped, dict.fromkeys(QUERIES, 0))
        self.assertEqual(sum(not row["independent"] for row in self.keys), 240)

        self.assertEqual(integrality_shortcut, 144)

    def test_full_response(self):
        predictions = list(oracle(self.keys))
        output = score(self.keys, predictions)
        self.assertEqual((output["worlds"], output["worlds_complete"]), (72, 72))
        for answer, key in zip(predictions, self.keys, strict=True):
            raw = answer["answer"]
            self.assertEqual(fields(raw, key), (True, True, True))
            self.assertEqual(
                fields(raw + "\nAn arbitrary additional claim.", key),
                (False, False, False),
            )
            first, second, third = raw.splitlines()
            self.assertEqual(
                fields("\n".join((first, "0 0", third)), key), (True, False, True)
            )

    def test_byte_identical_rebuild(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)
            build(path)
            for file in DATA.iterdir():
                self.assertEqual(file.read_bytes(), (path / file.name).read_bytes())


if __name__ == "__main__":
    unittest.main()
