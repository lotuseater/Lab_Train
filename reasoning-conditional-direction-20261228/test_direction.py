import json
import re
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from build import build, rows
from pair_index import DATA, OUTPUT, build as build_pair_index
from score import converse_shortcut, score


class DirectionTest(unittest.TestCase):
    def test_rebuild_and_split(self):
        with TemporaryDirectory() as tmp:
            out = Path(tmp)
            build(out)
            manifest = json.loads((DATA / "MANIFEST.json").read_text(encoding="utf-8"))
            filenames = {"MANIFEST.json", *manifest["files"]}
            self.assertEqual(filenames, {path.name for path in out.iterdir()})
            for name in filenames:
                self.assertEqual((DATA / name).read_bytes(), (out / name).read_bytes())
        train = list(rows("train"))
        held = list(rows("held"))
        self.assertEqual((len(train), len(held)), (576, 288))
        for lang in ("en", "uk"):
            self.assertEqual(
                Counter(k["verdict"] for _, k in held if k["language"] == lang),
                {"true": 36, "false": 36, "unknown": 72},
            )
        self.assertTrue(
            {k["group_id"] for _, k in train}.isdisjoint(k["group_id"] for _, k in held)
        )

    def test_direction_preserves_word_and_punctuation_multiset(self):
        prompts = {}
        for sample, key in rows("held"):
            pair = key["group_id"], key["language"], key["none"], key["complement"]
            words = Counter(re.findall(r"\w+|[^\w\s]", sample["prompt"].casefold()))
            if pair in prompts:
                first_words, first_label = prompts.pop(pair)
                self.assertEqual(words, first_words)
                self.assertNotEqual(key["label"], first_label)
            else:
                prompts[pair] = words, key["label"]
        self.assertFalse(prompts)

    def test_explicit_pair_index_covers_every_held_row_once(self):
        published = json.loads(OUTPUT.read_text(encoding="utf-8"))
        self.assertEqual(published, build_pair_index(DATA))
        held = list(rows("held"))
        order = published["evaluation_order"]
        self.assertEqual(Counter(order), Counter(sample["id"] for sample, _ in held))
        self.assertNotEqual(order, [sample["id"] for sample, _ in held])
        pairs = published["pairs"]
        self.assertEqual(len({pair["id"] for pair in pairs}), 144)
        member_ids = Counter(
            pair[field] for pair in pairs for field in ("forward_id", "reverse_id")
        )
        self.assertEqual(member_ids, Counter(sample["id"] for sample, _ in held))
        for pair in pairs:
            self.assertEqual(
                set(pair), {"id", "group_id", "language", "forward_id", "reverse_id"}
            )

    def test_pair_scores(self):
        keys = [key for _, key in rows("held")]
        gold = [{"id": k["id"], "answer": k["label"]} for k in keys]
        reference = score(keys, gold)
        self.assertEqual(reference["complete_worlds"], 18)
        self.assertEqual(reference["pairs"]["direction/flip"]["both_correct"], 144)
        self.assertEqual(
            reference["pairs"]["direction_and_state/invariant"]["both_correct"], 72
        )
        shortcut = score(keys, converse_shortcut(keys))
        self.assertEqual(shortcut["rows"]["all"]["correct"], 144)
        self.assertEqual(shortcut["pairs"]["direction/flip"]["both_correct"], 0)
        self.assertEqual(shortcut["complete_worlds"], 0)


if __name__ == "__main__":
    unittest.main()
