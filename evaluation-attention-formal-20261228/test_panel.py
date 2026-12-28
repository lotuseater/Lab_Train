from collections import Counter
import gzip
import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from build import COUNTS, HERE, digest, existing, proof_depth, record_id
from eval_key import KEY_NAME, make_key


class FormalAttentionTest(unittest.TestCase):
    def test_evaluator_key_matches_every_native_row(self):
        data = HERE / "data"
        source = data / "held_all.jsonl.gz"
        release = HERE / "eval"
        with TemporaryDirectory() as out:
            output = Path(out)
            make_key(source, output)
            for name in (KEY_NAME, "EVAL-KEY.json"):
                self.assertEqual(
                    (release / name).read_bytes(), (output / name).read_bytes()
                )
        with gzip.open(source, "rt", encoding="utf-8") as formal:
            with gzip.open(release / KEY_NAME, "rt", encoding="utf-8") as keys:
                for row, key in zip(
                    map(json.loads, formal), map(json.loads, keys), strict=True
                ):
                    expected = {
                        field: row[field]
                        for field in ("id", "world_id", "answer", "language", "length")
                    }
                    self.assertEqual(key, {**expected, "family": row["subject"]})
        with TemporaryDirectory() as out:
            with self.assertRaisesRegex(ValueError, "byte-identical"):
                make_key(release / KEY_NAME, Path(out))

    def test_pins_order_and_depth(self):
        data = HERE / "data"
        manifest = json.loads((data / "MANIFEST.json").read_text())
        path = data / manifest["file"]
        self.assertEqual(digest(path.read_bytes()), manifest["sha256"])
        with gzip.open(path, "rt", encoding="utf-8") as stream:
            rows = list(map(json.loads, stream))
        worlds = [record_id(r) for r in rows]
        self.assertEqual(len(worlds), 4096)
        self.assertEqual(len(set(worlds)), len(worlds))
        self.assertEqual(worlds, sorted(worlds))
        self.assertEqual(Counter((r["subject"], r["length"]) for r in rows), COUNTS)
        previous, pins = existing()
        self.assertEqual(pins, manifest["dedup_prior_gzip_sha256"])
        self.assertTrue(set(worlds).isdisjoint(previous))
        for i, row in enumerate(rows):
            self.assertEqual(
                (row["index"], row["id"], row["world_id"]), (i, worlds[i], worlds[i])
            )
            self.assertEqual(len(row["statement_ends"]), len(row["statements"]))
            self.assertEqual(row["statement_ends"], sorted(set(row["statement_ends"])))
            self.assertLess(row["statement_ends"][-1], row["question_end"])
            self.assertLessEqual(row["question_end"], len(row["prompt"]))
            if row["subject"] == "logic":
                answer, depth = proof_depth(row["statements"], row["question"])
                self.assertEqual((row["answer"], row["proof_depth"]), (answer, depth))
                if row["length"] == "long" and answer != "unknown":
                    self.assertGreaterEqual(depth, 7)
