from collections import Counter
from hashlib import sha256
from pathlib import Path
import gzip
import json
import re
import tempfile
import unittest

import selection as s


def mirror(name):
    return gzip.decompress((s.HERE/(name+".jsonl.gz")).read_bytes())


class TestSelection(unittest.TestCase):
    def test_generated_bytes_and_splits(self):
        rows = list(s.exercise_rows(s.CORE))
        by_group, labels, ids, prompts = {}, {}, set(), set()
        self.assertEqual(len(rows), 3248)
        for r in rows:
            g, split = r["group_id"], r["split"]
            self.assertEqual(by_group.setdefault(g, split), split)
            labels.setdefault(r["family"], set()).add(split)
            self.assertNotIn(r["id"], ids)
            ids.add(r["id"])
            key = s.norm(r["prompt"])
            self.assertNotIn(key, prompts)
            prompts.add(key)
            self.assertEqual(r["question_sha256"], sha256(key.encode()).hexdigest())
        self.assertEqual(len(labels), 19)
        self.assertTrue(all(v == {"train", "check"} for v in labels.values()))
        for subset, stem in (("train", "additions"), ("check", "check")):
            expected = sorted((r for r in rows if r["split"] == subset), key=lambda r:r["id"])
            self.assertEqual(list(map(json.loads, mirror(stem).splitlines())), expected)

    def test_log_joins(self):
        table = json.loads((s.HERE/"CORE.json").read_bytes())
        for name in ("additions", "changes", "check"):
            self.assertEqual(sha256(mirror(name)).hexdigest(), table["sha256"][name+".jsonl"])
        changes = [json.loads(x) for x in mirror("changes").splitlines()]
        self.assertEqual(len({c["id"] for c in changes}), len(changes))
        self.assertEqual(Counter(c["reason"] for c in changes), {**table["excluded"], **table["edited"]})
        removed = {c["id"] for c in changes if c["action"] == "exclude"}
        self.assertTrue(s.OMIT.keys() <= removed)
        self.assertEqual(107137-len(removed)+mirror("additions").count(b"\n"),100158)
        old, _ = s.worked.load()
        held = {r["pack_row_id"]:r["split"] for r in old if r["split"] != "train"}
        self.assertEqual(Counter(held[k] for k in held.keys() & removed),
                         {"dev-select":1005,"dev-unseen":413})
        # Every row logged under a particular exclusion must have its original identity.
        for c in changes:
            if c["reason"] in {"dev-select","dev-unseen"}:
                self.assertEqual(held[c["id"]], c["reason"])

    def test_signed_speed_groups(self):
        pairs = {}
        for r in s.exercise_rows(s.CORE):
            if r["family"] not in ("signed-step","travel-distance"):
                continue
            a, b, time = map(int, re.findall(r"-?\d+", r["prompt"]))
            if r["language"] == "uk" and r["family"] == "travel-distance":
                b = time
            key = tuple(sorted((abs(a),abs(b))))
            self.assertEqual(pairs.setdefault(key,r["group_id"]), r["group_id"])
        self.assertEqual(len(pairs),64)

    def test_complementary_counts(self):
        def key(q, k):
            return s.symbolic(dict(topic="probability", family="mt-P6", lang="en",
                                   prompt=f"X~Binomial(n=3,p=1/{q}); P(X={k})=?\nAnswer: ?"))
        self.assertEqual(key(2, 1), key(2, 2))
        self.assertNotEqual(key(3, 1), key(3, 2))

    def test_cluster_and_unrelated_rows(self):
        def group(identifier):
            return s.cluster(dict(source_id=identifier, group_id="other"))
        self.assertEqual(group("bw1-s11-train-explaining_away-4-0"), "bw1-s11-explaining_away-4")
        self.assertEqual(group("bw1-s11-train-explaining_away-4-1"), "bw1-s11-explaining_away-4")
        self.assertEqual(group("other"), "other")

    def test_reject_wrong_parent_and_existing_destination(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            bad = folder/"bad.jsonl"
            bad.write_text("{}\n")
            with self.assertRaises(FileExistsError):
                s.run(folder)
            with self.assertRaises(ValueError):
                s.held_out(bad)
            with self.assertRaises(ValueError):
                s.screen(bad, (set(),set(),set(),{},set(),set()), {})
