from collections import defaultdict
from itertools import product
from pathlib import Path
import random
import re
import tempfile
import unittest

from panel import HERE, LABELS, build, evaluate, read, satisfiable


class CaseProofTest(unittest.TestCase):
    def test_cnf_against_boolean_enumeration(self):
        rng = random.Random(11)
        for _ in range(256):
            clauses = [tuple(rng.sample((-3, -2, -1, 1, 2, 3), rng.randint(1, 3)))
                       for _ in range(rng.randint(0, 9))]
            assumptions = rng.sample((-3, -2, -1, 1, 2, 3), rng.randint(0, 3))
            formula = clauses + [(v,) for v in assumptions]
            brute = any(all(any(values[abs(v) - 1] == (v > 0) for v in c) for c in formula)
                        for values in product((False, True), repeat=3))
            self.assertEqual(satisfiable(clauses, assumptions), brute)

    def test_frozen_matched_arms(self):
        with tempfile.TemporaryDirectory() as temp:
            out = Path(temp)
            build(out)
            for file in out.iterdir():
                self.assertEqual(file.read_bytes(), (HERE / "data" / file.name).read_bytes())
        inputs = {r["id"]: r["prompt"] for r in read(HERE / "data/held-input.jsonl.gz")}
        groups = defaultdict(list)
        for r in read(HERE / "data/held-key.jsonl.gz"):
            groups[r["world"], r["language"]].append(r)
        self.assertEqual(len(groups), 120)
        for rows in groups.values():
            self.assertEqual(sorted(r["gold"][0] for r in rows), ["false", "true", "unknown", "unknown"])
            self.assertEqual(len({tuple(sorted(re.findall(r"\w+|[^\w\s]", inputs[r["id"]])))
                                  for r in rows}), 1)

    def test_whole_response(self):
        keys = read(HERE / "data/held-key.jsonl.gz")
        predictions = []
        for row in keys:
            first, second, third, mapping = LABELS[row["language"]]
            answer = "\n".join(f"{label}: {mapping[value]}" for label, value in
                               zip((first, second, third), row["gold"], strict=True))
            predictions.append(dict(id=row["id"], answer=answer))
        self.assertEqual(evaluate(keys, predictions)["worlds"]["both"], 60)
        predictions[1]["answer"] += "\nextra claim"
        self.assertEqual(evaluate(keys, predictions)["worlds"]["both"], 59)
        self.assertEqual(evaluate(keys, predictions[1:])["fields"]["all"]["missing"], 1)
