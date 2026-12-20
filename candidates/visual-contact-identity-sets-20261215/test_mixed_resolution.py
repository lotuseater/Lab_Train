import unittest
from mixed_resolution import preview, policy, observe, evaluate


class MixedResolutionTest(unittest.TestCase):
    def test_quantization(self):
        self.assertEqual(preview(frozenset((x, 0) for x in range(5)))[0], 1)

    def test_clipping_dedup(self):
        calls = []
        self.assertEqual(policy(((0,)*16,), calls.append), (0,))
        self.assertEqual(calls, [0])

    def test_disconnected(self):
        full = frozenset((x, 0) for x in range(8))
        empty = frozenset()
        self.assertTrue(observe((empty, full, empty, full))[3])
        self.assertFalse(observe((full, empty, empty, full))[3])

    def test_heldout(self):
        from schedule_holdout import rows, TEST_PAIRS, TEST_SHIFTS
        result = evaluate(rows(TEST_PAIRS, TEST_SHIFTS))
        for arm, expected, both, broken in [('clean', (800,640,1600,1600),1600,0), ('decoy',(800,640,960,1120),0,1600)]:
            r = result[arm]
            self.assertEqual(tuple(r[n] for n in ('preview','indices','fine','joint')), expected)
            self.assertEqual((r['total'],r['previews'],r['reads'],r['both'],r['disconnected']), (1600,28800,3200,both,broken))


if __name__ == '__main__':
    unittest.main()
