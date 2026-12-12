"""Change point detection for noisy benchmark series.

This follows the approach described in "Hunter: Using Change Point Detection to
Hunt for Performance Regressions" (Fleming et al., ICPE 2023), itself a variant
of E-Divisive means (Matteson and James, 2014):

* find the split that maximises the energy-distance statistic between the two
  sides, which assumes no particular distribution;
* test it with Welch's t-test instead of permutations, so results repeat;
* split with a loose threshold, then merge back weak points with a strict one;
* analyse overlapping windows, so a regression that was quickly reverted is not
  averaged away;
* drop changes smaller than a relative size that nobody would act on.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import List, Optional, Sequence

from .stats import mean, welch_t_test


@dataclass
class ChangePoint:
    index: int  # first index of the new regime
    before_mean: float
    after_mean: float
    pvalue: float

    @property
    def rel_change(self) -> float:
        if self.before_mean == 0:
            return 0.0
        return (self.after_mean - self.before_mean) / abs(self.before_mean)


@dataclass
class Options:
    max_pvalue: float = 0.001  # strict threshold for a reported change
    split_pvalue: float = 0.05  # loose threshold used while splitting
    min_rel_change: float = 0.05  # ignore changes under 5 %
    min_size: int = 3  # smallest segment allowed on either side
    window: int = 50  # window length; 0 analyses the whole series at once
    extra: dict = field(default_factory=dict)


def _best_split(xs: Sequence[float], min_size: int) -> Optional[int]:
    """Index t that maximises the E-Divisive q statistic for xs[:t] vs xs[t:].

    Uses running sums over the pairwise distance matrix, so a segment of
    length n costs O(n^2) instead of O(n^3).
    """
    n = len(xs)
    if n < 2 * min_size:
        return None
    d = [[abs(a - b) for b in xs] for a in xs]
    # within-left sums: wl[t] = sum_{i<j<t} d[i][j]
    wl = [0.0] * (n + 1)
    for t in range(1, n + 1):
        j = t - 1
        wl[t] = wl[t - 1] + sum(d[i][j] for i in range(j))
    # within-right sums: wr[t] = sum_{t<=i<j<n} d[i][j]
    wr = [0.0] * (n + 1)
    for t in range(n - 1, -1, -1):
        wr[t] = wr[t + 1] + sum(d[t][j] for j in range(t + 1, n))
    total = wl[n]
    best_t, best_q = None, float("-inf")
    for t in range(min_size, n - min_size + 1):
        m, k = t, n - t
        cross = total - wl[t] - wr[t]
        within_l = wl[t] / (m * (m - 1) / 2) if m > 1 else 0.0
        within_r = wr[t] / (k * (k - 1) / 2) if k > 1 else 0.0
        e = 2.0 * cross / (m * k) - within_l - within_r
        q = e * m * k / (m + k)
        if q > best_q:
            best_q, best_t = q, t
    return best_t


def _split_all(xs: Sequence[float], opts: Options) -> List[int]:
    """Recursively split xs with the loose threshold. Returns sorted indices."""
    found: List[int] = []
    stack = [(0, len(xs))]
    while stack:
        lo, hi = stack.pop()
        seg = xs[lo:hi]
        t = _best_split(seg, opts.min_size)
        if t is None:
            continue
        p = welch_t_test(seg[:t], seg[t:])
        if p > opts.split_pvalue:
            continue
        idx = lo + t
        found.append(idx)
        stack.append((lo, idx))
        stack.append((idx, hi))
    return sorted(found)


def _score(xs: Sequence[float], cps: List[int], i: int) -> ChangePoint:
    lo = cps[i - 1] if i > 0 else 0
    hi = cps[i + 1] if i + 1 < len(cps) else len(xs)
    idx = cps[i]
    left, right = xs[lo:idx], xs[idx:hi]
    return ChangePoint(idx, mean(left), mean(right), welch_t_test(left, right))


def _merge(xs: Sequence[float], cps: List[int], opts: Options) -> List[ChangePoint]:
    """Drop the weakest change point until every survivor passes both filters."""
    cps = list(cps)
    while cps:
        scored = [_score(xs, cps, i) for i in range(len(cps))]
        weak = [
            (c.pvalue, -abs(c.rel_change), i)
            for i, c in enumerate(scored)
            if c.pvalue > opts.max_pvalue or abs(c.rel_change) < opts.min_rel_change
        ]
        if not weak:
            return scored
        weak.sort(reverse=True)
        del cps[weak[0][2]]
    return []


def _detect_window(xs: Sequence[float], opts: Options) -> List[ChangePoint]:
    return _merge(xs, _split_all(xs, opts), opts)


def detect(xs: Sequence[float], opts: Optional[Options] = None) -> List[ChangePoint]:
    """Return the change points of xs, oldest first."""
    opts = opts or Options()
    xs = [float(x) for x in xs]
    n = len(xs)
    if opts.window <= 0 or n <= opts.window:
        return _detect_window(xs, opts)
    step = max(1, opts.window // 2)
    starts = list(range(0, n - opts.window + 1, step))
    if starts[-1] != n - opts.window:
        starts.append(n - opts.window)
    indices = set()
    for s in starts:
        for c in _detect_window(xs[s : s + opts.window], opts):
            indices.add(s + c.index)
    # Overlapping windows can report the same change a point or two apart.
    merged: List[int] = []
    for idx in sorted(indices):
        if merged and idx - merged[-1] < opts.min_size:
            continue
        merged.append(idx)
    return _merge(xs, merged, opts)
