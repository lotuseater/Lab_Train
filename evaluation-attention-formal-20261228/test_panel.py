from collections import Counter
import gzip
import json
import unittest

from build import COUNTS, HERE, digest, existing, proof_depth, record_id


class FormalAttentionTest(unittest.TestCase):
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
