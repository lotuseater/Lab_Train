from collections import defaultdict
from pathlib import Path
import tempfile
import unittest

from panel import HERE, ARMS, build, read, response, score


class DatedArithmeticTest(unittest.TestCase):
    def test_frozen_build(self):
        with tempfile.TemporaryDirectory() as temporary:
            out = Path(temporary)
            build(out)
            for file in out.iterdir():
                self.assertEqual(file.read_bytes(), (HERE / "data" / file.name).read_bytes(), file.name)

    def test_matched_immutable_quartets_and_single_value_twins(self):
        keys = read(HERE / "data/held-key.jsonl.gz")
        groups = defaultdict(dict)
        immutable = defaultdict(set)
        for row in keys:
            world, lang, obs, valid, arm = (row[k] for k in
                                            ("world_id", "language", "observed", "effective", "arm"))
            groups[world, lang, obs, valid][arm] = row
            immutable[world, arm].add(repr(row["statements"]))
            self.assertTrue(4 <= len(row["statements"]) <= 12)
            data = [step for step in row["worked"] if step.get("id") == "X"]
            if row["mode"] == "expiry" and valid == 8:
                self.assertEqual(data[0]["value"], 0)
                self.assertEqual(data[0]["kind"], "derived")
        self.assertEqual(len(groups), 1920)
        self.assertTrue(all(len(entries) == 1 for entries in immutable.values()))
        for rows in groups.values():
            self.assertEqual(set(rows), set(ARMS))
            base = rows["base"]
            self.assertEqual(base["answer"], rows["stale"]["answer"])
            self.assertEqual(base["evidence"], rows["stale"]["evidence"])
            self.assertNotEqual(base["answer"], rows["current"]["answer"])
            for arm in ("stale", "current"):
                changes = [(a, b) for a, b in zip(base["statements"], rows[arm]["statements"], strict=True) if a != b]
                self.assertEqual(len(changes), 1)
                a, b = changes[0]
                self.assertEqual(dict(a, value=b["value"]), b)

    def test_full_response_support_and_steps(self):
        keys = read(HERE / "data/held-key.jsonl.gz")
        predictions = [dict(id=r["id"], answer=response(r["language"], r["equations"],
                                                        r["evidence"], r["answer"])) for r in keys]
        report = score(keys, predictions)
        self.assertEqual(report["worlds"]["complete"], 240)
        self.assertEqual(report["quartets"]["complete"], 1440)
        self.assertEqual(report["twins"]["complete"], 1920)
        predictions[0]["answer"] += "\nextra claim"
        self.assertEqual(score(keys, predictions)["worlds"]["complete"], 239)
        self.assertEqual(score(keys, predictions[1:])["fields"]["all"]["missing"], 1)
        with self.assertRaises(ValueError):
            score(keys, predictions + [predictions[0]])
