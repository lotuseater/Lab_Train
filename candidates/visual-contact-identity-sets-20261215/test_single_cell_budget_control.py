import unittest

from single_cell_budget_control import (
    GEOMETRY_A, GEOMETRY_B, UNKNOWN_GEOMETRY, PLACEMENTS, make_rows, run_control,
)


class SingleCellBudgetControlTests(unittest.TestCase):
    def test_real_exact_local_geometry_collision(self):
        from edge_xy_control import edge_xy
        from tiny_xy import precise_xy
        from xy_collision import packed_xy
        self.assertNotEqual(GEOMETRY_A, GEOMETRY_B)
        for encoder in (packed_xy, precise_xy, edge_xy):
            self.assertEqual(encoder(GEOMETRY_A), encoder(GEOMETRY_B))
        self.assertTrue(all(x // 8 == 0 and y // 8 == 0
                            for shape in (GEOMETRY_A, GEOMETRY_B)
                            for x, y in shape))

    def test_twins_have_identical_18_by_16_bytes_and_swap_pair(self):
        from edge_xy_control import edge_xy
        rows = make_rows()
        self.assertEqual(len(rows), 4)
        for placement in range(2):
            a, b = rows[2 * placement:2 * placement + 2]
            self.assertEqual(len(a[1]), 18)
            self.assertTrue(all(len(edge_xy(frame)) == 16 for frame in a[1]))
            self.assertEqual(tuple(map(edge_xy, a[1])), tuple(map(edge_xy, b[1])))
            self.assertEqual(a[1][0], b[1][0])
            self.assertEqual(a[0], PLACEMENTS[placement][0])
            self.assertEqual(b[0], PLACEMENTS[placement][1])
            self.assertNotEqual(a[0], b[0])
            self.assertNotEqual(a[0], (0, 1))
            self.assertNotEqual(b[0], (0, 1))

    def test_budget_matrix_counts_every_actual_read(self):
        result = run_control()["budgets"]
        expected = {
            "2": {
                "fixed_decoy": (4, 8, 8, 0, 0),
                "shared_cell_unchanged": (4, 8, 8, 0, 0),
                "adaptive_trial": (4, 8, 8, 2, 2),
                "label_aware_oracle": (4, 8, 8, 4, 4),
            },
            "3": {
                "fixed_decoy": (4, 8, 8, 0, 0),
                "shared_cell_unchanged": (4, 8, 8, 0, 0),
                "adaptive_trial": (4, 12, 8, 4, 4),
                "label_aware_oracle": (4, 8, 8, 4, 4),
            },
        }
        for budget, methods in expected.items():
            for method, values in methods.items():
                actual = result[budget][method]
                self.assertEqual(tuple(actual[key] for key in
                                       ("total", "read_count", "saved_count",
                                        "both_read", "both_saved")),
                                 values, (budget, method, actual))

    def test_adaptive_respects_each_clip_budget(self):
        from frame_budget import evaluate_read
        from single_cell_budget_control import adaptive_trial_policy
        from edge_xy_control import edge_xy
        for row in make_rows():
            previews = tuple(map(edge_xy, row[1]))
            for budget in (2, 3):
                stats = evaluate_read([row], adaptive_trial_policy(previews, budget), budget)
                self.assertLessEqual(stats["read_count"], budget)
                self.assertEqual(stats["saved_count"], 2)

    def test_early_stop_matrix_and_per_clip_reads(self):
        early = run_control()["adaptive_early_stop"]
        self.assertEqual(early["reads_per_clip"], [2, 3, 2, 3])
        self.assertEqual((early["total"], early["read_count"], early["saved_count"],
                          early["both_read"], early["both_saved"]),
                         (4, 10, 8, 4, 4))
        self.assertEqual(early["template_scope"], "known exact synthetic geometry only")

    def test_early_stop_unknown_first_geometry_abstains(self):
        from frame_budget import evaluate_read
        from edge_xy_control import edge_xy
        from single_cell_budget_control import adaptive_early_stop_policy
        target, frames, _ = make_rows()[0]
        altered = list(frames)
        altered[2] = UNKNOWN_GEOMETRY
        row = (target, tuple(altered), target)
        previews = tuple(map(edge_xy, row[1]))
        stats = evaluate_read([row], adaptive_early_stop_policy(previews), budget=3)
        self.assertEqual((stats["read_count"], stats["saved_count"],
                          stats["both_read"], stats["both_saved"]), (1, 1, 0, 0))

    def test_early_stop_unknown_second_geometry_abstains(self):
        from frame_budget import evaluate_read
        from edge_xy_control import edge_xy
        from single_cell_budget_control import adaptive_early_stop_policy
        target, frames, _ = make_rows()[1]  # first pair is B; second pair is A
        altered = list(frames)
        altered[10] = UNKNOWN_GEOMETRY
        row = (target, tuple(altered), target)
        previews = tuple(map(edge_xy, row[1]))
        stats = evaluate_read([row], adaptive_early_stop_policy(previews), budget=3)
        self.assertEqual((stats["read_count"], stats["saved_count"],
                          stats["both_read"], stats["both_saved"]), (2, 2, 0, 0))


if __name__ == "__main__":
    unittest.main(verbosity=2)
