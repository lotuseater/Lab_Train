"""Paired area-invariant horizontal approach diagnostic, not physical contact.

No padding, copied frames, training, or model accuracy claims.
Run: python -m unittest -v area_invariant_approach
     python area_invariant_approach.py
"""
import unittest
from mixed_resolution import preview, policy, observe
from frame_budget import evaluate_read, fixed_read

UNIFORM = (0, 17)  # frozen endpoint-spaced two-read schedule


def block(x, y):
    return frozenset((x+dx, y+dy) for dx in range(2) for dy in range(2))


def scene(start, upper, lower, direction):
    frames = []
    for t in range(18):
        distance = min(7, max(start-t, t-start-1, 0))
        x = 14 + direction * 2 * distance
        frames.append(block(14, upper) | block(x, lower))
    return (start, start+1), tuple(frames)


def pair():
    return (scene(4, 4, 20, 1), scene(12, 8, 26, -1))


def report():
    result = {}
    for name in ('area', 'uniform', 'oracle'):
        both = reads = previews = 0
        for ticks, frames in pair():
            p = tuple(map(preview, frames))
            if name == 'area':
                select = lambda length, read: policy(p, read)
            else:
                select = fixed_read(UNIFORM if name == 'uniform' else ticks)
            # Target is evaluator-only. Oracle is explicitly privileged.
            stats = evaluate_read([(ticks, frames, ticks)], select, budget=2)
            both += stats['both_read']
            reads += stats['read_count']
            previews += len(p)
        result[name] = dict(clips=2, both=both, previews=previews,
                            full_reads=reads, spatial_samples=16*previews+1024*reads)
    return result


class AreaInvariantTests(unittest.TestCase):
    def test_equal_area_and_disjoint_targets(self):
        (a, fa), (b, fb) = pair()
        self.assertFalse(set(a) & set(b))
        self.assertEqual(tuple(map(len, fa)), (8,)*18)
        self.assertEqual(tuple(map(len, fa)), tuple(map(len, fb)))
        self.assertEqual(tuple(sum(preview(f)) for f in fa), (2,)*18)
        self.assertEqual(tuple(sum(preview(f)) for f in fa),
                         tuple(sum(preview(f)) for f in fb))
        self.assertNotEqual(tuple(map(preview, fa)), tuple(map(preview, fb)))

    def test_geometry_ground_truth(self):
        for ticks, frames in pair():
            found = []
            for i, frame in enumerate(frames):
                self.assertEqual(len(frame), 8)
                self.assertTrue(all(0 <= x < 32 and 0 <= y < 32 for x,y in frame))
                ys = sorted({y for x,y in frame})
                top = {x for x,y in frame if y == ys[0]}
                bottom = {x for x,y in frame if y == ys[-1]}
                if top == bottom:
                    found.append(i)
            self.assertEqual(tuple(found), ticks)

    def test_area_policy_collision(self):
        observations = [observe(frames) for _, frames in pair()]
        self.assertEqual(observations[0][1], observations[1][1])
        self.assertEqual(observations[0][1], UNIFORM)

    def test_budget_and_coverage(self):
        result = report()
        for row in result.values():
            self.assertEqual(row['previews'], 36)
            self.assertEqual(row['full_reads'], 4)
            self.assertEqual(row['spatial_samples'], 4672)
        self.assertEqual([result[n]['both'] for n in ('area','uniform','oracle')],
                         [0, 0, 2])


if __name__ == '__main__':
    print(report())
