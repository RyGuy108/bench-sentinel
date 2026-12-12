"""Readers that turn other tools' output into Points."""
from . import csvfile, github_jobs, lucebox

FORMATS = {
    "lucebox": lucebox.load,
    "csv": csvfile.load,
    "github-jobs": github_jobs.load,
}
