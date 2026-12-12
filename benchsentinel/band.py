"""Baseline and variance band for the current regime of a series."""
from __future__ import annotations

import math
from dataclasses import dataclass
from typing import List, Optional

from .model import Point
from .stats import mad, median, variance


@dataclass
class Band:
    center: float
    sigma: float
    k: float
    n: int  # points the band was built from

    @property
    def low(self) -> float:
        return self.center - self.k * self.sigma

    @property
    def high(self) -> float:
        return self.center + self.k * self.sigma

    def z(self, value: float) -> float:
        if self.sigma == 0:
            return 0.0 if value == self.center else math.copysign(math.inf, value - self.center)
        return (value - self.center) / self.sigma


def build(points: List[Point], k: float = 3.0, min_points: int = 3) -> Optional[Band]:
    """Median of the regime, with a spread that is the larger of:

    * the robust spread between points (MAD), which captures day-to-day drift;
    * the spread inside each point's own repeated runs, which captures jitter
      from clocks, thermals and scheduling.
    """
    if len(points) < min_points:
        return None
    values = [p.value for p in points]
    between = mad(values)
    within_vars = [variance(p.samples) for p in points if len(p.samples) >= 2]
    within = math.sqrt(sum(within_vars) / len(within_vars)) if within_vars else 0.0
    return Band(center=median(values), sigma=max(between, within), k=k, n=len(points))
