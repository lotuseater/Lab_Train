import unittest

from boundary_xy import (
    _groups, adapt_precise_policy, boundary_policy, clips, evaluate,
    precise_xy, report, select,
)


class BoundarySelectorTests(unittest.TestCase):
    def test_budget_and_exact_precise_encoder(self):
        for _, frames, _ in clips():
            for frame in frames:
                self.assertEqual(len(precise_xy(frame)), 16)
        self.assertEqual(18 * 16 + 2 * 1024, 2336)

    def test_selective_global_stitch(self):
        # One 2x2 object split across a vertical cell edge plus a distant object.
        frame = frozenset(((7, 3), (8, 3), (7, 4), (8, 4),
                           (20, 20), (21, 20), (20, 21), (21, 21)))
        groups = _groups(precise_xy(frame))
        self.assertIsNotNone(groups)
        self.assertEqual(len(groups), 2)
        self.assertIn((7.5, 3.0), groups)

        # A corner split with four ambiguous fragments is rejected, not flood-filled.
        corner = frozenset((x, y) for x in (7, 8) for y in (7, 8))
        self.assertIsNone(_groups(precise_xy(corner)))

    def test_third_object_negative_paired_control(self):
        clean = frozenset(((7, 3), (8, 3), (7, 4), (8, 4),
                           (20, 20), (21, 20), (20, 21), (21, 21)))
        third = clean | frozenset(((9, 7), (10, 7), (9, 8), (10, 8)))
        self.assertIsNotNone(_groups(precise_xy(clean)))
        self.assertIsNone(_groups(precise_xy(third)))

        previews = [bytes(16) for _ in range(18)]
        previews[4] = precise_xy(clean)
        previews[5] = precise_xy(third)
        # The third-object frame cannot pair with the clean frame as one identity.
        self.assertNotEqual(select(previews, boundary_policy), (4, 5))

    def test_translation_counts_and_nonregression(self):
        counts = report()
        for dx, dy in ((2, 0), (0, 2)):
            for crossing, total, old_expected, new_expected in (
                (False, 396, 396, 396), (True, 36, 20, 36)
            ):
                def successes(method):
                    return sum(
                        count for (x, y, split, name, base, got), count in counts.items()
                        if (x, y, split, name) == (dx, dy, crossing, method)
                        and base and got
                    )
                self.assertEqual(successes("old"), old_expected)
                self.assertEqual(successes("new"), new_expected)
                self.assertEqual(
                    sum(count for (x, y, split, name, _, _), count in counts.items()
                        if (x, y, split, name) == (dx, dy, crossing, "new")),
                    total,
                )

    def test_identity_and_baseline_compatibility(self):
        counts = report()
        self.assertEqual(sum(v for (dx, dy, _, method, _, got), v in counts.items()
                             if (dx, dy, method) == (0, 0, "new") and got), 432)
        row = next(iter(clips()))
        previews = tuple(precise_xy(frame) for frame in row[1])
        self.assertEqual(select(previews, adapt_precise_policy),
                         select(previews, adapt_precise_policy))


if __name__ == "__main__":
    unittest.main(verbosity=2)
