from collections import defaultdict
from hashlib import sha256
import unittest

from panel import response
from temporal_pairs import HERE, PANELS, pairs, read, report


def reply(row, source=None):
    gold = row if source is None else source
    return dict(id=row["id"], answer=response(gold["language"], gold["equations"], gold["evidence"], gold["answer"]))


class CutoffPairsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.panels = {}
        for name, (folder, pin) in PANELS.items():
            path = HERE / folder / "held-key.jsonl.gz"
            assert sha256(path.read_bytes()).hexdigest() == pin
            cls.panels[name] = read(path)

    def test_frozen_pairs_and_analytic_floors(self):
        changed_counts = {"330": (1250, 600), "331": (3456, 864)}
        for name, keys in self.panels.items():
            output = report(keys, {"asof": [reply(r) for r in keys]}, "asof")
            cells = output["arms"]["asof"]["cells"]
            floor = output["later_copy_baseline"]
            self.assertEqual(cells["all"]["pairs"], len(keys))
            self.assertEqual(cells["all"]["both_full"], len(keys))
            for axis, count in zip(("observed", "effective"), changed_counts[name], strict=True):
                change = f"{axis}/changed-answer"
                self.assertEqual(cells[change]["both_answers"], count)
                self.assertEqual(floor[change]["both_answers"], 0)
            if name == "330":
                changed_support = floor["observed/changed-work-or-support"]
                self.assertEqual((changed_support["pairs"], changed_support["both_full"]), (10, 0))
                self.assertEqual(changed_support["both_answers"], 10)

    def grid_with_a_changed_observation(self):
        by_world = defaultdict(list)
        for r in self.panels["330"]:
            by_world[r["world_id"], r["language"], r["arm"]].append(r)
        for group in by_world.values():
            for axis, early, late in pairs(group):
                if axis == "observed" and early["answer"] != late["answer"]:
                    return group, early, late
        self.fail("no changed observation fixture")

    def test_wrong_latest_and_same_row_comparison(self):
        grid, early, late = self.grid_with_a_changed_observation()
        correct = [reply(r) for r in grid]
        replaced = [reply(r, late if r["id"] == early["id"] else None) for r in grid]
        out = report(grid, {"asof": correct, "full": replaced}, "asof", {"asof": "pinned order"})
        cell = "observed/changed-answer"
        self.assertEqual(out["arms"]["full"]["cells"][cell]["earlier_matches_wrong_later_full"], 1)
        self.assertEqual(out["arms"]["asof"]["replay_order"], "pinned order")
        self.assertEqual(out["comparison_vs_asof"]["full"][cell]["asof_only"], 1)
        reverse = report(grid, {"asof": replaced, "full": correct}, "asof")
        self.assertEqual(reverse["comparison_vs_asof"]["full"][cell]["comparison_only"], 1)

    def test_missing_and_malformed_replies_are_distinct(self):
        grid, early, _ = self.grid_with_a_changed_observation()
        complete = [reply(r) for r in grid]
        partial = [row for row in complete if row["id"] != early["id"]]
        cell = "all"
        out = report(grid, {"asof": complete, "other": partial}, "asof")
        self.assertEqual(out["comparison_vs_asof"]["other"][cell]["unmatched"], 2)
        partial.append(dict(id=early["id"], answer="No date needed."))
        out = report(grid, {"asof": complete, "other": partial}, "asof")
        self.assertEqual(out["comparison_vs_asof"]["other"][cell]["unmatched"], 0)
        self.assertEqual(out["comparison_vs_asof"]["other"][cell]["asof_only"], 2)
        with self.assertRaisesRegex(ValueError, "invalid raw reply"):
            report(grid, {"asof": complete + complete}, "asof")
        with self.assertRaisesRegex(ValueError, "invalid cutoff grid"):
            report(grid[:-1], {"asof": []}, "asof")
