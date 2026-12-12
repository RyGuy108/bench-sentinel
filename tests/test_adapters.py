import json
import os
import tempfile
import unittest

from benchsentinel.adapters import csvfile, github_jobs, lucebox
from benchsentinel.model import LOWER_IS_BETTER, fingerprint_id


def profile_doc(created, commit, tok_s, gpu="NVIDIA GeForce RTX 3090", noisy=False, n_gen=128):
    """A profile.json shaped like the one Lucebox's profile.py writes."""
    samples = [tok_s - 1, tok_s, tok_s + 1]
    return {
        "created": created,
        "commit": commit,
        "config": {"target": "/opt/models/Qwen3.6-27B-Q4_K_M.gguf", "draft": "/opt/models/draft/d.gguf",
                   "n_gen": n_gen, "budget": 22, "reps": 3, "gpu": gpu, "driver": "580.1", "power": "350.00 W"},
        "runs": [{"prompt": "code", "decode_tok_s": tok_s, "samples": {"decode_tok_s": samples,
                  "ms_per_token": [1000 / s for s in samples], "al": [5, 5, 5], "ttft_est_ms": [80, 81, 79]}}],
        "summary": {"decode_tok_s_mean": tok_s, "ms_per_token_mean": 1000 / tok_s, "al_mean": 5.0,
                    "ttft_est_ms_mean": 80.0, "noise": {"noisy": noisy}},
    }


class LuceboxTest(unittest.TestCase):
    def test_reads_metrics_samples_and_fingerprint(self):
        pts = lucebox.from_doc(profile_doc("2026-12-01T00:00:00+00:00", "abc1234", 120.0))
        by = {p.series: p for p in pts}
        self.assertEqual(set(by), {"decode_tok_s_mean", "ms_per_token_mean", "al_mean", "ttft_est_ms_mean",
                                   "decode_tok_s[code]"})
        self.assertEqual(by["decode_tok_s_mean"].samples, [119.0, 120.0, 121.0])
        self.assertEqual(by["ms_per_token_mean"].direction, LOWER_IS_BETTER)
        fp = by["decode_tok_s_mean"].fingerprint
        self.assertEqual(fp["target"], "Qwen3.6-27B-Q4_K_M.gguf")  # path stripped
        self.assertNotIn("reps", fp)

    def test_config_changes_split_series(self):
        a = lucebox.from_doc(profile_doc("t1", "a", 120.0))[0]
        b = lucebox.from_doc(profile_doc("t2", "b", 120.0, n_gen=256))[0]
        c = lucebox.from_doc(profile_doc("t3", "c", 120.0, gpu="AMD Radeon RX 7900 XTX"))[0]
        self.assertEqual(len({fingerprint_id(p.fingerprint) for p in (a, b, c)}), 3)

    def test_noisy_flag(self):
        pts = lucebox.from_doc(profile_doc("t", "a", 100.0, noisy=True))
        self.assertTrue(all("noisy" in p.flags for p in pts))


class CsvTest(unittest.TestCase):
    def test_reads_rows(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "h.csv")
            with open(path, "w") as f:
                f.write("series,value,order,label,direction,samples,fp.gpu\n"
                        "latency,12.5,2026-01-01,abc,lower,12;13,a100\n")
            (p,) = csvfile.load([path])
        self.assertEqual((p.series, p.value, p.direction, p.samples, p.fingerprint),
                         ("latency", 12.5, LOWER_IS_BETTER, [12.0, 13.0], {"gpu": "a100"}))

    def test_missing_column_is_explained(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "h.csv")
            with open(path, "w") as f:
                f.write("series,value\nx,1\n")
            with self.assertRaisesRegex(ValueError, "missing order"):
                csvfile.load([path])


class GithubJobsTest(unittest.TestCase):
    def job(self, **kw):
        base = {"name": "test", "workflow_name": "CI", "conclusion": "success", "head_sha": "deadbeefcafe",
                "started_at": "2026-12-01T10:00:00Z", "completed_at": "2026-12-01T10:04:30Z",
                "labels": ["ubuntu-latest"], "run_attempt": 1}
        base.update(kw)
        return base

    def test_durations(self):
        (p,) = github_jobs.from_jobs([self.job()])
        self.assertEqual((p.series, p.value, p.label, p.fingerprint), ("CI / test", 270.0, "deadbee",
                                                                        {"runner": "ubuntu-latest"}))
        self.assertEqual(p.direction, LOWER_IS_BETTER)

    def test_skips_failed_and_unfinished(self):
        jobs = [self.job(conclusion="failure"), self.job(completed_at=None)]
        self.assertEqual(github_jobs.from_jobs(jobs), [])
        self.assertEqual(len(github_jobs.from_jobs(jobs[:1], include_failed=True)), 1)

    def test_reads_api_response_file(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "jobs.json")
            with open(path, "w") as f:
                json.dump({"total_count": 1, "jobs": [self.job(run_attempt=2)]}, f)
            (p,) = github_jobs.load([path])
        self.assertIn("attempt 2", p.label)


if __name__ == "__main__":
    unittest.main()
