"""Symmetric byte-budget synthetic control; not model accuracy."""
import unittest

from frame_budget import evaluate_read, fixed_read
from grid_collision import clips, packed_x, packed_policy
from mixed_resolution import preview


def packed_xy(frame):
    counts, xs, ys = [0]*16, [0]*16, [0]*16
    for x, y in frame:
        cell = (y//8)*4 + x//8
        counts[cell] += 1
        xs[cell] += x % 8
        ys[cell] += y % 8
    return bytes((min(15, n//4) << 4) | ((sx//(2*n)) << 2) | (sy//(2*n))
                 if n else 0 for n, sx, sy in zip(counts, xs, ys))


def xy_policy(previews):
    candidates = []
    for t, encoded in enumerate(previews):
        centers = tuple(b & 15 for b in encoded if b >> 4)
        if len(centers) == 2 and centers[0] == centers[1]:
            candidates.append(t)
    return fixed_read(tuple(candidates) if len(candidates) == 2 else (0, 1))


def report():
    result = {}
    for transpose in (False, True):
        for name, encoder, policy in (("fixed", preview, lambda p: fixed_read((0, 1))),
                                      ("X", packed_x, packed_policy),
                                      ("XY", packed_xy, xy_policy)):
            both = reads = 0
            for row in clips(transpose):
                select = policy(tuple(map(encoder, row[1])))
                stats = evaluate_read([row], select, budget=2)
                both += stats['both_read']
                reads += stats['read_count']
            result[transpose, name] = (both, reads)
    return result


class XYTests(unittest.TestCase):
    def test_paired_coverage(self):
        self.assertEqual(report(), {(False, 'fixed'): (1,18), (False, 'X'): (9,18),
                                    (False, 'XY'): (9,18), (True, 'fixed'): (1,18),
                                    (True, 'X'): (1,18), (True, 'XY'): (9,18)})

    def test_byte_budget_and_transpose(self):
        for _, frames, _ in clips():
            for f in frames:
                a = packed_xy(f)
                b = packed_xy(frozenset((y,x) for x,y in f))
                self.assertEqual(len(a), 16)
                self.assertEqual(tuple(v >> 4 for v in a), preview(f))
                for i,v in enumerate(a):
                    self.assertEqual(b[(i%4)*4+i//4], (v & 240) | ((v & 3)<<2) | ((v>>2)&3))
        self.assertEqual(18*16+2*1024, 2336)

    def test_full_cell_saturates(self):
        f = frozenset((x,y) for x in range(8) for y in range(8))
        self.assertEqual(packed_xy(f)[0], 0xF5)
        self.assertEqual(packed_xy(f)[1:], bytes(15))

    def test_equal_moments_negative(self):
        a = frozenset(((1,1),(1,3),(3,1),(3,3)))
        b = frozenset(((0,2),(2,0),(2,4),(4,2)))
        self.assertNotEqual(a,b)
        self.assertEqual((len(a),sum(x for x,y in a),sum(y for x,y in a)),
                         (len(b),sum(x for x,y in b),sum(y for x,y in b)))
        self.assertEqual(packed_xy(a), packed_xy(b))
        self.assertEqual(preview(a), preview(b))


if __name__ == '__main__':
    print(report())
