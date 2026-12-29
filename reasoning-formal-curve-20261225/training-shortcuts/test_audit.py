from collections import defaultdict
import json
from pathlib import Path
import tempfile
import unittest

from audit import HERE, build, least_rules, load


class TrainingShortcutTest(unittest.TestCase):
    def test_audit_rebuild(self):
        with tempfile.TemporaryDirectory() as temporary:
            out = Path(temporary)
            build(out)
            for path in out.iterdir():
                self.assertEqual(path.read_bytes(), (HERE / "data" / path.name).read_bytes(), path.name)

    def test_controls_hold_sign_and_require_declared_proof_depth(self):
        module = load("w72-tollens")
        held = [row for name in ("held-key.jsonl.gz", "path-control-key.jsonl.gz", "dev.jsonl.gz")
                for row in module.read(module.HERE / "data" / name)]
        worlds = {row["world_id"] for row in held}
        prompts = {row["prompt"] for row in held}
        for depth in range(1, 6):
            groups = defaultdict(list)
            for row in module.read(HERE / f"data/logic-depth-{depth}.jsonl.gz"):
                self.assertNotIn(row["world_id"], worlds)
                self.assertNotIn(row["prompt"], prompts)
                self.assertEqual(row["depth"], depth)
                self.assertEqual(len(row["wording"]["templates"]), len(row["statements"]) + 1)
                groups[row["group_id"]].append(row)
            self.assertGreater(len(groups), 0)
            for intact, broken in groups.values():
                self.assertEqual([intact["answer"], broken["answer"]], ["false", "unknown"])
                self.assertEqual(intact["statements"][-1], broken["statements"][-1])
                self.assertEqual(intact["question"], broken["question"])
                self.assertEqual(least_rules(module, intact), depth)

    def test_chance_groups_and_held_separation(self):
        module = load("w72-chance-evidence")
        held = [row for name in ("held-key.jsonl.gz", "dev.jsonl.gz")
                for row in module.read(module.HERE / "data" / name)]
        worlds = {world for row in held for world in row["source_worlds"]}
        ids = {row["id"] for row in held}
        manifest = json.loads((HERE / "data/AUDIT.json").read_text())
        self.assertEqual(manifest["chance"]["independent-roots"]["only_relevant_branch"], 2400)
        for family in ("backward", "causal"):
            for depth in range(1, 4):
                groups = defaultdict(list)
                for row in module.read(HERE / f"data/chance-{family}-depth-{depth}.jsonl.gz"):
                    self.assertNotIn(row["id"], ids)
                    self.assertFalse(worlds.intersection(row["source_worlds"]))
                    self.assertEqual((row["family"], row["depth"]), (family, depth))
                    groups[row["group_id"]].append(row["state_polarities"][0])
                self.assertGreater(len(groups), 0)
                self.assertTrue(all(len(values) == 2 and set(values) == {False, True} for values in groups.values()))
