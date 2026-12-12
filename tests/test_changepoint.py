import random
import unittest

from benchsentinel.changepoint import Options, detect
from tests.helpers import noisy


class ChangePointTest(unittest.TestCase):
    def test_finds_a_step(self):
        rng = random.Random(1)
        xs = noisy(100, 30, 2, rng) + noisy(90, 30, 2, rng)
        cps = detect(xs)
        self.assertEqual(len(cps), 1)
        self.assertLessEqual(abs(cps[0].index - 30), 1)
        self.assertAlmostEqual(cps[0].rel_change, -0.10, delta=0.02)

    def test_quiet_on_pure_noise(self):
        # 20 different seeds of stationary noise: no false alarms.
        for seed in range(20):
            rng = random.Random(seed)
            self.assertEqual(detect(noisy(100, 120, 3, rng)), [], f"seed {seed}")

    def test_ignores_tiny_but_significant_moves(self):
        rng = random.Random(2)
        xs = noisy(100, 40, 0.1, rng) + noisy(101, 40, 0.1, rng)  # 1 %, very significant
        self.assertEqual(detect(xs, Options(min_rel_change=0.05)), [])
        self.assertEqual(len(detect(xs, Options(min_rel_change=0.005))), 1)

    def test_keeps_a_quick_revert(self):
        # A regression that was fixed a few runs later is still two changes.
        rng = random.Random(3)
        xs = noisy(100, 40, 1, rng) + noisy(80, 6, 1, rng) + noisy(100, 40, 1, rng)
        idx = [c.index for c in detect(xs)]
        self.assertEqual(len(idx), 2)
        self.assertLessEqual(abs(idx[0] - 40), 1)
        self.assertLessEqual(abs(idx[1] - 46), 1)

    def test_windows_on_long_history(self):
        rng = random.Random(4)
        xs = noisy(50, 150, 1, rng) + noisy(60, 150, 1, rng)
        idx = [c.index for c in detect(xs, Options(window=60))]
        self.assertEqual(len(idx), 1)
        self.assertLessEqual(abs(idx[0] - 150), 2)

    def test_deterministic(self):
        rng = random.Random(5)
        xs = noisy(10, 25, 0.5, rng) + noisy(12, 25, 0.5, rng) + noisy(9, 25, 0.5, rng)
        first = detect(xs)
        for _ in range(3):
            self.assertEqual(detect(xs), first)
        self.assertEqual(len(first), 2)

    def test_short_series(self):
        self.assertEqual(detect([]), [])
        self.assertEqual(detect([1, 2, 3]), [])


if __name__ == "__main__":
    unittest.main()
