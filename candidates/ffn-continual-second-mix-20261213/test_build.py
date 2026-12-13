"""Independent checks for the public second fact-mix candidate. Stdlib only."""
from __future__ import annotations

from collections import Counter
import hashlib
import json
import math
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import build as b


class SecondFactMixTests(unittest.TestCase):
    def test_seed_zero_bank_is_exact_and_commit_binds_generator(self):
        bank = Path(__file__).with_name("facts-s0.tsv").read_bytes()
        self.assertEqual(bank, b.anchor_tsv(0))
        self.assertEqual(len(bank.splitlines()), 601)
        self.assertEqual(hashlib.sha256(bank).hexdigest(),
                         "6132184cff7e57c66d4aa884f9d21f7ef17e2d37b60fcdcba04fbe9d956dcc62")

    def test_balanced_fact_assignments_per_batch_and_attribute(self):
        for seed in (0, 1, 2):
            facts = b.facts(seed)
            self.assertEqual(len(facts), 3600)
            self.assertEqual(len({x["fact_id"] for x in facts}), 3600)
            self.assertEqual(len({x["entity"] for x in facts}), 600)
            seen = Counter((x["batch"], x["attribute"], x["answer"]) for x in facts)
            self.assertEqual(len(seen), 3 * 6 * 10)
            self.assertEqual(set(seen.values()), {20})
            for x in facts:
                matched = next(a for a in b.ATTRS if a[0] == x["attribute"])
                self.assertIn(x["answer"], b.candidate_values(matched))
            self.assertTrue(all(x["entity"].startswith("Unit-") for x in facts))

    def test_cross_attribute_shortcut_correlation_guard(self):
        # A flat per-attribute class distribution alone is not enough.
        # The prior plain FNV ordering was highly correlated between some
        # attribute pairs (empirical MI > 0.7 nats); reject that shortcut.
        for seed in (0, 1, 2):
            by_entity = {}
            for r in b.facts(seed):
                by_entity.setdefault(r["entity"], {})[r["attribute"]] = int(r["answer"][-2:])
            rows = list(by_entity.values())
            for i, aa in enumerate(b.ATTRS):
                for bb in b.ATTRS[i+1:]:
                    observed = Counter((r[aa[0]], r[bb[0]]) for r in rows)
                    # Each marginal is exactly 60/600 for every value.
                    info_nats = sum((n / 600) * math.log(n * 100 / 600)
                                    for n in observed.values())
                    matching_code = sum(observed.get((v, v), 0) for v in range(10))
                    self.assertLess(info_nats, 0.15, (seed, aa[0], bb[0], info_nats))
                    self.assertLess(matching_code, 150, (seed, aa[0], bb[0], matching_code))

    def test_train_vs_heldout_templates_and_oracle(self):
        rows = list(b.records(0))
        self.assertEqual(len(rows), 39600)
        ids, training_prompts, eval_prompts = set(), set(), set()
        per_fact = Counter()
        per_batch = Counter()
        answers = {x["fact_id"]: x["answer"] for x in b.facts(0)}
        for row in rows:
            self.assertNotIn(row["id"], ids)
            ids.add(row["id"])
            self.assertEqual(row["target"], " " + answers[row["fact_id"]])
            self.assertNotIn(answers[row["fact_id"]], row["prompt"])
            per_fact[row["fact_id"], row["split"]] += 1
            per_batch[row["batch"], row["split"]] += 1
            if row["split"] == "train":
                self.assertNotIn(row["prompt"], training_prompts)
                training_prompts.add(row["prompt"])
                self.assertEqual(row["full_text"], row["prompt"] + row["target"] + ".")
                self.assertNotIn("candidate_values", row)
            else:
                self.assertNotIn(row["prompt"], eval_prompts)
                eval_prompts.add(row["prompt"])
                codes = row["candidate_values"]
                self.assertEqual(len(codes), 10)
                self.assertEqual(len(set(codes)), 10)
                self.assertTrue(all(len(x) == len(codes[0]) for x in codes))
                self.assertEqual(sum(x == answers[row["fact_id"]] for x in codes), 1)
        self.assertFalse(training_prompts.intersection(eval_prompts))
        self.assertEqual(set(v for (fid,split),v in per_fact.items()
                             if split == "train"), {8})
        self.assertEqual(set(v for (fid,split),v in per_fact.items()
                             if split == "template_heldout"), {3})
        for batch in range(3):
            self.assertEqual(per_batch[batch, "train"], 9600)
            self.assertEqual(per_batch[batch, "template_heldout"], 3600)

    def test_three_seed_sets_are_distinct(self):
        each = [b.facts(seed) for seed in range(3)]
        for i in range(3):
            for j in range(i+1,3):
                self.assertFalse({x["entity"] for x in each[i]} &
                                 {x["entity"] for x in each[j]})
                self.assertFalse({x["fact_id"] for x in each[i]} &
                                 {x["fact_id"] for x in each[j]})
        self.assertEqual(b.hash64("hello"), 0x16FE05A1C75BCD0F)

    def test_seed_range_is_rejected(self):
        for seed in (-1, 65536, "0", True):
            with self.subTest(seed=seed), self.assertRaises(ValueError):
                b.facts(seed)

    def test_fresh_outputs_and_sha_checks_are_deterministic(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            reports = [b.build(0, root / "first"), b.build(0, root / "second")]
            self.assertEqual(reports[0], reports[1])
            self.assertEqual([x["rows"] for x in reports[0]["files"]],
                             [3600, 28800, 10800])
            self.assertEqual(reports[0]["status"], "public_candidate_not_admitted")
            for folder in ("first", "second"):
                for item in reports[0]["files"]:
                    data = (root / folder / item["path"]).read_bytes()
                    self.assertEqual(hashlib.sha256(data).hexdigest(), item["sha256"])
                    self.assertEqual(len(data), item["bytes"])
                parsed = json.loads((root / folder / "manifest.json").read_text())
                self.assertEqual(parsed, reports[0])
            with self.assertRaises(FileExistsError):
                b.build(0, root / "first")

    def test_pinned_three_seed_outputs(self):
        ref = json.loads(Path(__file__).with_name("REFERENCE.json").read_text())
        self.assertEqual(ref["schema"], "lab.train.ffn-continual-second-mix.reference.v1")
        def git_blob_sha(data):
            return hashlib.sha1(b"blob " + str(len(data)).encode("ascii") + b"\0" + data).hexdigest()
        self.assertEqual(git_blob_sha(Path(b.__file__).read_bytes()),
                         ref["generator_git_blob_sha1"])
        self.assertEqual(git_blob_sha(Path(__file__).with_name("facts-s0.tsv").read_bytes()),
                         ref["anchor_git_blob_sha1"])
        with tempfile.TemporaryDirectory() as temp:
            for item in ref["seeds"]:
                with self.subTest(seed=item["seed"]):
                    outcome = b.build(item["seed"], Path(temp) / f"s{item['seed']}")
                    self.assertEqual(outcome["files"], item["files"])

    def test_modified_source_bank_refused_before_outputs(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "facts-s0.tsv").write_bytes(b"incorrect bank")
            with patch.object(b, "__file__", str(root / "build.py")):
                with self.assertRaisesRegex(ValueError, "source anchor"):
                    b.build(0, root / "should-not-exist")
            self.assertFalse((root / "should-not-exist").exists())


if __name__ == "__main__":
    unittest.main()
