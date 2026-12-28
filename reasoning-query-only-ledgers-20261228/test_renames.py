import json
from collections import Counter
import unittest

from build import LABELS
from renames import DATA, OUT, digest, evaluate, read


def fixture():
    keys = read(OUT / "key.jsonl.gz")
    originals = [
        {"id": row["id"], "answer": row["label"]}
        for row in read(DATA / "dev-key.jsonl.gz")
    ]
    renamed = [
        {"id": row["id"], "answer": LABELS[row["language"]][row["verdict"]]}
        for row in keys
    ]
    return keys, originals, renamed


class TestRenames(unittest.TestCase):
    def test_hashes_and_alias_balance(self):
        keys, _, _ = fixture()
        manifest = json.loads((OUT / "MANIFEST.json").read_text())
        for name, expected in manifest["files"].items():
            self.assertEqual(digest((OUT / name).read_bytes()), expected)
        counts = Counter(
            (row["alias"], row["verdict"], row["language"]) for row in keys
        )
        self.assertEqual(len(counts), 18)
        self.assertEqual(set(counts.values()), {288})
        self.assertEqual(manifest["length_matched_to_original"], 5184)

    def test_baseline_and_false_regressions(self):
        keys, originals, renamed = fixture()
        exact = evaluate(originals, renamed, keys)
        self.assertEqual(exact["complete_triplets"], 1728)
        self.assertEqual(exact["complete_original_and_renamed_worlds"], 72)
        self.assertEqual(exact["source_rows_all_renames_correct"], 864)
        for row, prediction in zip(keys, renamed, strict=True):
            if row["alias"] == "X" and row["verdict"] == "false":
                prediction["answer"] = LABELS[row["language"]]["unknown"]
        changed = evaluate(originals, renamed, keys)
        self.assertEqual(changed["strata"]["false/X"]["regressed"], 576)
        self.assertEqual(changed["strata"]["confusion/false"]["unknown"], 576)
        self.assertEqual(changed["strata"]["true"]["regressed"], 0)
        self.assertEqual(changed["complete_original_and_renamed_worlds"], 0)

    def test_reject_missing(self):
        keys, originals, renamed = fixture()
        with self.assertRaisesRegex(ValueError, "inventories"):
            evaluate(originals, renamed[:-1], keys)


if __name__ == "__main__":
    unittest.main()
