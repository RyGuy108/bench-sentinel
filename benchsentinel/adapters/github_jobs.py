"""GitHub Actions job durations, from the REST API's jobs listing.

Accepts files holding either the API response ({"jobs": [...]}) or a plain
list of job objects, e.g. saved with:

  gh api repos/OWNER/REPO/actions/runs/RUN_ID/jobs > jobs-RUN_ID.json

Each successful job becomes one point: seconds from start to finish, lower is
better. The runner labels are the fingerprint, so a job moved from
ubuntu-latest to a bigger runner starts a new series instead of looking like a
speed-up of the old one.
"""
from __future__ import annotations

import json
from datetime import datetime
from typing import Iterable, List

from ..model import LOWER_IS_BETTER, Point


def _ts(s: str) -> datetime:
    return datetime.fromisoformat(s.replace("Z", "+00:00"))


def from_jobs(jobs: list, include_failed: bool = False) -> List[Point]:
    pts: List[Point] = []
    for job in jobs:
        if not job.get("started_at") or not job.get("completed_at"):
            continue
        if job.get("conclusion") != "success" and not include_failed:
            continue
        seconds = (_ts(job["completed_at"]) - _ts(job["started_at"])).total_seconds()
        if seconds < 0:
            continue
        name = f"{job.get('workflow_name') or 'workflow'} / {job.get('name') or 'job'}"
        fp = {"runner": ",".join(sorted(job.get("labels") or [])) or "unknown"}
        label = (job.get("head_sha") or "")[:7]
        if job.get("run_attempt", 1) and int(job.get("run_attempt", 1)) > 1:
            label += f" (attempt {job['run_attempt']})"
        pts.append(Point(name, seconds, job["started_at"], label, fp, [], LOWER_IS_BETTER))
    return pts


def load(paths: Iterable[str], include_failed: bool = False) -> List[Point]:
    pts: List[Point] = []
    for path in paths:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        jobs = data.get("jobs", []) if isinstance(data, dict) else data
        pts.extend(from_jobs(jobs, include_failed))
    return pts
