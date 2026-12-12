"""Read profile.json files written by Lucebox's server/scripts/profile.py.

Each file is one profiler run: a commit, the environment in `config`, per-prompt
`runs` with their repeated samples, and a `summary`.
"""
from __future__ import annotations

import json
import os
from typing import Iterable, List

from ..model import HIGHER_IS_BETTER, LOWER_IS_BETTER, Point

# Same directions profile.py uses for its own baseline check.
SUMMARY_METRICS = {
    "decode_tok_s_mean": (HIGHER_IS_BETTER, "decode_tok_s"),
    "al_mean": (HIGHER_IS_BETTER, "al"),
    "ttft_est_ms_mean": (LOWER_IS_BETTER, "ttft_est_ms"),
    "ms_per_token_mean": (LOWER_IS_BETTER, "ms_per_token"),
}

# Settings that change the numbers. Runs that differ on any of these are not
# compared with each other.
FINGERPRINT_KEYS = ("gpu", "driver", "power", "clocks", "n_gen", "budget", "target", "draft", "df_bin", "ar_bin", "prompts")


def _fingerprint(config: dict) -> dict:
    fp = {}
    for k in FINGERPRINT_KEYS:
        v = config.get(k)
        if v in (None, ""):
            continue
        v = str(v)
        if k in ("target", "draft", "df_bin", "ar_bin", "prompts"):
            v = os.path.basename(v)  # the staging path differs between runners
        fp[k] = v
    return fp


def from_doc(doc: dict, per_prompt: bool = True) -> List[Point]:
    config = doc.get("config", {}) or {}
    summary = doc.get("summary", {}) or {}
    runs = doc.get("runs", []) or []
    order = str(doc.get("created", ""))
    label = str(doc.get("commit", ""))
    fp = _fingerprint(config)
    flags = ["noisy"] if (summary.get("noise") or {}).get("noisy") else []
    pts: List[Point] = []
    for key, (direction, sample_key) in SUMMARY_METRICS.items():
        if key not in summary:
            continue
        # Pool every prompt's repeated samples so the band knows the jitter.
        samples: List[float] = []
        for r in runs:
            samples.extend(float(x) for x in ((r.get("samples") or {}).get(sample_key) or []))
        pts.append(Point(key, float(summary[key]), order, label, dict(fp), samples, direction, list(flags)))
    if per_prompt:
        for r in runs:
            name = r.get("prompt")
            if not name or r.get("decode_tok_s") is None:
                continue
            samples = [float(x) for x in ((r.get("samples") or {}).get("decode_tok_s") or [])]
            pts.append(
                Point(f"decode_tok_s[{name}]", float(r["decode_tok_s"]), order, label, dict(fp), samples,
                      HIGHER_IS_BETTER, list(flags))
            )
    return pts


def load(paths: Iterable[str], per_prompt: bool = True) -> List[Point]:
    pts: List[Point] = []
    for path in paths:
        with open(path, encoding="utf-8") as f:
            pts.extend(from_doc(json.load(f), per_prompt=per_prompt))
    return pts
