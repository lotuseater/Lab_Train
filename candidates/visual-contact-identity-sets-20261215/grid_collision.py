"""Complete coarse-preview alias and one-byte centroid control.

Synthetic squares only; coverage of both requested frames is not model accuracy.
Run: python -m unittest -v grid_collision
"""
import unittest

from area_invariant_approach import block
from frame_budget import evaluate_read, fixed_read
from generator import FRAMES
from mixed_resolution import preview


def clips(transpose=False):
    for start in range(0, FRAMES, 2):
        ticks = (start, start + 1)
        frames = tuple(block(14, 4) | block(14 if i in ticks else 12, 20)
                       for i in range(FRAMES))
        if transpose:
            frames = tuple(frozenset((y, x) for x, y in f) for f in frames)
        yield ticks, frames, ticks


def packed_x(frame):
    counts, x_clocks = [0] * 16, [0] * 16
    for x, y in frame:
        cell = (y // 8) * 4 + x // 8
        counts[cell] += 1
        x_clocks[cell] += x % 8
    return bytes(8 * (n // 4) + sx // n if n else 0
                 for n, sx in zip(counts, x_clocks))


def packed_policy(previews):
    # Read only if the two occupied coarse cells have equal local X.
    candidates = []
    for t, encoded in enumerate(previews):
        centers = tuple(byte % 8 for byte in encoded if byte // 8)
        if len(centers) == 2 and centers[0] == centers[1]:
            candidates.append(t)
    return fixed_read(tuple(candidates) if len(candidates) == 2 else (0, 1))


def coverage(transpose=False, adaptive=False):
    stats = []
    for row in clips(transpose):
        select = (packed_policy(tuple(map(packed_x, row[1]))) if adaptive
                  else fixed_read((0, 1)))
        stats.append(evaluate_read([row], select, budget=2))
    return sum(r['both_read'] for r in stats), sum(r['read_count'] for r in stats)


class GridCollisionTests(unittest.TestCase):
    def test_complete_alias_and_upper_bound(self):
        rows = list(clips())
        grids = [preview(frame) for _, frames, _ in rows for frame in frames]
        self.assertEqual(len(grids), 162)
        self.assertEqual(len(set(grids)), 1)
        for first in range(FRAMES):
            observations = {frames[first] for _, frames, _ in rows}
            self.assertEqual(len(observations), 2)
            # At most one target contains the common first index. No adaptive
            # second choice can fill both target slots of any other clip.
            self.assertEqual(sum(first in target for _, _, target in rows), 1)
        self.assertEqual(coverage(), (1, 18))

    def test_packed_positive_and_transposed_negative(self):
        self.assertEqual(coverage(adaptive=True), (9, 18))
        transposed = [packed_x(f) for _, frames, _ in clips(True) for f in frames]
        self.assertEqual(len(set(transposed)), 1)
        self.assertEqual(coverage(transpose=True, adaptive=True), (1, 18))

    def test_byte_budget(self):
        for _, frames, _ in clips():
            for frame in frames:
                encoded = packed_x(frame)
                self.assertEqual(tuple(b // 8 for b in encoded), preview(frame))
                self.assertEqual(len(encoded), 16)
        self.assertEqual(FRAMES * 16 + 2 * 1024, 2336)
        self.assertEqual(FRAMES * 16 * 5 // 8 + 2 * 1024, 2228)
