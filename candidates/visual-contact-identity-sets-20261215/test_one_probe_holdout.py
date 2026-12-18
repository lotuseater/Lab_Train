import unittest
from frame_budget import evaluate_read, FrameBudgetExceeded
from schedule_holdout import compare
from one_probe_holdout import OneProbe, FALLBACK, TABLE, probe_key, compare_probe


class OneProbeTest(unittest.TestCase):
    def test_empty_and_unknown(self):
        for frame in (frozenset(), frozenset({(0,0)})):
            policy = OneProbe()
            calls = []
            def read(i):
                calls.append(i)
                return frame
            self.assertEqual(policy(18, read), FALLBACK)
            self.assertEqual(calls, [1,3,4,5,7,8,9,11])
            self.assertEqual(policy.fallback_count, 1)

    def test_frozen_table(self):
        for key, expected in TABLE.items():
            width = key - 200
            frame = frozenset([(0,0), (width,2)] +
                              [(i,1) for i in range(24)])
            self.assertEqual(probe_key(frame), key)
            calls = []
            def read(i):
                calls.append(i)
                return frame
            policy = OneProbe()
            self.assertEqual(policy(18, read), expected)
            self.assertEqual(calls, [1] + [i for i in expected if i != 1])
            self.assertEqual(policy.fallback_count, 0)

    def test_cache_does_not_hide_ninth_unique_read(self):
        data = [((1,2), (frozenset(),)*18, ("bounce",))]
        def select(length, read):
            saved = OneProbe()(length, read)
            read(1)
            read(1)
            read(0)
            return saved
        with self.assertRaises(FrameBudgetExceeded):
            evaluate_read(data, select)

    def test_regression(self):
        results = compare_probe()
        for name, total, ceiling in (("design",1200,1200), ("heldout",1600,1060)):
            row = results[name]
            self.assertEqual(row["total"], total)
            self.assertEqual(row["read_count"], 8*total)
            self.assertEqual(row["saved_count"], 8*total)
            self.assertEqual(row["read_pixels_ceiling"], ceiling)
            self.assertEqual(row["saved_pixels_ceiling"], ceiling)
        held = results["heldout"]
        self.assertEqual(held["read_indices_ceiling"], 640)
        self.assertEqual(held["saved_indices_ceiling"], 640)
        self.assertEqual(held["both_read"], 240)
        self.assertEqual(held["both_saved"], 240)
        self.assertEqual(held["fallback_count"], 40)
        fixed = compare()["heldout"]
        self.assertEqual([fixed[k]["saved_pixels_ceiling"] for k in
                          ("uniform","oracle_timing","fitted")], [900,1160,1120])


if __name__ == "__main__":
    unittest.main()
