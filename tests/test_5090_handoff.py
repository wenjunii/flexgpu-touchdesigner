"""Source-only handoff guards. No workstation, remote or Git history required."""

import contextlib
import importlib.util
import io
import json
from pathlib import Path
import subprocess
from types import SimpleNamespace as NS
import unittest
from unittest.mock import patch

from tests import test_show_monitor as monitor_tests
from tests.test_show_rehearsal import par
from touchdesigner import preview_5090_handoff as stage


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
            "rev-list": "\n".join([*handoff.SERIES.values(), handoff.PARENT]), "rev-parse": handoff.BASE_TREE,
            "merge-base": handoff.BASE, "diff": "tools/check_5090_handoff.py\0README.md\0",
            "ls-tree": f"100644 blob {NEW}\t{handoff.PREVIEW}",
        }
        answers.update(overrides)

        def git(*args):
            return next(answers[arg] for arg in reversed(args) if arg in answers)

        output = io.StringIO()
        with patch.object(handoff, "git", git), contextlib.redirect_stdout(output):
            code = handoff.main([] if expected is None else ["--expected-commit", expected])
        data = json.loads(output.getvalue())
        self.assertEqual(data["reviewed_prs"], list(range(47, 55)))
        self.assertEqual(data["destination_profile"], "5090")
        self.assertEqual(data["requires_port"], ["show_performance", "render_efficiency"])
        self.assertEqual(data["preview_in_checkout"],
                         code == 0 and data["expected_commit"] != handoff.BASE)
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
        self.assertEqual(self.run_check(NEW, diff="touchdesigner/preview_5090_handoff.py\0", **head),
                         "verified_source_only")
        for path in ("touchdesigner/show_monitor.py", "integrations/depth_anything/requirements-runtime.txt",
                     "touchdesigner/show_performance.py", "touchdesigner/render_efficiency_3080.py",
                     "touchdesigner/render_efficiency_runtime.py", "tools/compare_rehearsals.py",
                     "scripts/Start-DepthAnythingWorker.ps1", "private-name\nREADME.md"):
            with self.subTest(path=path):
                self.assertEqual(self.run_check(NEW, diff="README.md\0" + path + "\0", **head),
                                 "review_changes_outside_handoff")
        self.assertEqual(self.run_check(NEW, **head, **{"merge-base": "b" * 40}),
                         "stop_not_based_on_pr54")

    def test_later_revision_must_ship_the_preview_as_a_regular_file(self):
        for entry in ("", f"120000 blob {NEW}\t{handoff.PREVIEW}"):
            with self.subTest(entry=entry):
                self.assertEqual(self.run_check(NEW, **{"--verify": NEW, "ls-tree": entry}),
                                 "stop_missing_handoff_preview")
        with patch.object(Path, "is_file", return_value=False):
            self.assertEqual(self.run_check(NEW, **{"--verify": NEW}), "stop_missing_handoff_preview")

    def test_refuse_unverified_checkout(self):
        for params, status in (
            ({"branch": ""}, "stop_not_main"),
            ({"branch": "topic"}, "stop_not_main"),
            ({"status": "?? private-name"}, "stop_local_changes"),
            ({"--show-toplevel": str(Path.cwd() / "elsewhere")}, "run_from_repo_root"),
            ({"--is-shallow-repository": "true"}, "stop_incomplete_history"),
            ({"--verify": handoff.SERIES[51]}, "behind_reviewed_source"),
            ({"--verify": handoff.SERIES[53]}, "behind_reviewed_source"),
            ({"--verify": handoff.PARENT}, "behind_reviewed_source"),
            ({"--verify": NEW, "merge-base": NEW}, "behind_reviewed_source"),
            ({"--verify": NEW, "merge-base": "b"*40}, "stop_diverged"),
            ({"rev-list": handoff.BASE}, "stop_history_mismatch"),
            ({"rev-list": "\n".join(handoff.SERIES.values())}, "stop_history_mismatch"),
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


class StagePreviewTests(unittest.TestCase):
    def setUp(self):
        f = self.f = monitor_tests.InstallerTests.stage(self, "5090")
        f.show.op = lambda name: None
        f.show.par.Gpuindex = par(1)

    def test_no_automatic_port_even_on_matching_structure(self):
        f = self.f
        ops = dict(COLOR_IN=object())
        f.pipe["POINT_RENDER"] = NS(op=ops.get, par=NS(Maxpoints=par(300000), Pointkeep=par(.9)))
        for side in ("INSTALLATION", "LEFT", "CENTER", "RIGHT"):
            suffix = "" if side == "INSTALLATION" else "_" + side
            view = ops["VIEW_POSITION_" + side] = object()
            points = NS(type="topto", par=NS(input0top=par(view), input1top=par(ops["COLOR_IN"])))
            ops["POSITION_TO_POINTS" + suffix] = points
            ops["VISIBLE_POINT_THIN" + suffix] = NS(type="delete", inputs=[points])
        shaders = {}
        for name in ("temporal_color", "temporal_persistence"):
            dat = shaders[name + "_PIXEL"] = NS(par=NS(file=par(""), syncfile=par(False)))
            shaders[name] = NS(par=NS(pixeldat=par(dat)))
        f.pipe["TEMPORAL_WORLD"] = NS(op=shaders.get)
        with patch.object(stage.monitor.rp, "_ensure") as create, \
                patch.object(stage.performance.perf, "query_gpu") as gpu, \
                patch.object(stage.performance, "install") as install:
            result = stage.preview(f.root, **f.options)
            self.assertEqual(result["profile"], "5090")
            self.assertEqual(result["worker_candidates"]["status"], "deferred")
            self.assertEqual(result["timing_upgrade"], "deferred")
            self.assertEqual(result["pr54"]["status"], "port_required")
            self.assertFalse(result["pr54"]["review_point_branches"])
            self.assertFalse(result["pr54"]["review_temporal_shaders"])
            self.assertTrue(result["pr54"]["point_controls_present"])
            self.assertTrue(result["pr54"]["gpu_index_configured"])
            self.assertFalse(result["pr54"]["performance_names_occupied"])
            self.assertFalse(result["applied"] or result["saved"] or result["launcher_changed"])
            self.assertFalse((f.repo / "runtime").exists())
            create.assert_not_called()
            install.assert_not_called()
            gpu.assert_not_called()
        ops["VISIBLE_POINT_THIN_LEFT"].inputs = []
        shaders["temporal_color_PIXEL"].par.file = par("private-name")
        result = stage.preview(f.root, **f.options)["pr54"]
        self.assertEqual(result["review_point_branches"], ["LEFT"])
        self.assertEqual(result["review_temporal_shaders"], ["temporal_color"])
        self.assertNotIn("private-name", json.dumps(result))

    def test_incomplete_or_occupied_stage_is_reported_without_repairs(self):
        f = self.f
        f.show.par.Gpuindex = par(-1)
        f.show.par.Perfstart = par(False)
        f.show.op = {"render_efficiency": object()}.get
        result = stage.preview(f.root, **f.options)["pr54"]
        self.assertTrue(result["performance_names_occupied"])
        self.assertTrue(result["render_callback_occupied"])
        self.assertFalse(result["gpu_index_configured"])
        self.assertFalse(result["point_controls_present"])
        self.assertEqual(result["review_point_branches"], ["INSTALLATION", "LEFT", "CENTER", "RIGHT"])
        self.assertEqual(result["review_temporal_shaders"], ["temporal_color", "temporal_persistence"])
        self.assertFalse(result["hardware_checked"] or result["renderer_changed"])

    def test_stage_guards_run_before_inventory(self):
        f = self.f
        f.show.op = lambda name: self.fail("Inventory ran before identity checks")
        for change in (dict(expected_profile="3080ti_16gb"), dict(expected_profile="4090"),
                       dict(backup_path=f.wrong), dict(working_name="other-5090.toe")):
            with self.subTest(change=change), self.assertRaises(ValueError):
                stage.preview(f.root, **dict(f.options, **change))
        with patch.object(f.adapter["MOGE2_BRIDGE"].par, "Profile", par("3080ti_16gb")):
            with self.assertRaises(ValueError):
                stage.preview(f.root, **f.options)
