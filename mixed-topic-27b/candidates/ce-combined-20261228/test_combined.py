import unittest

from build import exposure


class CombinedTests(unittest.TestCase):
    def test_group_not_row_probability(self):
        groups = {
            "one": [{"source": "base", "language": "en", "supervised_tokens": 9}] * 3,
            "two": [{"source": "addon", "language": "uk", "supervised_tokens": 9}],
        }
        def expected(lengths, bucket, batch):
            self.assertEqual(batch, 8)
            self.assertAlmostEqual(sum(lengths.values()), 1)
            return sum(bucket.values())
        result = exposure(groups, expected)
        self.assertEqual(result["addon"]["rows"], 1)
        self.assertEqual(result["addon"]["groups"], 1)
        self.assertEqual(result["addon"]["draw_probability"], .5)
        self.assertEqual(result["language/uk"]["expected_normalized_ce"], .5)

    def test_rejects_mixed_group(self):
        with self.assertRaisesRegex(ValueError, "mixed"):
            exposure({"one": [{"source": "x"}, {"source": "y"}]}, None)


if __name__ == "__main__":
    unittest.main()
