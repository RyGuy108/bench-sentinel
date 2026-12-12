"""Data model shared by the adapters, the analysis and the reports."""
from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

HIGHER_IS_BETTER = 1
LOWER_IS_BETTER = -1


@dataclass
class Point:
    series: str  # what was measured, e.g. "decode_tok_s_mean"
    value: float
    order: str  # sort key: ISO timestamp, or a zero-padded index
    label: str = ""  # commit, run id, or anything a person recognises
    fingerprint: Dict[str, str] = field(default_factory=dict)
    samples: List[float] = field(default_factory=list)  # repeated runs behind value
    direction: int = HIGHER_IS_BETTER
    flags: List[str] = field(default_factory=list)  # e.g. ["noisy"]


def fingerprint_id(fp: Dict[str, str]) -> str:
    """Short, stable id for an environment fingerprint."""
    blob = json.dumps(fp, sort_keys=True, separators=(",", ":"))
    return hashlib.sha1(blob.encode()).hexdigest()[:8]


def fingerprint_text(fp: Dict[str, str]) -> str:
    return ", ".join(f"{k}={v}" for k, v in sorted(fp.items())) or "(none)"


def group(points: List[Point]) -> Dict[Tuple[str, str], List[Point]]:
    """Split points into series that can be compared: same metric, same environment.

    A run on a different GPU, driver or build flag is a different series,
    because mixing them turns an environment change into a fake regression.
    """
    out: Dict[Tuple[str, str], List[Point]] = {}
    for p in points:
        out.setdefault((p.series, fingerprint_id(p.fingerprint)), []).append(p)
    for pts in out.values():
        pts.sort(key=lambda p: p.order)
    return out


def first(d: dict, *keys: str, default: Optional[str] = None) -> Optional[str]:
    for k in keys:
        if d.get(k) not in (None, ""):
            return d[k]
    return default
