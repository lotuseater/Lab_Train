import unittest
from frame_budget import evaluate, fixed, original, heldout, UNIFORM, FULL, ORACLE_TIMING


class FrameBudgetTest(unittest.TestCase):
    def test_original(self):
        rows = list(original())
        self.assertEqual(evaluate(rows, fixed(UNIFORM)), dict(total=800, both=0, ceiling=480))
        self.assertEqual(evaluate(rows, fixed(FULL), 18), dict(total=800, both=800, ceiling=800))
        self.assertEqual(evaluate(rows, fixed(ORACLE_TIMING)), dict(total=800, both=800, ceiling=800))

    def test_heldout(self):
        rows = list(heldout())
        self.assertEqual(len(rows), 200)
        for a, b in zip(rows[::2], rows[1::2]):
            self.assertNotEqual(a[0], b[0])
            self.assertEqual(a[2], b[2])
            self.assertEqual([len(f) for f in a[1]], [27]*18)
            self.assertEqual([len(f) for f in b[1]], [27]*18)
        self.assertEqual(evaluate(rows, fixed(FULL), 18)['ceiling'], len(rows))
        self.assertLess(evaluate(rows, fixed(ORACLE_TIMING))['both'], len(rows))

    def test_indices_and_exact_sets(self):
        frames = (frozenset(),)*2
        rows = [((0,1), frames, ('bounce',)), ((0,1), frames, ('bounce','pass'))]
        self.assertEqual(evaluate(rows, fixed((0,)), 1)['ceiling'], 1)
        with self.assertRaises(ValueError):
            evaluate(rows, fixed((0,0)), 2)
