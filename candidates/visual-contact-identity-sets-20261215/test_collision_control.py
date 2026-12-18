import unittest

from collision_control import (
    CONNECTED, SPLIT, PAIR_A, PAIR_B, paired_rows, run_control,
)
from boundary_xy import _groups
from tiny_xy import precise_xy


class PairedPreviewCollisionTests(unittest.TestCase):
    def test_full_preview_sequences_are_identical(self):
        rows = paired_rows()
        previews = [tuple(precise_xy(frame) for frame in row[1]) for row in rows]
        self.assertEqual(len(previews[0]), 18)
        self.assertTrue(all(len(frame) == 16 for frame in previews[0]))
        self.assertEqual(previews[0], previews[1])
        self.assertTrue(set(PAIR_A).isdisjoint(PAIR_B))
        candidate_indices = set(PAIR_A + PAIR_B)
        for index in set(range(18)) - candidate_indices:
            self.assertEqual(rows[0][1][index], rows[1][1][index])
        for index in candidate_indices:
            self.assertNotEqual(rows[0][1][index], rows[1][1][index])
            self.assertEqual(previews[0][index], previews[1][index])

    def test_collision_survives_grouping_but_labels_differ(self):
        from generator import components
        self.assertEqual(precise_xy(CONNECTED), precise_xy(SPLIT))
        self.assertEqual(_groups(precise_xy(CONNECTED)),
                         _groups(precise_xy(SPLIT)))
        self.assertEqual((len(components(CONNECTED)), len(components(SPLIT))),
                         (2, 3))

    def test_unchanged_policy_and_preview_only_ceiling(self):
        result = run_control()
        frozen = result["boundary_policy"]
        tied = result["preview_only_tiebreak"]
        self.assertEqual((frozen["read_count"], frozen["saved_count"]), (4, 4))
        self.assertEqual((tied["read_count"], tied["saved_count"]), (4, 4))
        self.assertEqual(frozen["both_saved"], 0)
        self.assertEqual(frozen["saved_indices_ceiling"], 1)
        self.assertEqual(tied["both_saved"], 1)
        self.assertEqual(tied["saved_indices_ceiling"], 1)

    def test_label_aware_oracle_reads_exactly_twice(self):
        oracle = run_control()["oracle"]
        self.assertEqual(oracle, {
            "total": 2, "read_count": 4, "saved_count": 4,
            "both_read": 2, "both_saved": 2,
        })


if __name__ == "__main__":
    unittest.main(verbosity=2)
