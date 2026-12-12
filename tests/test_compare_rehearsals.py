from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

from tools import compare_rehearsals as tool
from touchdesigner import show_readiness_runtime as runtime


REPO = Path(__file__).resolve().parents[1]
POWERSHELL = shutil.which("pwsh") or shutil.which("powershell.exe")


def rehearsal(*, count=30, elapsed=30, restart=None, recovered=None, **settings):
    run = runtime.Rehearsal(0, max(2, elapsed), started_utc="2026-12-02T00:00:00+00:00")
    defaults = dict(profile="3080ti_16gb", provider="moge2", display_mode="panoramic_wrap",
                    wall_size=(1920, 1080), frame_time_ms=20.0, geometry_age_ms=50.0)
    for stamp in range(count):
        waiting = restart is not None and stamp >= int(restart) and (recovered is None or stamp < recovered)
        run.add(stamp, dict(defaults | settings, code="geometry_stale" if waiting else "live",
                            frame_id=stamp, output_advancing=not waiting))
    if restart is not None:
        run.mark(restart, "worker_restarted")
    return json.loads(json.dumps(run.finish(elapsed)))


class ComparisonTests(unittest.TestCase):
    def test_real_export_shape_and_recomputed_deltas(self):
        a = rehearsal(restart=5.25, recovered=10)
        b = rehearsal(restart=5.25, recovered=8, frame_time_ms=16.5, geometry_age_ms=40)
        # Cached summaries do not determine the comparison.
        b.update(sampled_frame_interval_p95_ms=0, observed_live_samples=0, worker_recoveries=[])
        result = tool.compare(a, b)
        self.assertEqual(result["status"], "comparable")
        self.assertEqual(result["comparison"], "same_provider")
        self.assertEqual(result["baseline"]["coverage_pct"], 100)
        self.assertEqual(result["baseline"]["live_samples"], 25)
        self.assertEqual(result["candidate"]["stale_samples"], 3)
        self.assertEqual(result["baseline"]["recovery_seconds"], [4.75])
        self.assertEqual(result["candidate"]["recovery_seconds"], [2.75])
        self.assertEqual(result["deltas"], dict(live_sample_pct=6.67, stale_sample_pct=-6.67,
                                               sampled_frame_interval_p95_ms=-3.5,
                                               sampled_geometry_age_p95_ms=-10,
                                               single_restart_recovery_s=-2))
        self.assertFalse(result["live_visual_acceptance"])

    def test_provider_ab_requires_explicit_opt_in_and_matching_wall_settings(self):
        a, b = rehearsal(), rehearsal(provider="depth_anything")
        self.assertEqual(tool.compare(a, b)["status"], "review_needed")
        self.assertEqual(tool.compare(a, b, allow_provider_change=True)["comparison"], "provider_ab")
        for key, value, reason in (("profile", "5090", "GPU profile"),
                                   ("display_mode", "single", "wall layout"),
                                   ("wall_size", (1280, 720), "wall resolution")):
            with self.subTest(key=key):
                result = tool.compare(a, rehearsal(provider="depth_anything", **{key: value}),
                                      allow_provider_change=True)
                self.assertEqual(result["status"], "review_needed")
                self.assertIn(reason, " ".join(result["reasons"]))
                self.assertEqual(result["deltas"], {})

    def test_5090_handoff_compares_same_provider_and_refuses_other_profiles(self):
        for provider in runtime.BRIDGES:
            with self.subTest(provider=provider):
                baseline = rehearsal(profile="5090", provider=provider, restart=5.25, recovered=10)
                candidate = rehearsal(profile="5090", provider=provider, restart=5.25, recovered=8)
                result = tool.compare(baseline, candidate, expected_profile="5090")
                self.assertEqual(result["expected_profile"], "5090")
                self.assertEqual(result["status"], "comparable")
                self.assertEqual(result["comparison"], "same_provider")
                self.assertEqual(result["deltas"]["single_restart_recovery_s"], -2)
                self.assertFalse(result["live_visual_acceptance"])

                laptop = rehearsal(profile="3080ti_16gb", provider=provider, restart=5.25, recovered=8)
                for a, b in ((baseline, laptop), (laptop, laptop)):
                    rejected = tool.compare(a, b, allow_provider_change=True, expected_profile="5090")
                    self.assertEqual(rejected["status"], "review_needed")
                    self.assertEqual(rejected["deltas"], {})
                    self.assertIn("Candidate: recorded GPU profile does not match expected 5090.",
                                  rejected["reasons"])

    def test_mixed_unknown_and_idle_runs_cannot_qualify(self):
        a, mixed = rehearsal(), rehearsal()
        mixed["samples"][-1]["wall_size"] = [1280, 720]
        self.assertIn("Candidate: wall resolution changed during the run.", tool.compare(a, mixed)["reasons"])
        unknown = tool.compare(a, rehearsal(wall_size=(None, None)))
        self.assertIn("Candidate: wall resolution was not verified.", unknown["reasons"])
        idle = tool.compare(a, rehearsal(restart=0.1))
        self.assertEqual(idle["candidate"]["live_samples"], 0)
        self.assertEqual(idle["deltas"], {})
        self.assertTrue(any("No samples showed" in reason for reason in idle["reasons"]))

    def test_coverage_short_run_and_window_checks(self):
        result = tool.compare(rehearsal(), rehearsal(count=21))
        self.assertEqual(result["candidate"]["coverage_pct"], 70)
        self.assertTrue(any("sampling coverage" in reason for reason in result["reasons"]))
        self.assertEqual(tool.compare(rehearsal(count=4, elapsed=4), rehearsal(count=4, elapsed=4))["deltas"], {})
        self.assertEqual(tool.compare(rehearsal(), rehearsal(count=26, elapsed=26))["status"], "review_needed")
        self.assertEqual(tool.compare(rehearsal(count=20, elapsed=25), rehearsal(count=20, elapsed=25))["status"],
                         "comparable")

    def test_missing_metrics_or_unobserved_recovery_have_no_delta(self):
        a, b = rehearsal(restart=7.25, recovered=12), rehearsal(restart=29.25, geometry_age_ms=None)
        for row in b["samples"][:11]:
            row["frame_time_ms"] = None
        result = tool.compare(a, b)
        self.assertEqual(result["status"], "comparable")
        self.assertEqual(result["candidate"]["recovery_seconds"], [None])
        self.assertEqual(result["candidate"]["timing_sample_counts"]["sampled_frame_interval_p95_ms"], 19)
        self.assertNotIn("single_restart_recovery_s", result["deltas"])
        self.assertNotIn("sampled_geometry_age_p95_ms", result["deltas"])
        self.assertNotIn("sampled_frame_interval_p95_ms", result["deltas"])
        self.assertTrue(any("timing change requires" in line for line in tool._text(result)))
        no_restart = tool.compare(a, rehearsal())
        self.assertIn("The number of worker restart marks differs between runs.", no_restart["reasons"])

    def test_invalid_contracts_rejected(self):
        invalid = (
            ("version", "flexgpu-show-rehearsal/v1"), ("sample_count", True),
            ("live_visual_acceptance", True), ("elapsed_s", 30.1),
            ("events", [{"kind": "issue", "elapsed_s": 31}]),
        )
        for key, value in invalid:
            with self.subTest(key=key), self.assertRaises(tool.ReportError):
                tool.summarize(dict(rehearsal(), **{key: value}))
        for key, value in (("frame_time_ms", float("nan")), ("geometry_age_ms", -1),
                           ("wall_size", [True, 1080]), ("elapsed_s", 0.5)):
            with self.subTest(key=key), self.assertRaises(tool.ReportError):
                report = rehearsal()
                report["samples"][1][key] = value
                tool.summarize(report)


class CliTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix="FlexGPU compare ")
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.a = self.root / "baseline [test].json"
        self.b = self.root / "candidate [test].json"
        self.a.write_text(json.dumps(dict(rehearsal(), ignored="local-only test value")), encoding="utf-8")
        self.b.write_text(json.dumps(rehearsal(provider="depth_anything")), encoding="utf-8")
        self.args = ["--baseline", str(self.a), "--candidate", str(self.b)]

    def invoke(self, *flags):
        out, err = StringIO(), StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = tool.main(self.args + list(flags))
        return code, out.getvalue(), err.getvalue()

    def test_json_and_review_exit_statuses_without_writes_or_disclosure(self):
        contents = [path.read_bytes() for path in (self.a, self.b)]
        code, out, err = self.invoke("--allow-provider-change", "--json")
        self.assertEqual(code, 0, err)
        self.assertEqual(json.loads(out)["comparison"], "provider_ab")
        self.assertNotIn("local-only test value", out)
        self.assertNotIn(str(self.a), out)
        code, out, err = self.invoke()
        self.assertEqual(code, 1, err)
        self.assertIn("Review needed; changes suppressed", out)
        self.assertEqual(set(self.root.iterdir()), {self.a, self.b})
        self.assertEqual([path.read_bytes() for path in (self.a, self.b)], contents)

    def test_invalid_data_same_file_and_input_limit(self):
        for value in ("not a report: local-only test value", " " * (tool.MAX_BYTES + 1)):
            self.b.write_text(value, encoding="utf-8")
            code, out, err = self.invoke()
            self.assertEqual(code, 2)
            self.assertFalse(out)
            self.assertNotIn("local-only test value", err)
            self.assertNotIn(str(self.b), err)
        self.args[-1] = str(self.a)
        self.assertIn("distinct rehearsal files", self.invoke()[2])

    def test_require_monitor_refuses_legacy_reports_even_for_provider_ab(self):
        code, out, err = self.invoke("--allow-provider-change", "--require-monitor", "--json")
        self.assertEqual(code, 1, err)
        summary = json.loads(out)
        self.assertTrue(summary["require_monitor"])
        self.assertIn("two v3", " ".join(summary["reasons"]))
        self.assertEqual(summary["deltas"], {})

    def test_expected_provider_checks_the_recorded_route_not_filenames(self):
        code, out, err = self.invoke("--expected-provider", "moge2", "--json")
        self.assertEqual(code, 1, err)
        summary = json.loads(out)
        self.assertEqual(summary["expected_provider"], "moge2")
        self.assertEqual(summary["reasons"], ["Candidate: recorded geometry provider does not match expected moge2."])
        self.assertEqual(summary["deltas"], {})
        with self.assertRaisesRegex(tool.ReportError, "not both"):
            tool.compare(rehearsal(), rehearsal(), expected_provider="moge2", allow_provider_change=True)
        with self.assertRaises(tool.ReportError):
            tool.compare(rehearsal(), rehearsal(), expected_provider="unknown")
        with self.assertRaises(SystemExit) as err:
            self.invoke("--expected-provider", "moge2", "--allow-provider-change")
        self.assertEqual(err.exception.code, 2)

    @unittest.skipUnless(sys.platform == "win32" and POWERSHELL, "Windows PowerShell wrapper")
    def test_powershell_wrapper_handles_local_filenames_and_return_codes(self):
        import os

        cmd = [POWERSHELL, "-NoLogo", "-NoProfile", "-NonInteractive", "-File",
               str(REPO / "scripts/Compare-FlexShowRehearsals.ps1"),
               "-Baseline", self.a.name, "-Candidate", self.b.name, "-Json"]
        settings = dict(cwd=self.root, env=dict(os.environ, FLEXSHOW_PYTHON=sys.executable),
                        capture_output=True, text=True, timeout=30)
        result = subprocess.run(cmd, **settings)
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertEqual(json.loads(result.stdout)["status"], "review_needed")
        result = subprocess.run(cmd + ["-AllowProviderChange"], **settings)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)["comparison"], "provider_ab")
        result = subprocess.run(cmd + ["-ExpectedProvider", "MoGe2", "-ExpectedProfile", "5090", "-RequireMonitor"], **settings)
        self.assertEqual(result.returncode, 1, result.stderr)
        guarded = json.loads(result.stdout)
        self.assertEqual(guarded["expected_profile"], "5090")
        self.assertEqual(guarded["expected_provider"], "moge2")
        self.assertIn("expected moge2", " ".join(guarded["reasons"]))
        self.assertTrue(guarded["require_monitor"])
        self.assertIn("expected 5090", " ".join(guarded["reasons"]))
        self.assertEqual(guarded["deltas"], {})


if __name__ == "__main__":
    unittest.main()
