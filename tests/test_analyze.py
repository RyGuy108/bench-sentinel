import random
import unittest

from benchsentinel.analyze import IMPROVEMENT, NOT_ENOUGH_DATA, OK, REGRESSION, analyze
from benchsentinel.model import LOWER_IS_BETTER
from tests.helpers import noisy, series


class AnalyzeTest(unittest.TestCase):
    def test_steady(self):
        rng = random.Random(1)
        (r,) = analyze(series(noisy(100, 30, 1, rng)))
        self.assertEqual(r.verdict, OK)
        self.assertEqual(r.changes, [])

    def test_single_bad_run_is_flagged(self):
        rng = random.Random(2)
        (r,) = analyze(series(noisy(100, 30, 1, rng) + [80]))
        self.assertEqual(r.verdict, REGRESSION)
        self.assertAlmostEqual(r.latest_rel, -0.2, delta=0.02)

    def test_jitter_inside_samples_widens_the_band(self):
        # Points look steady, but each run's own repeats swing by +-8: an 8 % dip is jitter.
        rng = random.Random(3)
        quiet = analyze(series(noisy(100, 20, 0.5, rng) + [92]))[0]
        jittery = analyze(series(noisy(100, 20, 0.5, rng) + [92], samples_sd=8))[0]
        self.assertEqual(quiet.verdict, REGRESSION)
        self.assertEqual(jittery.verdict, OK)

    def test_recent_step_is_a_regression(self):
        rng = random.Random(4)
        (r,) = analyze(series(noisy(100, 30, 1, rng) + noisy(85, 4, 1, rng)))
        self.assertEqual(r.verdict, REGRESSION)
        self.assertEqual(len(r.changes), 1)
        self.assertEqual(r.changes[0].kind, REGRESSION)

    def test_old_step_is_history(self):
        rng = random.Random(5)
        (r,) = analyze(series(noisy(100, 20, 1, rng) + noisy(85, 20, 1, rng)))
        self.assertEqual(r.verdict, OK)
        self.assertEqual(len(r.changes), 1)

    def test_lower_is_better(self):
        rng = random.Random(6)
        (r,) = analyze(series(noisy(60, 25, 1, rng) + [45], direction=LOWER_IS_BETTER))
        self.assertEqual(r.verdict, IMPROVEMENT)

    def test_environments_never_mix(self):
        rng = random.Random(7)
        pts = series(noisy(100, 20, 1, rng), fp={"gpu": "3090"}) + series(noisy(70, 20, 1, rng), fp={"gpu": "7900"})
        results = analyze(pts)
        self.assertEqual(len(results), 2)
        self.assertTrue(all(r.verdict == OK and not r.changes for r in results))

    def test_noisy_runs_are_skipped(self):
        rng = random.Random(8)
        pts = series(noisy(100, 20, 1, rng) + [50])
        pts[-1].flags.append("noisy")
        (r,) = analyze(pts)
        self.assertEqual(r.verdict, OK)

    def test_not_enough_history(self):
        (r,) = analyze(series([100, 101]))
        self.assertEqual(r.verdict, NOT_ENOUGH_DATA)


if __name__ == "__main__":
    unittest.main()
