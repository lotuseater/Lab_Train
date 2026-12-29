from collections import Counter
import json
from pathlib import Path
import tempfile
import unittest

from build import ADD, CORE, HELD, HERE, PINS, TRAIN, build, load
from score_long import score


class LongMixTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.module = load("w72-tollens")
        cls.keys = [r for name in ("long2.jsonl.gz", "long2-uk-key.jsonl.gz")
                    for r in cls.module.read(HERE / "data" / name)]

    def test_fixed_row_mix_and_frozen_controls(self):
        source = list(self.module.read(CORE / "train.jsonl.gz"))
        mixed = list(self.module.read(HERE / "data/train.jsonl.gz"))
        old = {(r["seed"], r["index"]): r for r in source}
        self.assertEqual(Counter(r["subject"] for r in mixed), Counter(r["subject"] for r in source))
        new = [r for r in mixed if r["seed"] == 10743]
        self.assertEqual(Counter(r["subject"] for r in new), ADD)
        self.assertEqual(len({(r["seed"], r["index"]) for r in mixed}), len(mixed))
        for row in mixed:
            if row["seed"] != 10743:
                self.assertEqual(row, old[row["seed"], row["index"]])
        for row in new:
            self.assertIn(row["statement_count"], TRAIN[row["subject"]])
        for split in (name for name in PINS if name != "train"):
            self.assertEqual(self.module.sha(HERE / "data" / f"{split}.jsonl.gz"), PINS[split])

    def test_counts_require_all_updates_and_prefix_control(self):
        english = list(self.module.read(HERE / "data/long2.jsonl.gz"))
        for row in english:
            self.assertIn(row["statement_count"], HELD[row["subject"]])
            if row["subject"] != "counts":
                continue
            target = row["question"][1]["who"]
            start = next(r["n"] for _, r in row["statements"][:2] if r["who"] == target)
            values = []
            for slot, args in row["statements"][2:]:
                sign = 1 if slot == "c_find" or args.get("other") == target else -1
                self.assertIn(target, {args["who"], args.get("other")})
                values.append(sign * args["n"])
            answer = int(row["answer"])
            self.assertEqual(start + sum(values), answer)
            self.assertNotEqual(start + sum(values[:8]), answer)
            self.assertEqual(len(values), row["essential_updates"])
            self.assertTrue(all(v and answer - v != answer for v in values))
        self.assertEqual({len(r["statements"]) for r in english if r["subject"] == "counts"}, set(range(18, 25)))

    def test_bilingual_whole_answer_readout(self):
        gold = [dict(id=r["id"], answer=r["answer"]) for r in self.keys]
        totals = score(self.keys, gold)
        self.assertEqual(totals["bilingual"]["counts"]["both_right"], 126)
        self.assertEqual(totals["bilingual"]["logic"]["both_right"], 126)
        shortcut = [dict(id=r["id"], answer=str(r["prefix8"])) for r in self.keys if r["subject"] == "counts"]
        skipped = score(self.keys, shortcut)
        self.assertEqual(skipped["bilingual"]["counts"]["both_right"], 0)
        self.assertEqual(skipped["cells"]["uk/counts"]["prefix8_wrong"], 126)

    def test_release_rebuild_and_pins(self):
        with tempfile.TemporaryDirectory() as temp:
            out = Path(temp)
            build(out)
            for path in out.iterdir():
                self.assertEqual(self.module.sha(path), self.module.sha(HERE / "data" / path.name), path.name)
        manifest = json.loads((HERE / "data/MANIFEST.json").read_text())
        self.assertEqual(manifest["files"]["train.jsonl.gz"]["rows"], 20000)
        self.assertEqual(manifest["long2_worlds"], 378)
