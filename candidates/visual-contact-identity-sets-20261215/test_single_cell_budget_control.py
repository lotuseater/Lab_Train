import unittest

from single_cell_budget_control import GEOMETRY_A, GEOMETRY_B, PLACEMENTS, make_rows, run_control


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


if __name__ == "__main__":
    unittest.main(verbosity=2)
