"""Command line: bench-sentinel FORMAT FILES... [options]"""
from __future__ import annotations

import argparse
import glob
import json
import os
import sys
from typing import List, Optional

from . import __version__
from .adapters import FORMATS
from .analyze import REGRESSION, analyze
from .changepoint import Options
from .report import markdown, to_json


def _expand(patterns: List[str]) -> List[str]:
    files: List[str] = []
    for p in patterns:
        matches = sorted(glob.glob(p)) if any(ch in p for ch in "*?[") else [p]
        for m in matches:
            if os.path.isdir(m):
                files.extend(sorted(os.path.join(m, f) for f in os.listdir(m) if not f.startswith(".")))
            else:
                files.append(m)
    return files


def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(
        prog="bench-sentinel",
        description="Find real changes in noisy benchmark history, per environment.",
    )
    ap.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    ap.add_argument("format", choices=sorted(FORMATS), help="input format")
    ap.add_argument("inputs", nargs="+", help="files, directories or globs, any order")
    ap.add_argument("--series", action="append", default=[], help="only these series (repeatable, prefix match)")
    ap.add_argument("--min-change", type=float, default=0.05, help="smallest relative change to report (default 0.05)")
    ap.add_argument("--max-pvalue", type=float, default=0.001, help="significance for a change point (default 0.001)")
    ap.add_argument("--min-size", type=int, default=3, help="fewest runs on each side of a change (default 3)")
    ap.add_argument("--window", type=int, default=50, help="runs per analysis window, 0 for all (default 50)")
    ap.add_argument("--band-k", type=float, default=3.0, help="band half-width in sigmas (default 3)")
    ap.add_argument("--recent", type=int, default=5, help="a change in the last N runs counts as new (default 5)")
    ap.add_argument("--title", default="Benchmark trend")
    ap.add_argument("--out-md", help="write the markdown report here")
    ap.add_argument("--out-json", help="write the JSON report here")
    ap.add_argument("--github-summary", action="store_true", help="append the report to $GITHUB_STEP_SUMMARY")
    ap.add_argument("--fail-on-regression", action="store_true", help="exit 1 if any series regressed")
    return ap


def main(argv: Optional[List[str]] = None) -> int:
    args = build_parser().parse_args(argv)
    files = _expand(args.inputs)
    if not files:
        print("bench-sentinel: no input files", file=sys.stderr)
        return 2
    points = FORMATS[args.format](files)
    if args.series:
        points = [p for p in points if any(p.series.startswith(s) for s in args.series)]
    if not points:
        print("bench-sentinel: no measurements found in the inputs", file=sys.stderr)
        return 2
    opts = Options(max_pvalue=args.max_pvalue, min_rel_change=args.min_change, min_size=args.min_size,
                   window=args.window)
    results = analyze(points, opts, k=args.band_k, recent=args.recent)
    md = markdown(results, args.title)
    print(md)
    if args.out_md:
        with open(args.out_md, "w", encoding="utf-8") as f:
            f.write(md)
    if args.out_json:
        with open(args.out_json, "w", encoding="utf-8") as f:
            json.dump(to_json(results), f, indent=2)
    if args.github_summary and os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as f:
            f.write(md + "\n")
    if args.fail_on_regression and any(r.verdict == REGRESSION for r in results):
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
