"""Generic CSV history: one row per measurement.

Columns:
  series      what was measured (required)
  value       the number (required)
  order       sort key, e.g. an ISO timestamp (required)
  label       commit or run id (optional)
  direction   "higher" or "lower" is better (optional, default higher)
  samples     repeated runs separated by ";" (optional)
  fp.<name>   any number of fingerprint columns, e.g. fp.gpu, fp.runner
"""
from __future__ import annotations

import csv
from typing import Iterable, List

from ..model import HIGHER_IS_BETTER, LOWER_IS_BETTER, Point


def _direction(text: str) -> int:
    t = (text or "higher").strip().lower()
    if t in ("lower", "-1", "down", "lower_is_better"):
        return LOWER_IS_BETTER
    return HIGHER_IS_BETTER


def load(paths: Iterable[str]) -> List[Point]:
    pts: List[Point] = []
    for path in paths:
        with open(path, newline="", encoding="utf-8") as f:
            for i, row in enumerate(csv.DictReader(f)):
                missing = [c for c in ("series", "value", "order") if not row.get(c)]
                if missing:
                    raise ValueError(f"{path}: row {i + 2} is missing {', '.join(missing)}")
                fp = {k[3:]: v for k, v in row.items() if k and k.startswith("fp.") and v}
                samples = [float(x) for x in (row.get("samples") or "").split(";") if x.strip()]
                pts.append(Point(row["series"], float(row["value"]), row["order"], row.get("label") or "",
                                 fp, samples, _direction(row.get("direction", ""))))
    return pts
