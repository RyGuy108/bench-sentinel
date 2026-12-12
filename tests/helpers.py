import random

from benchsentinel.model import HIGHER_IS_BETTER, Point


def series(values, name="tok_s", fp=None, direction=HIGHER_IS_BETTER, samples_sd=0.0, seed=0):
    rng = random.Random(seed)
    pts = []
    for i, v in enumerate(values):
        samples = [v + rng.gauss(0, samples_sd) for _ in range(5)] if samples_sd else []
        pts.append(Point(name, v, f"{i:05d}", f"c{i}", dict(fp or {"gpu": "3090"}), samples, direction))
    return pts


def noisy(level, n, sd, rng):
    return [level + rng.gauss(0, sd) for _ in range(n)]
