"""Verify the published additions and their relation to the preceding selection."""
from collections import Counter, defaultdict
import gzip
import json
import unittest

import extend
import refine as r


class AppliedTests(unittest.TestCase):
    def test_join_and_edits(self):
        base = json.loads((r.HERE/"REFINED.json").read_bytes())
        folder = r.HERE/"applied"
        report = json.loads((folder/"EXTENDED.json").read_bytes())
        self.assertEqual(r.digest(r.HERE/"REFINED.json"), extend.PIN)
        self.assertEqual(report["parent_manifest"], extend.PIN)
        self.assertEqual(report["parent_train"], base["sha256"]["train.jsonl"])
        self.assertEqual(report["sha256"]["weights.json"], r.core.WEIGHTS)
        self.assertEqual(report["protected_sha256"], r.LOCK)
        self.assertEqual(report["excluded"], {})
        log = gzip.decompress((folder/"edits.jsonl.gz").read_bytes())
        self.assertEqual(r.sha256(log).hexdigest(), report["sha256"]["edits.jsonl"])
        edits = list(map(json.loads, log.splitlines()))
        self.assertEqual(Counter(x["reason"] for x in edits), report["revised"])
        self.assertEqual({x["action"] for x in edits}, {"revise"})
        self.assertEqual(len(edits), 537)
        self.assertEqual(len({x[k] for x in edits for k in ("id","new_id")}), 2*len(edits))
        for topic in r.LOCK:
            self.assertNotIn(topic, report["topic_rows"]["check"])
            self.assertEqual(report["topic_rows"]["train"][topic], base["topic_rows"]["train"][topic])

    def test_mirrors(self):
        base = json.loads((r.HERE/"REFINED.json").read_bytes())
        folder = r.HERE/"applied"
        report = json.loads((folder/"EXTENDED.json").read_bytes())
        rows = r.additions(extend.EXTRA)
        groups, sources, topics = defaultdict(set), set(), Counter()
        for row in rows:
            self.assertFalse(r.protected(row))
            self.assertNotIn(row["source_id"], sources)
            sources.add(row["source_id"])
            groups[row["group_id"]].add(row["split"])
            topics[row["topic"]] += 1
        self.assertEqual(topics, {"ukrainian":24, "concise":32, "mathematics":216, "physics":288,
                                  "drone-navigation":216, "flight-simulation":216,
                                  "python":114, "cpp":200, "software-engineering":192})
        self.assertEqual(len(groups), 224)
        self.assertTrue(all(len(members)==1 for members in groups.values()))
        for split in ("train", "check"):
            name = f"delta-{split}.jsonl"
            actual = gzip.decompress((folder/(name+".gz")).read_bytes())
            self.assertEqual(r.sha256(actual).hexdigest(), report["sha256"][name])
            selected = [x for x in rows if x["split"] == split]
            self.assertEqual(actual, b"".join(map(r.line, selected)))
            counts = Counter(base["topic_rows"][split])
            counts.update(x["topic"] for x in selected)
            self.assertEqual(counts, report["topic_rows"][split])
            self.assertEqual(sum(counts.values()), report["rows"][split])


if __name__ == "__main__":
    unittest.main()
