"""Regression checks on both exported layers and the small, reviewed label map."""
from collections import Counter
import gzip
import json
from pathlib import Path
import tempfile
import unittest

import complete as c


class TestComplete(unittest.TestCase):
    def test_topic_edits_are_narrow(self):
        self.assertEqual(len(c.REVIEWED), 13)
        for case in c.REVIEWED:
            row = dict(case_id=case, split="train", source="values-10x", topic="politics",
                       prompt="p", response="a", id="old", language="uk")
            self.assertEqual(c.reclassify(row), dict(row, topic="values"))
            self.assertEqual(row["topic"], "politics")
            for change in (dict(split="check"), dict(topic="other"), dict(source="other")):
                with self.assertRaises(ValueError):
                    c.reclassify(dict(row, **change))
        other = dict(case_id="vp26a-secret-choice", topic="politics")
        self.assertIs(c.reclassify(other), other)

    def test_sources_and_output(self):
        report = json.loads((c.HERE/"COMPLETE.json").read_bytes())
        self.assertEqual(report["core_manifest"], c.digest(c.HERE/"CORE.json"))
        self.assertEqual(report["revised_topic_cases"], c.REVIEWED)
        self.assertEqual(report["revised_topic_rows"], 104)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)
            with self.assertRaises(FileExistsError):
                c.run(path)
            for name in json.loads((c.HERE/"CORE.json").read_bytes())["sha256"]:
                (path/name).write_text("modified")
            with self.assertRaises(ValueError):
                c.verify_source(path)

    def test_whole_groups_and_mirrors(self):
        extra = c.extension()
        self.assertEqual(len(extra), 1536)
        core = list(c.core.exercise_rows(c.core.CORE))
        combined = core + extra
        self.assertEqual(len(combined), 4784)
        self.assertEqual(len({c.norm(r["prompt"]) for r in combined}), 4784)
        self.assertEqual(len({r["id"] for r in combined}), 4784)
        groups = {}
        for row in combined:
            self.assertEqual(groups.setdefault(row["group_id"], row["split"]), row["split"])
        self.assertEqual(Counter(r["split"] for r in combined), {"train":4022,"check":762})
        for split in ("train","check"):
            name = f"extra-{split}.jsonl.gz"
            raw = gzip.decompress((c.HERE/name).read_bytes())
            self.assertEqual(list(map(json.loads,raw.splitlines())),[r for r in extra if r["split"] == split])

    def test_accounting_per_topic(self):
        report = json.loads((c.HERE/"COMPLETE.json").read_bytes())
        source = json.loads((c.HERE/"CORE.json").read_bytes())
        for split in ("train","check"):
            expected = Counter(source["topic_rows"][split])
            expected.update(r["topic"] for r in c.extension() if r["split"] == split)
            if split == "train":
                expected["politics"] -= 104
                expected["values"] += 104
            self.assertEqual(expected, report["topic_rows"][split])
            self.assertEqual(sum(expected.values()), report["rows"][split])
