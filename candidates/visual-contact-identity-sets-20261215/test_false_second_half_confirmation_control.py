import unittest

from edge_xy_control import edge_xy
from single_cell_budget_control import GEOMETRY_A, GEOMETRY_B, PLACEMENTS
from spatial_shift_control import SHIFTS, translate
from false_second_half_confirmation_control import (
    READ_BUDGET, VARIANTS, _verified_pair_policy, make_rows, run_control,
)


class FalseSecondHalfConfirmationTests(unittest.TestCase):
    def test_matrix_has_24_positive_and_12_negative_clips(self):
        self.assertEqual(len(SHIFTS), 6)
        self.assertEqual(len(VARIANTS), 3)
        self.assertEqual(sum(1 for _ in SHIFTS for _ in (0, 1) for _ in ("true_first", "true_second")), 24)
        self.assertEqual(sum(1 for _ in SHIFTS for _ in (0, 1)), 12)

    def test_each_candidate_pair_starts_with_a_and_labels_do_not_change_previews(self):
        for dx, dy in SHIFTS:
            for placement in (0, 1):
                triplet = make_rows(dx, dy, placement)
                previews = [tuple(map(edge_xy, item["row"][1])) for item in triplet]
                self.assertEqual(previews[0], previews[1])
                self.assertEqual(previews[1], previews[2])
                pair_a, pair_b = PLACEMENTS[placement]
                shifted_a = translate(GEOMETRY_A, dx, dy)
                for item in triplet:
                    frames = item["row"][1]
                    self.assertEqual(frames[pair_a[0]], shifted_a)
                    self.assertEqual(frames[pair_b[0]], shifted_a)

    def test_true_pair_crosses_first_and_second_candidate(self):
        for dx, dy in SHIFTS:
            for placement in (0, 1):
                first, second, negative = make_rows(dx, dy, placement)
                pair_a, pair_b = PLACEMENTS[placement]
                self.assertEqual(first["true_pair"], pair_a)
                self.assertEqual(second["true_pair"], pair_b)
                self.assertEqual(negative["true_pair"], ())
                self.assertEqual(negative["row"][0], ())

    def test_verifier_returns_only_one_confirmed_aa_pair(self):
        result = run_control()["full_two_frame_verification"]
        self.assertEqual(result["positive_returned_correct"], 24)
        self.assertEqual(result["positive_abstentions"], 0)
        self.assertEqual(result["positive_wrong_pair"], 0)
        self.assertEqual(result["negative_false_accepts"], 0)
        self.assertEqual(result["negative_abstentions"], 12)
        self.assertEqual(result["reads"], 36 * READ_BUDGET)

    def test_unchanged_121_exposes_false_second_half_confirmation(self):
        result = run_control()["unchanged_normalized_121"]
        self.assertEqual(result["positive_returned_correct"], 12)
        self.assertEqual(result["positive_wrong_pair"], 12)
        self.assertEqual(result["positive_abstentions"], 0)
        self.assertEqual(result["negative_false_accepts"], 12)
        self.assertEqual(result["negative_abstentions"], 0)
        self.assertEqual(result["reads"], 36 * 2)

    def test_report_does_not_use_empty_label_both_saved_as_abstention(self):
        report = run_control()
        self.assertTrue(report["interpretation"]["both_saved_on_empty_target_is_not_an_abstention_metric"])
        self.assertEqual(report["matrix"]["preview_triplets"], 12)
        self.assertTrue(report["matrix"]["all_triplet_full_edge_xy_sequences_equal"])


    def test_verifier_abstains_when_both_pairs_confirm_or_neither_does(self):
        entry = make_rows(*SHIFTS[0], 0)[0]
        frames = list(entry["row"][1])
        pair_a, pair_b = PLACEMENTS[0]
        # Turn the decoy's second half into A, creating two AA candidates.
        frames[pair_b[1]] = frames[pair_b[0]]
        previews = tuple(map(edge_xy, frames))
        selector = _verified_pair_policy(previews)
        read_indices = []

        def read(index):
            read_indices.append(index)
            return frames[index]

        self.assertEqual(selector(18, read), ())
        self.assertEqual(read_indices, [pair_a[0], pair_a[1], pair_b[0], pair_b[1]])


if __name__ == "__main__":
    unittest.main(verbosity=2)
