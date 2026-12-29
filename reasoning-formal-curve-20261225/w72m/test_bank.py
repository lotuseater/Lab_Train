"""Verify the fixed comparator and intervention invariants."""

from collections import Counter
from itertools import islice
import tempfile
import unittest
from pathlib import Path

from build import (
    CURVE,
    FROZEN,
    HERE,
    build,
    digest,
    load,
    read,
    rendered,
    template_tables,
)


class W72mTest(unittest.TestCase):
    def test_fixed_problem_layout_and_dose(self):
        manifest = load(HERE / "WORDINGS.json")
        parent = load(CURVE / "w72/WORDINGS.json")
        donor = load(CURVE / "w12m/WORDINGS.json")
        for split in FROZEN:
            self.assertEqual(
                digest(HERE / f"{split}.jsonl.gz"),
                digest(CURVE / "w72" / f"{split}.jsonl.gz"),
            )
        for slot in parent["templates"]:
            self.assertEqual(
                manifest["templates"][slot]["held"], parent["templates"][slot]["held"]
            )
        train_sample = islice(read(HERE / "train.jsonl.gz"), 8)
        for train, shown in zip(
            train_sample, read(HERE / "shown.jsonl.gz"), strict=True
        ):
            self.assertEqual(shown, {**train, "split": "shown"})
        files = [
            path / "train.jsonl.gz" for path in (HERE, CURVE / "w72", CURVE / "w12m")
        ]
        target, source = template_tables(manifest), template_tables(donor)
        transferred = Counter()
        count, statements = 0, 0
        for changed, baseline, dose in zip(*(read(f) for f in files), strict=True):
            for key in set(changed) - {
                "prompt",
                "statement_ends",
                "question_end",
                "wording",
            }:
                self.assertEqual(changed[key], baseline[key])
            rendered(changed, target)
            bx = baseline["wording"]["templates"]
            tx = changed["wording"]["templates"]
            dx = dose["wording"]["templates"]
            for prior, observed, selection in zip(bx, tx, dx, strict=True):
                slot, number = observed[:2]
                self.assertEqual(slot, prior[0])
                chosen = source[slot][selection[1]]
                if chosen.get("extra"):
                    self.assertEqual(target[slot][number]["text"], chosen["text"])
                    self.assertEqual(target[slot][number]["source"], "reasoning-agent")
                    transferred[slot] += 1
                else:
                    self.assertEqual(observed, prior)
            count += 1
            statements += len(changed["statements"])
        self.assertEqual((count, statements), (20000, 137109))
        self.assertEqual(transferred, manifest["train_dose"]["transferred"])

    def test_reproducible(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d)
            build(path)
            for name in ("WORDINGS.json", *load(HERE / "WORDINGS.json")["files"]):
                self.assertEqual(digest(HERE / name), digest(path / name))


if __name__ == "__main__":
    unittest.main()
