import unittest

from edge_xy_control import edge_xy
from false_second_half_confirmation_control import VARIANTS, make_rows
from single_cell_budget_control import PLACEMENTS
from spatial_shift_control import SHIFTS
from mirror_read_order_control import (
    _mirror_frames, _ordered_verifier, make_mirrored_rows, run_control,
)


class MirrorReadOrderControlTests(unittest.TestCase):
    def test_mirror_swaps_full_preview_bytes_only_within_pairs(self):
        for dx, dy in SHIFTS:
            for placement in (0, 1):
                pair_a, pair_b = PLACEMENTS[placement]
                for item in make_rows(dx, dy, placement):
                    frames = item["row"][1]
                    mirrored = _mirror_frames(frames, placement)
                    before = tuple(map(edge_xy, frames))
                    after = tuple(map(edge_xy, mirrored))
                    expected = list(before)
                    for first, second in (pair_a, pair_b):
                        expected[first], expected[second] = expected[second], expected[first]
                    self.assertEqual(after, tuple(expected))
                    changed = {i for i, (a, b) in enumerate(zip(before, after)) if a != b}
                    self.assertTrue(changed.issubset(set(pair_a + pair_b)))

    def test_mirror_preserves_indices_and_answers_and_reverses_each_pair(self):
        for dx, dy in SHIFTS:
            for placement in (0, 1):
                for item in make_rows(dx, dy, placement):
                    target, frames, ticks = item["row"]
                    mirrored = _mirror_frames(frames, placement)
                    self.assertEqual(target, item["row"][0])
                    self.assertEqual(ticks, item["row"][2])
                    pair_a, pair_b = PLACEMENTS[placement]
                    for first, second in (pair_a, pair_b):
                        self.assertEqual(mirrored[first], frames[second])
                        self.assertEqual(mirrored[second], frames[first])

    def test_complete_edge_xy_previews_are_label_blind_after_mirror(self):
        cohort = make_mirrored_rows()
        for offset in range(0, len(cohort), len(VARIANTS)):
            triplet = cohort[offset:offset + len(VARIANTS)]
            previews = [tuple(map(edge_xy, row["row"][1])) for row in triplet]
            self.assertEqual(previews[0], previews[1])
            self.assertEqual(previews[1], previews[2])

    def test_all_36_original_mirror_full_preview_sequences_match_byte_for_byte(self):
        original = []
        for dx, dy in SHIFTS:
            for placement in (0, 1):
                for item in make_rows(dx, dy, placement):
                    original.append(tuple(map(edge_xy, item["row"][1])))
        mirrored = [
            tuple(map(edge_xy, item["row"][1])) for item in make_mirrored_rows()
        ]
        self.assertEqual(len(original), 36)
        self.assertEqual(len(mirrored), 36)
        self.assertEqual(original, mirrored)

    def test_expected_read_counts_and_exactly_one_aa_for_all_policies(self):
        report = run_control()
        expected = {
            "original_AB": {
                "four_read": 144, "early_index_first": 144, "late_index_first": 96,
            },
            "mirrored_BA": {
                "four_read": 144, "early_index_first": 96, "late_index_first": 144,
            },
        }
        for cohort_name, methods in expected.items():
            for method, reads in methods.items():
                result = report["cohorts"][cohort_name][method]
                self.assertEqual(result["clips"], 36)
                self.assertEqual(result["reads"], reads)
                self.assertEqual(result["positive_correct"], 24)
                self.assertEqual(result["positive_abstentions"], 0)
                self.assertEqual(result["positive_wrong_pair"], 0)
                self.assertEqual(result["negative_false_accepts"], 0)
                self.assertEqual(result["negative_abstentions"], 12)
        self.assertEqual(report["balanced_reads"], {
            "four_read": 288, "early_index_first": 240, "late_index_first": 240,
        })
        self.assertEqual(report["per_cohort"], {
            "cohorts": 1, "positive_clips": 24, "negative_clips": 12,
            "total_clips": 36,
        })
        self.assertEqual(report["balanced_scope"], {
            "cohorts": 2, "positive_clips": 48, "negative_clips": 24,
            "total_clips": 72, "original_mirror_full_preview_pairs": 36,
        })

    def test_both_aa_pairs_confirmed_means_abstain(self):
        entry = make_rows(*SHIFTS[0], 0)[0]
        frames = list(entry["row"][1])
        pair_a, pair_b = PLACEMENTS[0]
        frames[pair_b[1]] = frames[pair_b[0]]
        previews = tuple(map(edge_xy, frames))
        for first_position in (0, 1):
            selector = _ordered_verifier(previews, first_position)
            reads = []

            def read(index):
                reads.append(index)
                return frames[index]

            self.assertEqual(selector(18, read), ())
            self.assertEqual(len(reads), 4)


if __name__ == "__main__":
    unittest.main(verbosity=2)
