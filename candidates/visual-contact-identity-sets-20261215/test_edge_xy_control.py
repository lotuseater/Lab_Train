import unittest

from collision_control import CONNECTED, SPLIT
from edge_xy_control import edge_xy, edge_policy, heldout_rows, run_control
from generator import components


class EdgeXYControlTests(unittest.TestCase):
    def test_layout_and_old_collision(self):
        a, b = edge_xy(CONNECTED), edge_xy(SPLIT)
        self.assertEqual(len(a), 16)
        self.assertEqual(len(b), 16)
        self.assertNotEqual(a, b)
        self.assertEqual((len(components(CONNECTED)), len(components(SPLIT))), (2, 3))
        self.assertTrue(any(code & 0x40 for code in a))
        self.assertFalse(any(code & 0x40 for code in b))

    def test_right_and_lower_edges_are_both_detected(self):
        horizontal = frozenset(((7, 3), (8, 3)))
        vertical = frozenset(((3, 7), (3, 8)))
        self.assertTrue(any(code & 0x40 for code in edge_xy(horizontal)))
        self.assertTrue(any(code & 0x40 for code in edge_xy(vertical)))

    def test_holdout_windows_do_not_leak_indices(self):
        rows = heldout_rows(False)
        self.assertEqual(len(rows), 4)
        for target, frames, _ in rows:
            self.assertIn(target, ((2, 3), (10, 11), (6, 7), (14, 15)))
            self.assertEqual(len(frames), 18)
        self.assertEqual(len({row[0] for row in rows}), 4)

    def test_distractors_force_ambiguity_instead_of_connectivity_claim(self):
        rows = heldout_rows(True)
        for _, frames, _ in rows:
            previews = tuple(edge_xy(frame) for frame in frames)
            candidates = [i for i, p in enumerate(previews) if any(v & 0x40 for v in p)]
            self.assertGreater(len(candidates), 2)
            self.assertEqual(tuple(edge_policy(previews)(18, lambda _: None)), (0, 1))

    def test_budgeted_comparison(self):
        result = run_control()
        self.assertTrue(result["old_precise_xy_bytes_equal"])
        self.assertFalse(result["new_edge_xy_bytes_equal"])
        self.assertEqual(result["old_pair_preview_only"]["both_saved"], 1)
        self.assertEqual(result["old_pair_frozen_precise_xy_policy"]["both_saved"], 0)
        self.assertEqual(result["old_pair_edge_rule"]["both_saved"], 2)
        self.assertEqual(result["heldout_clean"]["both_saved"], 4)
        self.assertEqual(result["heldout_with_independent_decoys"]["both_saved"], 0)
        for key in ("old_pair_preview_only", "old_pair_frozen_precise_xy_policy", "old_pair_edge_rule"):
            self.assertEqual(result[key]["read_count"], 4)
            self.assertEqual(result[key]["saved_count"], 4)
        for key in ("heldout_clean", "heldout_with_independent_decoys"):
            self.assertEqual(result[key]["read_count"], 8)
            self.assertEqual(result[key]["saved_count"], 8)


if __name__ == "__main__":
    unittest.main(verbosity=2)
