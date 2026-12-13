import itertools
import unittest
from collections import Counter, defaultdict
from unittest.mock import patch

import numpy as np

import pixels as p
import sensor as s


class TimingTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = p.load()

    def test_train_invariants(self):
        clips = set()
        flags = Counter()
        keys = defaultdict(set)
        for row in self.rows:
            flags[row["tiny"], row["clipped"]] += 1
            images = p.bank(row)
            self.assertEqual(images.shape, (3, 24, 24, 3))
            self.assertEqual(len(set(f.tobytes() for f in images)), 3)
            self.assertEqual(np.sum(images[1] != images[0]), np.sum(images[2] != images[0]))
            for j, f in enumerate(images[1:], 1):
                keys[s.key(s.crop(f))].add(j == row["disk_index"])
            (a, ta), (b, tb) = p.examples(row)
            self.assertEqual(a.shape, (24, 24, 24, 3))
            self.assertEqual(Counter(f.tobytes() for f in a), Counter(f.tobytes() for f in b))
            self.assertTrue(np.array_equal((a != images[0]).sum((1, 2, 3)),
                                           (b != images[0]).sum((1, 2, 3))))
            self.assertEqual(ta[::2], tb[::-2])
            self.assertTrue(all(i != j for i, j in zip(ta, tb)))
            for clip, target in [(a, ta), (b, tb)]:
                clips.add(p.digest(clip.tobytes()))
                active = (clip == images[row["disk_index"]]).all((1, 2, 3))
                runs = [(v, len(list(g))) for v, g in itertools.groupby(active)]
                lo = next(i for i, (v, _) in enumerate(runs) if v)
                self.assertEqual(sum(v for v, _ in runs), 2)
                self.assertEqual(tuple(l for _, l in runs[lo:lo+3]), target)
        self.assertEqual(len(clips), 256)
        self.assertEqual(sorted(flags.values()), [32]*4)
        self.assertEqual(len(keys), 232)
        self.assertTrue(all(len(v) == 1 for v in keys.values()))

    def test_reject(self):
        with self.assertRaisesRegex(ValueError, "unidentifiable"):
            p.scene(57)
        with self.assertRaises(ValueError):
            p.decode("AA==")
        with patch.object(p.Path, "read_bytes", return_value=b"corrupt"):
            with self.assertRaises(ValueError):
                p.load()

    def test_all_short_streams(self):
        for bits in itertools.product([False, True], repeat=9):
            spans = [len(list(g)) for _, g in itertools.groupby(bits)]
            start = int(not bits[0])
            gold = spans[start:len(spans)-int(not bits[-1])]
            self.assertEqual(p.timing(bits), tuple(gold) if len(gold) == 3 else None)

    def test_lattice(self):
        for shape, n in [([[1]], 0), ([[1, 0, 1]], 1), ([[1], [0], [1]], 1),
                         ([[1, 1], [0, 1]], 0), ([[1, 1, 1], [1, 0, 1], [1, 1, 1]], 1)]:
            self.assertEqual(s.missing(np.array(shape, bool)), n)
        for row in self.rows:
            self.assertEqual(s.missing(s.crop(p.bank(row)[row["disk_index"]])), 0)

    def test_new_targets_and_ties(self):
        identical = 0
        for case in s.CASES:
            for i in range(48):
                images, orders = s.fresh(s.FOLLOWUP[0], i, case)
                for order, target in orders:
                    self.assertEqual(p.timing(order == 1), target)
                if np.array_equal(images[1], images[2]):
                    identical += 1
                    for method in ["relative", "rank_inertia", "rank_hull"]:
                        self.assertEqual(s.evaluate(images, orders, method, None)[:2], (False, True))
        self.assertGreater(identical, 0)

    def test_permutation(self):
        grid = s.fit(self.rows, s.sample)
        for case in s.CASES:
            for i in range(12):
                images, orders = s.fresh(111, i, case)
                for method in ["relative", "rank_grid", "rank_hull", "rank_inertia"]:
                    original = s.evaluate(images, orders, method, grid)[:2]
                    for perm in itertools.permutations(range(3)):
                        new = [(np.argsort(perm)[order], gold) for order, gold in orders]
                        self.assertEqual(s.evaluate(images[list(perm)], new, method, grid)[:2], original)


if __name__ == "__main__":
    unittest.main()
