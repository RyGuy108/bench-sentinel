import contextlib
import io
import json
import os
import tempfile
import unittest

from benchsentinel.cli import main
from tests.test_adapters import profile_doc


class CliTest(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)

    def write_profiles(self, values):
        for i, v in enumerate(values):
            with open(os.path.join(self.dir.name, f"p{i:03d}.json"), "w") as f:
                json.dump(profile_doc(f"2026-11-{i + 1:02d}T00:00:00+00:00", f"c{i:03d}", v), f)

    def run_cli(self, *args):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = main(list(args))
        return code, out.getvalue()

    def test_regression_fails_the_gate(self):
        self.write_profiles([120, 121, 119, 120, 122, 120, 119, 121, 100])
        md = os.path.join(self.dir.name, "r.md")
        js = os.path.join(self.dir.name, "r.json")
        code, out = self.run_cli("lucebox", self.dir.name + "/p*.json", "--series", "decode_tok_s_mean",
                                 "--out-md", md, "--out-json", js, "--fail-on-regression")
        self.assertEqual(code, 1)
        self.assertIn("1 regressed", out)
        with open(js) as f:
            report = json.load(f)
        self.assertTrue(report["regressed"])
        self.assertEqual(report["series"][0]["latest"]["label"], "c008")

    def test_steady_passes(self):
        self.write_profiles([120, 121, 119, 120, 122, 120, 119, 121, 120])
        code, out = self.run_cli("lucebox", self.dir.name, "--fail-on-regression")
        self.assertEqual(code, 0)
        self.assertIn("0 regressed", out)

    def test_github_summary(self):
        self.write_profiles([120, 121, 119, 120])
        summary = os.path.join(self.dir.name, "summary.md")
        os.environ["GITHUB_STEP_SUMMARY"] = summary
        self.addCleanup(os.environ.pop, "GITHUB_STEP_SUMMARY")
        self.run_cli("lucebox", self.dir.name + "/p*.json", "--github-summary", "--title", "Speed trend")
        with open(summary) as f:
            self.assertIn("## Speed trend", f.read())

    def test_no_inputs(self):
        with contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(main(["csv", os.path.join(self.dir.name, "*.csv")]), 2)


if __name__ == "__main__":
    unittest.main()
