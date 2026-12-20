"""Cross-check the cumulative manifest and whole-group selection for this round."""
from collections import Counter, defaultdict
import gzip
import json
import unittest

import reviewed
import refine as r


class Release(unittest.TestCase):
    def test_manifest(self):
        path = r.HERE/"reviewed"
        parent = r.HERE/"applied/EXTENDED.json"
        base = json.loads(parent.read_bytes())
        result = json.loads((path/"REVIEWED.json").read_bytes())
        self.assertEqual(r.digest(parent),reviewed.PIN)
        self.assertEqual(result["parent_manifest"],reviewed.PIN)
        self.assertEqual(result["parent_train"],base["sha256"]["train.jsonl"])
        self.assertEqual(result["protected_sha256"],r.LOCK)
        self.assertEqual(result["sha256"]["weights.json"],r.core.WEIGHTS)
        self.assertFalse(result["excluded"])
        for name in r.MIRRORS:
            data = gzip.decompress((path/(name+".gz")).read_bytes())
            self.assertEqual(r.sha256(data).hexdigest(),result["sha256"][name])
        with gzip.open(path/"edits.jsonl.gz") as stream:
            changes = list(map(json.loads,stream))
        self.assertEqual(Counter(x["reason"] for x in changes),result["revised"])
        self.assertEqual(len(changes),18472)
        self.assertEqual({x["action"] for x in changes},{"revise"})
        self.assertEqual(len({x[k] for x in changes for k in ("id","new_id")}),2*len(changes))
        for topic in r.LOCK:
            self.assertNotIn(topic, reviewed.EDITORS)
            self.assertEqual(result["topic_rows"]["train"][topic],base["topic_rows"]["train"][topic])
            self.assertNotIn(topic,result["topic_rows"]["check"])

    def test_groups(self):
        path = r.HERE/"reviewed"
        meta = json.loads((path/"REVIEWED.json").read_bytes())
        base = json.loads((r.HERE/"applied/EXTENDED.json").read_bytes())
        rows = r.additions(reviewed.EXTRA)
        sides, keys = defaultdict(set), set()
        self.assertEqual(len(rows),3168)
        self.assertEqual(len({r.norm(x["prompt"]) for x in rows}),len(rows))
        for x in rows:
            self.assertFalse(r.protected(x))
            self.assertNotIn(x["source_id"],keys)
            keys.add(x["source_id"])
            sides[x["group_id"]].add(x["split"])
            self.assertTrue((r.HERE.parent/x["source"]).is_file())
        self.assertEqual(len(sides),330)
        self.assertTrue(all(len(s)==1 for s in sides.values()))
        for split in ("train","check"):
            subset = [x for x in rows if x["split"]==split]
            data = gzip.decompress((path/f"delta-{split}.jsonl.gz").read_bytes())
            self.assertEqual(data,b"".join(map(r.line,subset)))
            topics = Counter(base["topic_rows"][split])
            topics.update(x["topic"] for x in subset)
            self.assertEqual(topics,meta["topic_rows"][split])
            self.assertEqual(sum(topics.values()),meta["rows"][split])


if __name__ == "__main__":
    unittest.main()
