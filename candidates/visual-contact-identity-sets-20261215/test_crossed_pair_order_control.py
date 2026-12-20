import unittest

from edge_xy_control import edge_xy
from false_second_half_confirmation_control import _classify, make_rows
from single_cell_budget_control import PLACEMENTS
from spatial_shift_control import SHIFTS
from crossed_pair_order_control import (
    POLICIES, _policy, make_crossed_negative_rows, make_new_negative_matrix,
    run_control,
)


class CrossedPairOrderControlTests(unittest.TestCase):
    def test_matrix_has_24_negatives_two_orders_six_shifts_two_placements(self):
        rows = make_new_negative_matrix()
        self.assertEqual(len(SHIFTS), 6)
        self.assertEqual(len(rows), 24)
        self.assertEqual({row["variant"] for row in rows}, {"AB_BA", "BA_AB"})
        self.assertTrue(all(not row["true_pair"] and not row["row"][0] for row in rows))

    def test_both_cross_directions_have_identical_full_preview_bytes(self):
        for dx, dy in SHIFTS:
            for placement in (0, 1):
                ab_ba, ba_ab = make_crossed_negative_rows(dx, dy, placement)
                self.assertEqual(
                    tuple(map(edge_xy, ab_ba["row"][1])),
                    tuple(map(edge_xy, ba_ab["row"][1])),
                )

    def test_each_pair_has_one_a_and_one_b_in_both_cross_directions(self):
        for dx, dy in SHIFTS:
            for placement in (0, 1):
                pair_a, pair_b = PLACEMENTS[placement]
                for row in make_crossed_negative_rows(dx, dy, placement):
                    frames = row["row"][1]
                    for pair in (pair_a, pair_b):
                        self.assertEqual({_classify(frames[i]) for i in pair}, {"A", "B"})

    def test_preview_counters_distinguish_pairs_from_clips_and_match_all_prior_variants(self):
        report = run_control()
        self.assertEqual(report["preview_equal_pairs"], 12)
        self.assertEqual(report["crossed_clips_matching_prior_previews"], 24)
        self.assertNotEqual(report["preview_equal_pairs"],
                            report["crossed_clips_matching_prior_previews"])

    def test_fixed_and_adaptive_policies_abstain_and_read_exact_budget(self):
        report = run_control()
        expected_new = {"fixed_early": 72, "fixed_late": 72,
                        "adaptive_reuse": 84, "full": 96}
        expected_all = {"fixed_early": 312, "fixed_late": 312,
                        "adaptive_reuse": 312, "full": 384}
        for name in POLICIES:
            self.assertEqual(report["new_24"][name]["clips"], 24)
            self.assertEqual(report["new_24"][name]["reads"], expected_new[name])
            self.assertEqual(report["new_24"][name]["negative_abstentions"], 24)
            self.assertEqual(report["new_24"][name]["negative_false_accepts"], 0)
            self.assertEqual(report["all_96"][name]["clips"], 96)
            self.assertEqual(report["all_96"][name]["reads"], expected_all[name])
            self.assertEqual(report["all_96"][name]["positive_correct"], 48)
            self.assertEqual(report["all_96"][name]["positive_abstentions"], 0)
            self.assertEqual(report["all_96"][name]["positive_wrong_pair"], 0)
            self.assertEqual(report["all_96"][name]["negative_abstentions"], 48)
            self.assertEqual(report["all_96"][name]["negative_false_accepts"], 0)

    def test_all_policies_abstain_when_two_pairs_confirm_aa(self):
        entry = make_rows(*SHIFTS[0], 0)[0]
        frames = list(entry["row"][1])
        pair_a, pair_b = PLACEMENTS[0]
        frames[pair_b[1]] = frames[pair_b[0]]
        previews = tuple(map(edge_xy, frames))
        for name in POLICIES:
            selector = _policy(name, previews)

            def read(index):
                return frames[index]

            self.assertEqual(selector(18, read), ())

    def test_policy_receives_only_preview_and_read_callback(self):
        row = make_crossed_negative_rows(*SHIFTS[0], 0)[0]
        previews = tuple(map(edge_xy, row["row"][1]))
        selector = _policy("adaptive_reuse", previews)
        reads = []

        def read(index):
            reads.append(index)
            return row["row"][1][index]

        self.assertEqual(selector(18, read), ())
        self.assertIn(len(reads), (3, 4))


if __name__ == "__main__":
    unittest.main(verbosity=2)
