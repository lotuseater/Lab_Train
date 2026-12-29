from collections import defaultdict
from pathlib import Path
import re
import tempfile
import unittest

from panel import HERE, VERDICTS, build, compare, load, score


class DeepPanelTest(unittest.TestCase):
    def test_exact_regeneration(self):
        with tempfile.TemporaryDirectory() as out:
            build(Path(out))
            for artifact in Path(out).iterdir():
                self.assertEqual(artifact.read_bytes(), (HERE / "data" / artifact.name).read_bytes(), artifact.name)

    def test_world_structure_and_visible_control(self):
        module = load("w72-tollens")
        topology_sets = {}
        for split, count in (("pilot", 48), ("confirmation", 400)):
            keys = list(module.read(HERE / "data" / f"{split}-key.jsonl.gz"))
            rows = {r["id"]: r for r in module.read(HERE / "data" / f"{split}-input.jsonl.gz")}
            self.assertEqual(len(rows), count * 4)
            twins = defaultdict(list)
            topology_sets[split] = {r["topology"] for r in keys}
            self.assertEqual(len(topology_sets[split]), count)
            for r in keys:
                twins[r["world_id"], r["language"]].append(r)
            for a, b in twins.values():
                tokens = [sorted(re.findall(r"\w+|[^\w\s]", rows[r["id"]]["prompt"])) for r in (a, b)]
                self.assertEqual(*tokens)
                self.assertEqual(a["depth"], b["depth"])
                self.assertEqual(a["answer"], "unknown")
                self.assertEqual(b["answer"], "true" if b["polarity"] else "false")
        self.assertFalse(topology_sets["pilot"] & topology_sets["confirmation"])

    def test_world_scoring_and_paired_missingness(self):
        module = load("w72-tollens")
        keys = list(module.read(HERE / "data/pilot-key.jsonl.gz"))
        gold = [dict(id=r["id"], answer=VERDICTS[r["language"]][r["answer"]]) for r in keys]
        unknown = [dict(id=r["id"], answer=VERDICTS[r["language"]]["unknown"]) for r in keys]
        self.assertEqual(score(keys, gold)["bilingual_worlds_complete"], 48)
        self.assertEqual(score(keys, unknown)["bilingual_worlds_complete"], 0)
        self.assertEqual(compare(keys, unknown, gold)["depth-4"]["candidate_only"], 24)
        result = compare(keys, gold, gold[1:])
        self.assertEqual(result["depth-4"]["missing"], 1)
        self.assertEqual(result["depth-4"]["matched"], 23)
