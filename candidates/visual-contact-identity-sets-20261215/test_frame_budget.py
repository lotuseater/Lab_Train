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


class ReadBudgetTest(unittest.TestCase):
    def test_fixed_regression(self):
        from frame_budget import evaluate_read, fixed_read
        for rows in (list(original()), list(heldout())):
            for indices in (UNIFORM, ORACLE_TIMING, FULL):
                old = evaluate(rows, fixed(indices), len(indices))
                new = evaluate_read(rows, fixed_read(indices), len(indices))
                self.assertEqual(new['saved_pixels_ceiling'], old['ceiling'])
                self.assertEqual(new['read_pixels_ceiling'], old['ceiling'])
                self.assertEqual(new['both_saved'], old['both'])
                self.assertEqual(new['read_count'], len(rows)*len(indices))
                self.assertEqual(new['saved_count'], new['read_count'])
        for indices, expected in ((UNIFORM, 480), (ORACLE_TIMING, 800), (FULL, 800)):
            self.assertEqual(evaluate_read(original(), fixed_read(indices),
                                           len(indices))['saved_pixels_ceiling'], expected)

    def test_hidden_third_frame(self):
        from frame_budget import evaluate_read, FrameBudgetExceeded
        blank = frozenset()
        marker = frozenset({(1, 1)})
        rows = [((0, 2), (blank, blank, hidden), (label,))
                for hidden, label in ((blank, 'bounce'), (marker, 'pass'))]
        self.assertEqual(evaluate(rows, lambda frames: (int(bool(frames[2])),), 1)
                         ['ceiling'], 2)

        def select(length, read):
            self.assertEqual(length, 3)
            first = read(0)
            self.assertIs(read(0), first)
            for index in (1, 2):
                with self.assertRaises(FrameBudgetExceeded):
                    read(index)
            return (0,)

        result = evaluate_read(rows, select, 1)
        self.assertEqual(result['read_count'], 2)
        self.assertEqual(result['saved_count'], 2)
        for name in ('read_indices', 'read_pixels', 'saved_indices', 'saved_pixels'):
            self.assertEqual(result[name + '_ceiling'], 1)
        with self.assertRaises(ValueError):
            evaluate_read(rows, lambda length, read: (2,), 1)

    def test_read_not_saved(self):
        from frame_budget import evaluate_read
        rows = [((0, 1), (frozenset(), frozenset({(1, 1)})), ('pass',))]
        def select(length, read):
            read(0)
            read(1)
            return (1,)
        result = evaluate_read(rows, select, 2)
        self.assertEqual((result['read_count'], result['saved_count']), (2, 1))
        self.assertEqual((result['both_read'], result['both_saved']), (1, 0))
