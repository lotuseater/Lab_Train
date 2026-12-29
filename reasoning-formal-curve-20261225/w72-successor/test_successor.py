from collections import Counter, defaultdict
import json
from pathlib import Path
import tempfile
import unittest

from build import FROZEN, HERE, SOURCE, build, digest, read, sentences


RECORD = ("statements", "question", "answer", "formal", "seed", "split", "subject", "index")


class W72SuccessorTest(unittest.TestCase):
    def test_exact_rebuild_and_frozen_splits(self):
        with tempfile.TemporaryDirectory() as directory:
            out = Path(directory)
            build(out)
            for file in out.iterdir():
                self.assertEqual(digest(file), digest(HERE / "data" / file.name), file.name)
        for split in FROZEN:
            filename = split + ".jsonl.gz"
            self.assertEqual(digest(SOURCE / filename), digest(HERE / "data" / filename))

    def test_formal_records_and_paired_views(self):
        data = HERE / "data"
        paired_originals = {}
        formal_by_split = defaultdict(set)
        for split, original_split in (("train", "train"), ("held_transfer", "other")):
            for row, old in zip(read(data / f"{split}.jsonl.gz"),
                                read(SOURCE / f"{original_split}.jsonl.gz"), strict=True):
                self.assertEqual(tuple(row[k] for k in RECORD), tuple(old[k] for k in RECORD))
                formal_by_split[split].add(row["formal"])
                n = len(row["statements"])
                self.assertEqual(len(row["template_family_ids"]), n)
                self.assertEqual(len(row["statement_template_ids"]), n)
                if split == "train":
                    for i, (slot, _) in enumerate(row["statements"]):
                        if slot in ("r_not", "r_ifnot"):
                            self.assertEqual(sentences(row)[i], sentences(old)[i])
                if "pair_id" in row:
                    self.assertNotIn(row["pair_id"], paired_originals)
                    paired_originals[row["pair_id"]] = row
        for row in read(data / "train_pairs.jsonl.gz"):
            other = paired_originals.pop(row["pair_id"])
            self.assertEqual(tuple(row[k] for k in RECORD), tuple(other[k] for k in RECORD))
            self.assertNotEqual(row["prompt"], other["prompt"])
        self.assertFalse(paired_originals)
        self.assertFalse(formal_by_split["train"] & formal_by_split["held_transfer"])

    def test_family_and_template_coverage(self):
        data = HERE / "data"
        manifest = json.loads((data / "WORDINGS.json").read_text())
        plain = Counter()
        for split in ("train", "train_pairs"):
            for row in read(data / f"{split}.jsonl.gz"):
                plain.update(row["template_family_ids"])
        held = defaultdict(set)
        for row in read(data / "held_transfer.jsonl.gz"):
            self.assertFalse(plain.keys() & set(row["template_family_ids"]))
            held[row["subject"]].update(row["statement_template_ids"])
        self.assertEqual({s: len(v) for s, v in held.items()}, manifest["held_statement_templates"])
        self.assertTrue(all(len(v) >= 60 for v in held.values()))
        self.assertEqual(manifest["paired_worlds"], 480)
