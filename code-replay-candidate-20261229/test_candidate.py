from collections import Counter, defaultdict
import gzip
import hashlib
import json
from pathlib import Path
import unittest

from build import HERE, corpus


class ReplayCandidateTest(unittest.TestCase):
    def test_frozen_rows_and_training_shape(self):
        path = HERE / "data/train.jsonl.gz"
        manifest = json.loads((HERE / "data/MANIFEST.json").read_text())
        self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(), manifest["sha256"])
        with gzip.open(path, "rt", encoding="utf-8") as f:
            rows = [json.loads(line) for line in f]
        inventory = {row["id"]: row for row, _, _, _, _ in corpus()}
        self.assertEqual(len(rows), 4000)
        self.assertEqual(len({r["prompt"] for r in rows}), 4000)
        counters = Counter((r["topic"], r["language"], r["form"]) for r in rows)
        self.assertEqual(len(counters), 8)
        self.assertEqual(set(counters.values()), {500})
        groups = defaultdict(Counter)
        for row in rows:
            self.assertEqual(row, inventory.pop(row["id"]))
            self.assertEqual(row["split"], "train")
            groups[row["group_id"]][row["topic"]] += 1
        self.assertFalse(inventory)
        self.assertEqual(len(groups), 20)
        self.assertTrue(all(c == {"cpp": 100, "python": 100} for c in groups.values()))

    def test_held_family_pin(self):
        with gzip.open(HERE.parent / "evaluation-code-retention-20261229/data/held.jsonl.gz", "rt") as held:
            protected = {json.loads(line)["family"] for line in held}
        manifest = json.loads((HERE / "data/MANIFEST.json").read_text())
        self.assertFalse(protected & set(manifest["families"]))
