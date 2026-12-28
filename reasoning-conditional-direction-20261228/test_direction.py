import re
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from build import HERE, build, rows
from score import converse_shortcut, score


class DirectionTest(unittest.TestCase):
    def test_rebuild_and_split(self):
        with TemporaryDirectory() as tmp:
            out = Path(tmp)
            build(out)
            for expected in (HERE / "data").iterdir():
                self.assertEqual(
                    expected.read_bytes(), (out / expected.name).read_bytes()
                )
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
