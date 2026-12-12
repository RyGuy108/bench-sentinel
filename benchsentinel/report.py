"""Markdown and JSON reports."""
from __future__ import annotations

from typing import List

from .analyze import IMPROVEMENT, NOT_ENOUGH_DATA, OK, REGRESSION, SeriesResult
from .model import fingerprint_text

ICON = {REGRESSION: "🔴", IMPROVEMENT: "🟢", OK: "⚪", NOT_ENOUGH_DATA: "⚫"}


def _num(x: float) -> str:
    if x == 0:
        return "0"
    if abs(x) >= 100:
        return f"{x:,.1f}"
    return f"{x:.3g}"


def _pct(x: float) -> str:
    return f"{x * 100:+.1f}%"


def markdown(results: List[SeriesResult], title: str = "Benchmark trend") -> str:
    counts = {v: sum(1 for r in results if r.verdict == v) for v in ICON}
    lines = [f"## {title}", ""]
    lines.append(
        f"{counts[REGRESSION]} regressed, {counts[IMPROVEMENT]} improved, {counts[OK]} steady, "
        f"{counts[NOT_ENOUGH_DATA]} without enough history."
    )
    lines += ["", "| | Series | Env | Runs | Latest | Band | Why |", "|---|---|---|---|---|---|---|"]
    for r in results:
        b = r.band
        band = f"{_num(b.low)} to {_num(b.high)}" if b else "n/a"
        why = r.reason or ("within band" if b else "needs 3+ runs")
        lines.append(
            f"| {ICON[r.verdict]} | `{r.series}` | `{r.fingerprint_id}` | {len(r.points)} | "
            f"{_num(r.latest.value)} ({r.latest.label or '?'}) | {band} | {why} |"
        )
    changed = [r for r in results if r.changes]
    if changed:
        lines += ["", "### Change points", ""]
        for r in changed:
            for c in r.changes:
                cp = c.point
                lines.append(
                    f"- `{r.series}` on `{r.fingerprint_id}`: {_num(cp.before_mean)} to {_num(cp.after_mean)} "
                    f"({_pct(cp.rel_change)}, p={cp.pvalue:.1e}) starting at {c.label or 'run ' + str(cp.index)}, "
                    f"{c.kind}"
                )
    envs = {}
    for r in results:
        envs.setdefault(r.fingerprint_id, r.fingerprint)
    lines += ["", "<details><summary>Environments</summary>", ""]
    for fid, fp in sorted(envs.items()):
        lines.append(f"- `{fid}`: {fingerprint_text(fp)}")
    lines += ["", "</details>", ""]
    return "\n".join(lines)


def to_json(results: List[SeriesResult]) -> dict:
    out = []
    for r in results:
        out.append({
            "series": r.series,
            "fingerprint_id": r.fingerprint_id,
            "fingerprint": r.fingerprint,
            "verdict": r.verdict,
            "runs": len(r.points),
            "latest": {"value": r.latest.value, "label": r.latest.label, "order": r.latest.order},
            "latest_vs_band": r.latest_rel if r.band else None,
            "reason": r.reason,
            "band": None if r.band is None else {
                "center": r.band.center, "sigma": r.band.sigma, "low": r.band.low, "high": r.band.high,
                "k": r.band.k, "points": r.band.n,
            },
            "changes": [
                {"index": c.point.index, "label": c.label, "kind": c.kind, "before": c.point.before_mean,
                 "after": c.point.after_mean, "rel_change": c.point.rel_change, "pvalue": c.point.pvalue}
                for c in r.changes
            ],
        })
    return {
        "regressed": any(r.verdict == REGRESSION for r in results),
        "series": out,
    }
