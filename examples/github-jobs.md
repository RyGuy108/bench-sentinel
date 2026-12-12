# CI job durations

bench-sentinel can watch GitHub Actions job durations the same way it watches
tokens per second. Each runner label set is its own environment, so moving a
job to a bigger runner starts a fresh series instead of a fake speed-up.

Save the jobs of recent runs with the GitHub CLI:

```bash
mkdir -p jobs
for id in $(gh api "repos/OWNER/REPO/actions/runs?per_page=50&status=success" --jq '.workflow_runs[].id'); do
  gh api "repos/OWNER/REPO/actions/runs/$id/jobs" > "jobs/$id.json"
done
bench-sentinel github-jobs jobs --min-change 0.10
```

A job that got 10 % slower in the last few runs shows up as a regression with
the commit where the new level started.
