import math
import unittest

from benchsentinel.stats import betainc, mad, median, t_two_sided_p, welch_t_test


class StatsTest(unittest.TestCase):
    def test_t_distribution_matches_tables(self):
        # Critical values from standard t tables.
        self.assertAlmostEqual(t_two_sided_p(2.228, 10), 0.05, places=3)
        self.assertAlmostEqual(t_two_sided_p(2.576, 1e6), 0.01, places=3)
        self.assertAlmostEqual(t_two_sided_p(12.706, 1), 0.05, places=3)
        self.assertEqual(t_two_sided_p(0.0, 5), 1.0)

    def test_betainc_edges(self):
        self.assertEqual(betainc(2, 3, 0), 0.0)
        self.assertEqual(betainc(2, 3, 1), 1.0)
        self.assertAlmostEqual(betainc(1, 1, 0.3), 0.3, places=10)

    def test_welch(self):
        self.assertLess(welch_t_test([10, 11, 10, 11, 10], [20, 21, 20, 21, 20]), 1e-6)
        self.assertGreater(welch_t_test([10, 11, 10, 11], [10, 11, 11, 10]), 0.5)
        self.assertEqual(welch_t_test([1], [2, 3]), 1.0)
        self.assertEqual(welch_t_test([5, 5, 5], [5, 5, 5]), 1.0)
        self.assertEqual(welch_t_test([5, 5, 5], [6, 6, 6]), 0.0)

    def test_robust_spread(self):
        self.assertEqual(median([3, 1, 2]), 2)
        self.assertEqual(median([4, 1, 3, 2]), 2.5)
        # One wild outlier barely moves the MAD.
        self.assertTrue(math.isclose(mad([10, 10, 11, 9, 10, 1000]), 1.4826 * 0.5))


if __name__ == "__main__":
    unittest.main()
