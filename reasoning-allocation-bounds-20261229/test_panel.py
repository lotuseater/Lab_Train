from collections import Counter, defaultdict
from itertools import product
import json
from pathlib import Path
import re
import tempfile
import unittest

from panel import HERE, bounds, build, classify, feasible, read, score, score_fields

DATA = HERE / "data"


def answers(keys):
    for k in keys:
        choices = [
            v
            for v in product(*(range(n + 1) for n, _, _ in k["records"]))
            if feasible(v, k["records"], k["total"])
        ]

        def count(v):
            return sum(v[i] for i in k["target"])

        yield {
            "id": k["id"],
            "answer": "\n".join(
                (
                    " ".join(map(str, k["range"])),
                    k["label"],
                    " ".join(map(str, min(choices, key=count))),
                    " ".join(map(str, max(choices, key=count))),
                )
            ),
        }


def shortcuts(keys):
    rows, pairs = defaultdict(Counter), defaultdict(list)
    for k in keys:
        records = k["records"]
        target = k["target"]
        relaxed = {
            "ignore_global_total": (
                sum(max(0, records[i][0] - records[i][2]) for i in target),
                sum(min(records[i][0], records[i][1]) for i in target),
            ),
            "ignore_a_caps": bounds(
                [(n, n, b) for n, _, b in records], target, k["total"]
            ),
            "ignore_b_caps": bounds(
                [(n, a, n) for n, a, _ in records], target, k["total"]
            ),
        }
        cutoff = k["threshold"]
        for name, result in relaxed.items():
            matched = list(result) == k["range"]
            label = classify(result, cutoff) == k["label"]
            g = name, k["swapped_source"], k["transition"]
            rows[g].update(rows=1, exact_range=matched, correct_label=label)
            pairs[g, k["language"], k["world_id"]].append((matched, label))
    for (g, _, _), members in pairs.items():
        if len(members) != 2:
            raise ValueError("incomplete shortcut pair")
        rows[g].update(
            pairs=1,
            both_ranges=all(x[0] for x in members),
            both_labels=all(x[1] for x in members),
        )
    return {"/".join(k): v for k, v in sorted(rows.items())}


class AllocationTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.keys = read(DATA / "held-key.jsonl.gz")
        cls.inputs = {r["id"]: r["prompt"] for r in read(DATA / "held-input.jsonl.gz")}

    def test_canonical_pairs(self):
        groups = defaultdict(list)
        distribution = Counter()
        for k in self.keys:
            groups[k["language"], k["world_id"]].append(k)
            distribution[
                k["language"],
                k["swapped_source"],
                k["arm"],
                k["transition"],
                k["label"],
            ] += 1
        self.assertEqual(len(groups), 144)
        self.assertEqual(set(distribution.values()), {6})
        for a, b in groups.values():
            self.assertEqual(a["target"], b["target"])
            self.assertEqual(a["total"], b["total"])
            self.assertNotEqual(a["label"], b["label"])
            ra, rb = a["records"], b["records"]
            col = "AB".index(a["swapped_source"]) + 1
            fixed = 3 - col
            self.assertEqual(a["swapped_source"], b["swapped_source"])
            self.assertEqual(sorted(r[col] for r in ra), sorted(r[col] for r in rb))
            self.assertEqual(
                [(r[0], r[fixed]) for r in ra], [(r[0], r[fixed]) for r in rb]
            )
            self.assertEqual(
                sum(x[col] != y[col] for x, y in zip(ra, rb, strict=True)), 2
            )
            lexemes = [
                Counter(re.findall(r"\w+|[^\w\s]", self.inputs[r["id"]]))
                for r in (a, b)
            ]
            self.assertEqual(*lexemes)

    def test_whole_response_and_witnesses(self):
        original = list(answers(self.keys))
        report = score(self.keys, original)
        self.assertEqual((report["worlds"], report["worlds_complete"]), (72, 72))
        for k, a in zip(self.keys, original, strict=True):
            raw = a["answer"]
            self.assertEqual(score_fields(raw, k), (True,) * 4)
            bad = raw.rsplit("\n", 1)[0] + "\n0 0 0 0"
            self.assertEqual(score_fields(bad, k), (True, True, True, False))
            self.assertEqual(
                score_fields(raw + "\nThe bounds differ.", k), (False,) * 4
            )

    def test_frozen_rebuild(self):
        with tempfile.TemporaryDirectory() as directory:
            out = Path(directory)
            build(out)
            for path in DATA.iterdir():
                self.assertEqual(path.read_bytes(), (out / path.name).read_bytes())
        expected = json.loads((HERE / "SHORTCUTS.json").read_text())
        self.assertEqual(shortcuts(self.keys), expected)


if __name__ == "__main__":
    unittest.main()
