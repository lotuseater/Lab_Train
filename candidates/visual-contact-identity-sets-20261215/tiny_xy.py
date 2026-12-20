"""Tiny-component preview tradeoff; synthetic frame coverage, not model accuracy."""
import unittest

from frame_budget import evaluate_read
from xy_collision import packed_xy, xy_policy


def summarize(frame):
    cells = [[0, 0, 0] for _ in range(16)]
    for x, y in frame:
        cell = cells[(y // 8) * 4 + x // 8]
        cell[0] += 1
        cell[1] += x % 8
        cell[2] += y % 8
    return cells


def presence_xy(frame):
    return bytes((max(1, min(15, n // 4)) << 4) | (sx // (2*n) << 2) | (sy // (2*n))
                 if n else 0 for n, sx, sy in summarize(frame))


def precise_xy(frame):
    return bytes(((1 if n < 4 else 2 if n < 16 else 3) << 6) | (sx // n << 3) | (sy // n)
                 if n else 0 for n, sx, sy in summarize(frame))


def adapt_precise_policy(previews):
    # Reuse the old selector: preserve equality of all six coordinate bits
    # by mapping the two centers per frame down to an equality indicator.
    projected = []
    for frame in previews:
        centers = [cell & 63 for cell in frame if cell >> 6]
        projected.append((16, 16) if len(centers) == 2 and centers[0] == centers[1] else ())
    return xy_policy(projected)


def clips(n, transpose):
    shape = ((0, 0), (0, 1), (1, 0), (1, 1))[:n]
    for offset in range(6):
        for window in range(9):
            ticks = (2 * window, 2 * window + 1)
            frames = []
            for t in range(18):
                shift = int(t not in ticks)
                points = [(x + offset, y + 1) for x, y in shape]
                points += [(x + offset + shift, y + 17) for x, y in shape]
                frames.append(frozenset((y, x) for x, y in points) if transpose else frozenset(points))
            yield ticks, tuple(frames), ticks


def report():
    results = {}
    for transpose in (False, True):
        for n in range(1, 5):
            for name, encode, policy in (("base", packed_xy, xy_policy),
                                         ("presence", presence_xy, xy_policy),
                                         ("precise", precise_xy, adapt_precise_policy)):
                both = reads = total = 0
                for row in clips(n, transpose):
                    previews = tuple(map(encode, row[1]))
                    if len(previews) != 18 or any(len(p) != 16 for p in previews):
                        raise AssertionError("preview budget changed")
                    stats = evaluate_read([row], policy(previews), budget=2)
                    if stats["read_count"] != 2 or stats["saved_count"] != 2:
                        raise AssertionError("full-read budget changed")
                    both += stats["both_read"]
                    reads += stats["read_count"]
                    total += stats["total"]
                results[transpose, n, name] = (both, reads, total)
    return results


class TinyXYTests(unittest.TestCase):
    def test_coverage_and_read_budget(self):
        r = report()
        for orientation in (False, True):
            for n in range(1, 5):
                self.assertEqual(r[orientation, n, "base"], (6 if n < 4 else 30, 108, 54))
                self.assertEqual(r[orientation, n, "presence"], (30, 108, 54))
                self.assertEqual(r[orientation, n, "precise"], (54, 108, 54))
        self.assertEqual(18 * 16 + 2 * 1024, 2336)

    def test_same_center_different_area(self):
        a = frozenset((x, y) for x in (3, 4) for y in (3, 4))
        b = a | frozenset((x, y) for x in (2, 5) for y in range(2, 6))
        self.assertEqual((len(a), len(b)), (4, 12))
        self.assertNotEqual(packed_xy(a), packed_xy(b))
        self.assertNotEqual(presence_xy(a), presence_xy(b))
        self.assertEqual(precise_xy(a), precise_xy(b))

    def test_same_area_and_centroid_different_shape(self):
        a = frozenset(((1, 1), (1, 3), (3, 1), (3, 3)))
        b = frozenset(((0, 2), (2, 0), (2, 4), (4, 2)))
        self.assertNotEqual(a, b)
        for encode in (packed_xy, presence_xy, precise_xy):
            self.assertEqual(encode(a), encode(b))

    def test_precise_presence_codes(self):
        for n, expected in ((0, 0), (1, 1), (3, 1), (4, 2), (15, 2), (16, 3), (64, 3)):
            f = frozenset((i % 8, i // 8) for i in range(n))
            self.assertEqual(precise_xy(f)[0] >> 6, expected)
            self.assertEqual(precise_xy(f)[1:], bytes(15))
