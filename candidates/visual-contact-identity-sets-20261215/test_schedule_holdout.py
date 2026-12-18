import unittest
from schedule_holdout import *


class ScheduleHoldoutTest(unittest.TestCase):
    def test_split(self):
        self.assertFalse(set(DESIGN_PAIRS) & set(TEST_PAIRS))
        self.assertFalse(set(DESIGN_SHIFTS) & set(TEST_SHIFTS))
        self.assertEqual(fit(), (3, 4, 5, 7, 8, 9, 11, 12))

    def test_budget_and_bounds(self):
        for panel, results in compare().items():
            total = 1200 if panel == 'design' else 1600
            for result in results.values():
                self.assertEqual(result['total'], total)
                self.assertEqual(result['read_count'], 8*total)
                self.assertEqual(result['saved_count'], 8*total)
                self.assertEqual(result['read_indices_ceiling'], 2*total//5)
                self.assertEqual(result['saved_indices_ceiling'], 2*total//5)
                self.assertEqual(result['read_pixels_ceiling'], result['saved_pixels_ceiling'])
                self.assertGreaterEqual(result['read_pixels_ceiling'], result['read_indices_ceiling'])
