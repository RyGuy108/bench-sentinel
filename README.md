# bench-sentinel

Finds real changes in noisy benchmark history, and keeps different machines apart.

A single run against a single baseline can't tell a regression from a hot GPU.
bench-sentinel looks at the whole history instead:

- **Change points.** It finds where the level of a series moved, using the
  E-Divisive means approach from MongoDB's and DataStax's
  [Hunter](https://arxiv.org/abs/2301.03034) with a t-test, so the same history
  always gives the same answer.
- **A variance band.** The band around the current level uses the larger of the
  spread between runs and the spread inside each run's own repeats.
- **Environment fingerprints.** GPU, driver, power limit, model files and run
  settings define a series. A run on a 7900 XTX is never compared with a 3090.
- **A verdict on the newest run.** That run is a regression if it falls outside
  the band by more than `--min-change`, or if a new, lower level started in the
  last few runs.

No dependencies beyond Python 3.9.

## Try it

```bash
pip install git+https://github.com/RyGuy108/bench-sentinel
python examples/demo.py
```

```
| | Series | Env | Runs | Latest | Band | Why |
|---|---|---|---|---|---|---|
| 🔴 | `decode_tok_s_mean` | `452115af` | 30 | 104.7 (a01d) | 96.6 to 109.9 | new level since a01a (-13.5%) |
| ⚪ | `decode_tok_s_mean` | `a1016fb9` | 6 | 61.6 (a019) | 56.4 to 66.8 | within band |
```

## Inputs

| Format | Reads |
|---|---|
| `lucebox` | `profile.json` files from Lucebox's `server/scripts/profile.py`, with their repeated samples and noise flag |
| `github-jobs` | GitHub Actions job listings, as job durations per runner ([how](examples/github-jobs.md)) |
| `csv` | any history: `series,value,order` plus optional `label`, `direction`, `samples` and `fp.*` columns |

## Use

```bash
bench-sentinel lucebox history/ --series decode_tok_s \
  --out-md trend.md --out-json trend.json --github-summary --fail-on-regression
```

| Option | Default | Meaning |
|---|---|---|
| `--min-change` | 0.05 | smallest relative change worth reporting |
| `--max-pvalue` | 0.001 | significance for a change point |
| `--min-size` | 3 | fewest runs on each side of a change |
| `--window` | 50 | runs per analysis window, so a quick revert isn't averaged away |
| `--band-k` | 3 | band half-width in sigmas |
| `--recent` | 5 | a change in the last N runs counts as new |

Runs flagged as noisy by the profiler are shown but not used.
[examples/speed-trend-step.yml](examples/speed-trend-step.yml) is a workflow
step that keeps the last 100 profiles on a self-hosted runner.

## Tests

```bash
python -m unittest discover -s tests -t .
```
