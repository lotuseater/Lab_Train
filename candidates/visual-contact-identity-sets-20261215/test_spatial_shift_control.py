import unittest

from edge_xy_control import edge_xy
from frame_budget import evaluate_read
from single_cell_budget_control import GEOMETRY_A, GEOMETRY_B, PLACEMENTS
from spatial_shift_control import (
    SHIFTS, NORMALIZED_GEOMETRY_A, NORMALIZED_GEOMETRY_B,
    absolute_template_policy, make_rows, normalize_read_frame,
    normalized_template_policy, run_control, translate,
)
from tiny_xy import precise_xy
from xy_collision import packed_xy


class SpatialShiftControlTests(unittest.TestCase):
    def test_six_shared_shifts_collide_in_all_three_existing_encoders(self):
        for dx, dy in SHIFTS:
            a, b = translate(GEOMETRY_A, dx, dy), translate(GEOMETRY_B, dx, dy)
            for encoder in (packed_xy, precise_xy, edge_xy):
                with self.subTest(shift=(dx, dy), encoder=encoder.__name__):
                    self.assertEqual(encoder(a), encoder(b))

    def test_four_clips_cross_both_temporal_positions_and_both_pairs(self):
        for shift in SHIFTS:
            rows = make_rows(*shift)
            self.assertEqual(len(rows), 4)
            for placement, (pair_a, pair_b) in enumerate(PLACEMENTS):
                first, twin = rows[2 * placement:2 * placement + 2]
                self.assertEqual(first[0], pair_a)
                self.assertEqual(twin[0], pair_b)
                self.assertNotEqual(first[0], twin[0])
                self.assertEqual(tuple(map(edge_xy, first[1])),
                                 tuple(map(edge_xy, twin[1])))
                self.assertEqual(first[1][0], twin[1][0])

    def test_normalization_is_translation_invariant_but_only_after_read(self):
        for dx, dy in SHIFTS:
            for shape in (GEOMETRY_A, GEOMETRY_B):
                self.assertEqual(
                    normalize_read_frame(translate(shape, dx, dy)),
                NORMALIZED_GEOMETRY_A if shape == GEOMETRY_A else NORMALIZED_GEOMETRY_B)

    def test_absolute_templates_abstain_and_normalized_selector_covers(self):
        report = run_control()
        for shift in SHIFTS:
            key = f"{shift[0]},{shift[1]}"
            result = report["shifts"][key]
            absolute = result["absolute_template"]
            normalized = result["normalized_read_frame"]
            self.assertEqual(
                (absolute["total"], absolute["read_count"], absolute["saved_count"],
                 absolute["both_read"], absolute["both_saved"]),
                (4, 4, 4, 0, 0))
            self.assertEqual(
                (normalized["total"], normalized["read_count"], normalized["saved_count"],
                 normalized["both_read"], normalized["both_saved"]),
                (4, 10, 8, 4, 4))
            self.assertEqual(result["normalized_reads_per_clip"], [2, 3, 2, 3])

    def test_unknown_nontranslated_shape_abstains(self):
        from spatial_shift_control import UNKNOWN_GEOMETRY
        rows = make_rows(*SHIFTS[0])
        target, frames, _ = rows[0]
        altered = list(frames)
        pair_a, _ = PLACEMENTS[0]
        altered[pair_a[0]] = UNKNOWN_GEOMETRY
        row = (target, tuple(altered), target)
        previews = tuple(map(edge_xy, row[1]))
        stats = evaluate_read([row], normalized_template_policy(previews), budget=3)
        self.assertEqual((stats["read_count"], stats["saved_count"],
                          stats["both_read"], stats["both_saved"]), (1, 1, 0, 0))

    def test_four_four_is_non_collision_and_not_in_collision_denominator(self):
        result = run_control()["non_collision_control"]
        self.assertEqual(result["shift"], [4, 4])
        self.assertEqual(set(result["encoder_equal"].values()), {False})
        self.assertFalse(result["counted_as_collision"])
        self.assertEqual(len(SHIFTS), 6)

    def test_report_separates_reads_from_coverage(self):
        result = run_control()
        self.assertEqual(len(result["shifts"]), 6)
        for shift_result in result["shifts"].values():
            self.assertEqual(shift_result["absolute_template"]["read_count"], 4)
            self.assertEqual(shift_result["absolute_template"]["both_saved"], 0)
            self.assertEqual(shift_result["normalized_read_frame"]["read_count"], 10)
            self.assertEqual(shift_result["normalized_read_frame"]["both_saved"], 4)


if __name__ == "__main__":
    unittest.main(verbosity=2)
