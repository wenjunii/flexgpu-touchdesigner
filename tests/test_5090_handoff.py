"""Source-only handoff guards. No workstation, remote or Git history required."""

import contextlib
import importlib.util
import io
import json
from pathlib import Path
import subprocess
import unittest
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("handoff", ROOT / "tools/check_5090_handoff.py")
handoff = importlib.util.module_from_spec(spec)
spec.loader.exec_module(handoff)
NEW = "a" * 40


class HandoffTests(unittest.TestCase):
    def run_check(self, expected=None, **overrides):
        answers = {
            "--show-toplevel": str(Path.cwd()), "branch": "main", "status": "",
            "--is-shallow-repository": "false", "--verify": handoff.BASE,
            "rev-list": "\n".join(handoff.SERIES.values()), "rev-parse": handoff.BASE_TREE,
            "merge-base": handoff.BASE, "diff": "tools/check_5090_handoff.py\0README.md\0",
        }
        answers.update(overrides)

        def git(*args):
            return next(answers[arg] for arg in reversed(args) if arg in answers)

        output = io.StringIO()
        with patch.object(handoff, "git", git), contextlib.redirect_stdout(output):
            code = handoff.main([] if expected is None else ["--expected-commit", expected])
        data = json.loads(output.getvalue())
        self.assertEqual(data["reviewed_prs"], list(range(46, 53)))
        self.assertEqual(code, 0 if data["status"] == "verified_source_only" else 2)
        self.assertNotIn("private-name", output.getvalue())
        for flag in ("hardware_checked", "live_checked", "workers_checked", "changes_applied"):
            self.assertIs(data[flag], False)
        return data["status"]

    def test_exact_baseline_or_explicit_reviewed_handoff_only(self):
        self.assertEqual(self.run_check(), "verified_source_only")
        head = {"--verify": NEW}
        self.assertEqual(self.run_check(**head), "review_newer_source")
        self.assertEqual(self.run_check(NEW, **head), "verified_source_only")
        for path in ("touchdesigner/show_monitor.py", "integrations/depth_anything/requirements-runtime.txt",
                     "scripts/Start-DepthAnythingWorker.ps1", "private-name\nREADME.md"):
            with self.subTest(path=path):
                self.assertEqual(self.run_check(NEW, diff="README.md\0" + path + "\0", **head),
                                 "review_changes_outside_handoff")
        self.assertEqual(self.run_check(NEW, **head, **{"merge-base": "b" * 40}),
                         "stop_not_based_on_pr52")

    def test_refuse_unverified_checkout(self):
        for params, status in (
            ({"branch": ""}, "stop_not_main"),
            ({"branch": "topic"}, "stop_not_main"),
            ({"status": "?? private-name"}, "stop_local_changes"),
            ({"--show-toplevel": str(Path.cwd() / "elsewhere")}, "run_from_repo_root"),
            ({"--is-shallow-repository": "true"}, "stop_incomplete_history"),
            ({"--verify": handoff.SERIES[51]}, "behind_reviewed_source"),
            ({"--verify": NEW, "merge-base": NEW}, "behind_reviewed_source"),
            ({"--verify": NEW, "merge-base": "b"*40}, "stop_diverged"),
            ({"rev-list": handoff.BASE}, "stop_history_mismatch"),
            ({"rev-parse": "b"*40}, "stop_tree_mismatch"),
        ):
            with self.subTest(expected=status):
                self.assertEqual(self.run_check(**params), status)

    def test_reject_symbolic_ref_and_suppress_git_diagnostics(self):
        with patch.object(handoff.subprocess, "run") as run:
            with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
                handoff.main(["--expected-commit", "HEAD"])
            run.assert_not_called()
            run.side_effect = OSError("private-name")
            output = io.StringIO()
            with contextlib.redirect_stdout(output):
                self.assertEqual(handoff.main([]), 2)
            self.assertNotIn("private-name", output.getvalue())
            self.assertIn("--no-lazy-fetch", run.call_args.args[0])
            self.assertIn("--no-optional-locks", run.call_args.args[0])
            self.assertEqual(run.call_args.kwargs["stderr"], subprocess.DEVNULL)
