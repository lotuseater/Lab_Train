from collections import Counter
import gzip
import json
import os
from pathlib import Path
import tempfile
import unittest

from build import BASE, HELD_BANDS, HERE, SEED, TRAIN_BANDS, build, digest, read_old


def load(path):
    with gzip.open(path, "rt", encoding="utf-8") as stream:
        return list(map(json.loads, stream))


class LongerBankTest(unittest.TestCase):
    def test_exact_mix_and_source_controls(self):
        original = read_old(json.loads((BASE / "MANIFEST.json").read_text()))
        fresh = load(HERE / "data/train-long.jsonl.gz")
        training = load(HERE / "data/train.jsonl.gz")
        self.assertEqual(len(training), 20000)
        self.assertEqual(len(fresh), 10000)
        self.assertEqual(Counter(r["subject"] for r in training),
                         Counter(r["subject"] for r in original["train"]))
        self.assertEqual({r["id"] for r in fresh}, {r["id"] for r in training if r["seed"] == SEED})
        self.assertEqual(len({r["index"] for r in training}), 20000)
        for name in ("dev", "words", "long", "shown"):
            file = f"data/{name}.jsonl.gz"
            self.assertEqual(digest((HERE / file).read_bytes()), digest((BASE / file).read_bytes()))
        for r in fresh:
            self.assertIn(len(r["statements"]), TRAIN_BANDS[r["subject"]])

    def test_held_inputs_and_byte_offsets(self):
        held = load(HERE / "data/longer.jsonl.gz")
        inputs = load(HERE / "data/longer-input.jsonl.gz")
        self.assertEqual(inputs, [dict(id=r["id"], prompt=r["prompt"]) for r in held])
        self.assertEqual(len(held), 256)
        by_subject = {s: set() for s in HELD_BANDS}
        for r in held:
            by_subject[r["subject"]].add(len(r["statements"]))
            self.assertEqual(r["prompt"].encode()[r["question_end"]:], b"\nAnswer:")
            self.assertEqual(len(r["statements"]), len(r["statement_ends"]))
            self.assertEqual(r["wordings_writer"], "deepseek-v4.1-flash")
        for subject, lengths in by_subject.items():
            self.assertEqual(lengths, set(HELD_BANDS[subject]))

    @unittest.skipUnless(os.getenv("FORMAL_LONGER_LAB"), "pinned Lab source required for rebuild")
    def test_exact_rebuild(self):
        with tempfile.TemporaryDirectory() as temp:
            out = Path(temp)
            build(Path(os.environ["FORMAL_LONGER_LAB"]), out)
            for path in out.iterdir():
                self.assertEqual(path.read_bytes(), (HERE / "data" / path.name).read_bytes(), path.name)
