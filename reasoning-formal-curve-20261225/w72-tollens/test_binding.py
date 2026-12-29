from collections import Counter, defaultdict
from pathlib import Path
import tempfile
import unittest

from binding import HERE, build, normalized, read, score


class BindingTest(unittest.TestCase):
    def test_exact_rebuild(self):
        with tempfile.TemporaryDirectory() as directory:
            out = Path(directory)
            build(out)
            for file in out.iterdir():
                self.assertEqual(file.read_bytes(), (HERE / "binding" / file.name).read_bytes())

    def test_worlds_and_countermodels(self):
        data = HERE / "binding"
        keys = {r["id"]: r for r in read(data / "held-key.jsonl.gz")}
        prompts = {r["id"]: r["prompt"] for r in read(data / "held-input.jsonl.gz")}
        grouped = defaultdict(list)
        for row in read(data / "oracle-records.jsonl.gz"):
            key = keys[row["id"]]
            self.assertEqual(prompts[row["id"]], row["prompt"])
            asked = row["question"][1]["who"]
            p = row["person_models"][asked]
            self.assertGreater(p["false"], 0)
            self.assertEqual(bool(p["true"]), key["answer"] == "unknown")
            grouped[row["world_id"]].append(row)
        self.assertEqual(len(grouped), 100)
        for group in grouped.values():
            self.assertEqual(Counter(r["answer"] for r in group), {"false": 1, "unknown": 3})
            lexical = {tuple(sorted(normalized(r["prompt"]))) for r in group}
            self.assertEqual(len(lexical), 1)
            self.assertEqual(len({tuple(r["question"][1].items()) for r in group}), 1)

    def test_balanced_metrics_and_single_owner_shortcuts(self):
        keys = list(read(HERE / "binding/held-key.jsonl.gz"))
        exact = score(keys, [dict(id=r["id"], answer=r["answer"]) for r in keys])
        self.assertEqual(exact["quartets"]["all"]["complete"], 100)
        self.assertEqual(exact["balanced_accuracy"], 1)
        for field in ("support_here", "denial_here"):
            fixed = score(keys, [dict(id=r["id"], answer="false" if r[field] else "unknown") for r in keys])
            self.assertEqual(fixed["rows"]["all"]["correct"], 300)
            self.assertEqual(fixed["quartets"]["all"]["complete"], 0)
        always_unknown = score(keys, [dict(id=r["id"], answer="unknown") for r in keys])
        self.assertEqual(always_unknown["balanced_accuracy"], 0.5)
        self.assertEqual(always_unknown["quartets"]["all"]["complete"], 0)
