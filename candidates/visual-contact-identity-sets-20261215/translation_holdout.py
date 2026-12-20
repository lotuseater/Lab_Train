"""Frozen translation control for the one-byte/cell synthetic preview policies."""
from collections import Counter
import unittest

from frame_budget import evaluate_read
from generator import components
from tiny_xy import adapt_precise_policy, clips, packed_xy, presence_xy, precise_xy, xy_policy

SHIFTS = ((0, 0), (2, 0), (0, 2))
METHODS = (("base", packed_xy, xy_policy), ("presence", presence_xy, xy_policy),
           ("precise", precise_xy, adapt_precise_policy))


def translate(row, dx, dy):
    ticks, frames, target = row
    out = tuple(frozenset((x + dx, y + dy) for x, y in frame) for frame in frames)
    if any(not (0 <= x < 32 and 0 <= y < 32) for frame in out for x, y in frame):
        raise ValueError("translation requires clipping")
    return ticks, out, target


def crosses_cell(frames):
    return any(len({(x // 8, y // 8) for x, y in part}) > 1
               for frame in frames for part in components(frame))


def evaluate_policy(row, encode, policy):
    previews = tuple(map(encode, row[1]))
    if len(previews) != 18 or any(len(p) != 16 for p in previews):
        raise AssertionError("preview budget changed")
    result = evaluate_read([row], policy(previews), budget=2)
    if (result["read_count"], result["saved_count"]) != (2, 2):
        raise AssertionError("full-read budget changed")
    return bool(result["both_read"])


def report():
    counts, witnesses = Counter(), {}
    for transpose in (False, True):
        for n in range(1, 5):
            for i, row in enumerate(clips(n, transpose)):
                base = {name: evaluate_policy(row, encode, policy)
                        for name, encode, policy in METHODS}
                for shift in SHIFTS:
                    moved = translate(row, *shift)
                    split = crosses_cell(moved[1])
                    for name, encode, policy in METHODS:
                        got = evaluate_policy(moved, encode, policy)
                        counts[shift, split, name, base[name], got] += 1
                        if base[name] and not got:
                            witnesses.setdefault((shift, name), (transpose, n, i // 9, row[0], split))
    return counts, witnesses


class TranslationHoldoutTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.counts, cls.witnesses = report()

    def test_identity_recovers_original(self):
        for name, expected in (("base", 96), ("presence", 240), ("precise", 432)):
            self.assertEqual(self.counts[(0, 0), False, name, True, True], expected)
            self.assertEqual(self.counts[(0, 0), False, name, False, False], 432 - expected)
            self.assertEqual(sum(v for (s, _, nm, _, _), v in self.counts.items()
                                 if s == (0, 0) and nm == name), 432)

    def test_crossing_can_break_unchanged_selector(self):
        for shift in SHIFTS[1:]:
            self.assertEqual(sum(v for (s, _, nm, _, _), v in self.counts.items()
                                 if s == shift and nm == "precise"), 432)
            self.assertGreater(self.counts[shift, True, "precise", True, False], 0)
            self.assertFalse(self.counts[shift, False, "precise", True, False])
            self.assertTrue(self.witnesses[shift, "precise"][-1])
            self.assertGreater(self.counts[shift, False, "precise", True, True], 0)

    def test_labels_and_geometry_are_preserved(self):
        for transpose in (False, True):
            for n in range(1, 5):
                for row in clips(n, transpose):
                    for dx, dy in SHIFTS:
                        moved = translate(row, dx, dy)
                        self.assertEqual((row[0], row[2]), (moved[0], moved[2]))
                        self.assertEqual(translate(moved, -dx, -dy), row)
        with self.assertRaisesRegex(ValueError, "clipping"):
            translate(((0, 1), (frozenset({(31, 31)}),), (0, 1)), 2, 0)
