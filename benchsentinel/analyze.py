"""Turn points into findings: change points, a band, and a verdict on the newest point."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

from . import band as bandmod
from .changepoint import ChangePoint, Options, detect
from .model import Point, fingerprint_id, group

OK = "ok"
REGRESSION = "regression"
IMPROVEMENT = "improvement"
NOT_ENOUGH_DATA = "not enough data"


@dataclass
class Change:
    point: ChangePoint
    label: str  # label of the first point of the new regime
    kind: str  # REGRESSION or IMPROVEMENT


@dataclass
class SeriesResult:
    series: str
    fingerprint: Dict[str, str]
    points: List[Point]
    changes: List[Change] = field(default_factory=list)
    band: Optional[bandmod.Band] = None
    verdict: str = NOT_ENOUGH_DATA
    latest_rel: float = 0.0  # newest point vs band center
    reason: str = ""  # one line a reviewer can read

    @property
    def fingerprint_id(self) -> str:
        return fingerprint_id(self.fingerprint)

    @property
    def latest(self) -> Point:
        return self.points[-1]


def _kind(direction: int, delta: float) -> str:
    good = delta * direction > 0
    return IMPROVEMENT if good else REGRESSION


def analyze_series(pts: List[Point], opts: Options, k: float = 3.0, recent: int = 5) -> SeriesResult:
    """Analyse one comparable series (same metric, same fingerprint).

    recent: a change point counts toward the verdict if it starts within the
    last `recent` points. A change older than that is history, not news.
    """
    usable = [p for p in pts if "noisy" not in p.flags]
    res = SeriesResult(series=pts[0].series, fingerprint=pts[0].fingerprint, points=pts)
    if not usable:
        return res
    direction = usable[0].direction
    values = [p.value for p in usable]
    cps = detect(values, opts)
    res.changes = [Change(c, usable[c.index].label, _kind(direction, c.after_mean - c.before_mean)) for c in cps]

    # The band describes the regime before the newest point, so the newest
    # point is judged against history it did not help build.
    history = usable[:-1]
    start = 0
    for c in cps:
        if c.index < len(history):
            start = c.index
    res.band = bandmod.build(history[start:], k=k)
    newest = usable[-1]
    verdict = NOT_ENOUGH_DATA
    if res.band is not None:
        center = res.band.center
        res.latest_rel = (newest.value - center) / abs(center) if center else 0.0
        verdict = OK
        outside = newest.value < res.band.low or newest.value > res.band.high
        if outside and abs(res.latest_rel) >= opts.min_rel_change:
            verdict = _kind(direction, newest.value - center)
            res.reason = f"latest run is {res.latest_rel * 100:+.1f}% vs the band center"
    for ch in res.changes:
        if ch.point.index >= len(usable) - recent:
            # A fresh, significant change outranks a single in-band point.
            if verdict in (OK, NOT_ENOUGH_DATA) or ch.kind == REGRESSION:
                verdict = ch.kind
                res.reason = f"new level since {ch.label or 'run ' + str(ch.point.index)} ({ch.point.rel_change * 100:+.1f}%)"
    res.verdict = verdict
    return res


def analyze(points: List[Point], opts: Optional[Options] = None, k: float = 3.0, recent: int = 5) -> List[SeriesResult]:
    opts = opts or Options()
    groups: Dict[Tuple[str, str], List[Point]] = group(points)
    results = [analyze_series(pts, opts, k=k, recent=recent) for pts in groups.values()]
    order = {REGRESSION: 0, IMPROVEMENT: 1, OK: 2, NOT_ENOUGH_DATA: 3}
    results.sort(key=lambda r: (order[r.verdict], r.series, r.fingerprint_id))
    return results
