"""Negative controls for the graph screen, locked rows and public/training split."""
from collections import Counter, defaultdict
from fractions import Fraction
import gzip
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import refine as r
from refine import lamps as l


class Lamps(unittest.TestCase):
    def setUp(self):
        # Query X given Y is on. Z is a child of Y without any evidence.
        self.text = (l.INTRO[0] + "X lamp is on in 3 of 8. When X lamp is on, Y lamp is on in 6 of 8. "
                     "When X lamp is off, Y lamp is on in 2 of 8. "
                     "When Y lamp is lit, Z lamp is on in 4 of 8. When Y lamp is dark, Z lamp is on in 5 of 8. "
                     "Y lamp is lit. What is the probability that X lamp is lit? Give a fraction.")

    def test_ancestors(self):
        spec = l.parse(self.text)
        p, names, _ = l.solve(spec)
        self.assertEqual((p, names), (Fraction(9,14), ("X", "Y")))
        opposite = l.parse(self.text.replace("X lamp is lit?", "X lamp is off?"))
        self.assertEqual(l.solve(opposite)[0], 1-p)
        self.assertEqual(l.key(spec, names), l.key(opposite, names))
        self.assertIsNone(l.key(l.parse(self.text.replace("3 of 8", "7 of 16")), names))
        self.assertEqual(l.response(Fraction(5,16), "digit", False), ("2","round"))

    def test_reverse_axes(self):
        # X and Y are parents of the observed Z. Flip X and Z, including
        # both outputs and the X input axis in Z's conditional table.
        key = (("?", (), (3,)), ("?", (), (2,)), ("lit", (0,1), (1,2,3,5)))
        recoded = (("?", (), (5,)), ("?", (), (2,)), ("dark", (0,1), (5,3,7,6)))
        variants = l.recodings({key})
        self.assertEqual(len(variants), 8)
        self.assertIn(recoded, variants)
        self.assertEqual(l.recodings({recoded}), variants)
        self.assertNotIn(recoded[:2]+(("dark", (0,1), (7,6,5,3)),), variants)
        self.assertNotIn(recoded[:2]+(("lit", (0,1), (5,3,7,6)),), variants)

    def test_reject(self):
        for bad in (self.text.replace("X lamp is off", "X lamp is on"),
                    self.text.replace("3 of 8", "9 of 8"),
                    self.text.replace("6 of 8", "0 of 8").replace("2 of 8", "0 of 8"),
                    self.text.replace("Y lamp is lit. What", "X lamp is lit. What")):
            with self.assertRaises(ValueError):
                l.solve(l.parse(bad))


class Selection(unittest.TestCase):
    def test_lock(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            train, check = d/"train.jsonl", d/"check.jsonl"
            check.touch()
            v = dict(topic="values", source="values-10x", split="train", id="1", prompt="x", response="y")
            lines = r.line(v) + r.line(dict(v, id="2"))
            with patch.object(r, "LOCK", {"values":r.sha256(lines).hexdigest()}):
                train.write_bytes(lines)
                self.assertEqual(r.check_lock(d), r.LOCK)
                for other in (b"", lines + lines, lines.replace(b"\"x\"", b"\"w\""),
                              b"".join(reversed(lines.splitlines(keepends=True))), lines.replace(b"values", b"politics", 1)):
                    train.write_bytes(other)
                    with self.assertRaises(ValueError):
                        r.check_lock(d)
                train.write_bytes(lines)
                check.write_bytes(r.line(v))
                with self.assertRaises(ValueError):
                    r.check_lock(d)
            for topic in ("values", "politics", "logic"):
                with self.assertRaises(ValueError):
                    r.revised(dict(v, topic=topic), "z", "a")

    def test_inputs(self):
        with tempfile.TemporaryDirectory() as d:
            dest = Path(d)
            with self.assertRaises(FileExistsError):
                r.run(dest)
            manifest = dest/"manifest"
            manifest.write_bytes(r.line({"sha256":{"train.jsonl":r.hashtext("old")}}))
            (dest/"train.jsonl").write_text("new")
            with self.assertRaisesRegex(ValueError, "wrong input"):
                r.verify_parent(dest, manifest, r.digest(manifest))
            with self.assertRaisesRegex(ValueError, "wrong parent"):
                r.verify_parent(dest, manifest, "stale")

    def test_generated(self):
        checks = Counter()
        groups, prompts, ids = defaultdict(set), set(), set()
        fresh = r.additions((r.conditional, r.quantifiers))
        for row in fresh:
            split = row["split"]
            groups[row["group_id"]].add(split)
            ids.add(row["id"])
            prompts.add(r.norm(row["prompt"]))
            self.assertFalse(r.protected(row))
            if "undefined." in row["response"]:
                checks[split] += 1
        self.assertEqual(len(ids), 3840)
        self.assertEqual(len(prompts), 3840)
        self.assertEqual(len(groups), 240)
        self.assertTrue(all(len(v)==1 for v in groups.values()))
        self.assertEqual(checks, {"check":8, "train":40})
        for split in ("train","check"):
            payload = b"".join(r.line(row) for row in fresh if row["split"] == split)
            self.assertEqual(gzip.decompress((r.HERE/f"delta-{split}.jsonl.gz").read_bytes()), payload)

    def test_log(self):
        meta = json.loads((r.HERE/"REFINED.json").read_bytes())
        with gzip.open(r.HERE/"edits.jsonl.gz") as log:
            records = list(map(json.loads, log))
        self.assertEqual(len({row["id"] for row in records}), len(records))
        for action, key in (("revise", "revised"), ("exclude", "excluded")):
            self.assertEqual(Counter(row["reason"] for row in records if row["action"] == action), meta[key])
        self.assertEqual(meta["protected_sha256"], r.LOCK)


if __name__ == "__main__":
    unittest.main()
