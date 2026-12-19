import unittest

from collision_control import CONNECTED, SPLIT
from edge_xy_control import (
    edge_xy, edge_policy, heldout_rows, crossed_distractor_rows,
    _paired_byte_and_selection, run_control,
)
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

    def test_clean_holdout(self):
        rows = heldout_rows(False)
        self.assertEqual(len(rows), 4)
        stats = run_control()["heldout_clean"]
        self.assertEqual((stats["total"], stats["read_count"], stats["saved_count"],
                          stats["both_saved"]), (4, 8, 8, 4))

    def test_same_distractor_schedule_under_both_labels(self):
        rows = crossed_distractor_rows()
        self.assertEqual(len(rows), 8)
        for i in range(0, len(rows), 2):
            a, b = rows[i:i + 2]
            self.assertNotEqual(a[0], b[0])
            self.assertEqual(a[1][0], b[1][0])
            self.assertEqual(a[1][17], b[1][17])
        # Both schedule orientations occur at both held-out placements.
        self.assertEqual(rows[0][1][0], rows[1][1][0])
        self.assertEqual(rows[2][1][0], rows[3][1][0])
        self.assertNotEqual(rows[0][1][0], rows[2][1][0])

    def test_crossed_bytes_differ_but_selector_fails_closed(self):
        rows = crossed_distractor_rows()
        pairs = _paired_byte_and_selection(rows)
        self.assertEqual(len(pairs), 4)
        self.assertTrue(all(pair["preview_bytes_differ"] for pair in pairs))
        self.assertTrue(all(pair["selected_a"] == (0, 1) and
                            pair["selected_b"] == (0, 1) for pair in pairs))
        self.assertFalse(any(pair["a_correct"] or pair["b_correct"] for pair in pairs))
        stats = run_control()["heldout_crossed"]
        self.assertEqual((stats["total"], stats["read_count"], stats["saved_count"],
                          stats["both_saved"]), (8, 16, 16, 0))

    def test_old_pair_budget_and_result(self):
        result = run_control()
        self.assertTrue(result["old_precise_xy_bytes_equal"])
        self.assertFalse(result["new_edge_xy_bytes_equal"])
        self.assertEqual(result["old_pair_preview_only"]["both_saved"], 1)
        self.assertEqual(result["old_pair_frozen_precise_xy_policy"]["both_saved"], 0)
        self.assertEqual(result["old_pair_edge_rule"]["both_saved"], 2)
        for key in ("old_pair_preview_only", "old_pair_frozen_precise_xy_policy",
                    "old_pair_edge_rule"):
            self.assertEqual((result[key]["read_count"], result[key]["saved_count"]), (4, 4))


if __name__ == "__main__":
    unittest.main(verbosity=2)
