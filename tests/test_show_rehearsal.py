import json
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from touchdesigner import show_readiness as readiness
from touchdesigner import show_readiness_runtime as runtime
from touchdesigner import show_rehearsal as controls


ROOT = "/project1/flexgpu"
SCOPE = ROOT + "/WORKING_PIPELINE"


def par(value):
    return SimpleNamespace(eval=lambda: value)


def sample(code="live", **overrides):
    return dict(dict(code=code, profile="3080ti_16gb", provider="moge2", display_mode="panoramic_wrap",
                     wall_size=(1920, 1080), frame_time_ms=17.0, geometry_age_ms=52.0, frame_id=42,
                     output_advancing=code in runtime.LIVE_CODES), **overrides)


class EventTests(unittest.TestCase):
    def test_report_pairs_restart_marks_with_subsequent_observations(self):
        rehearsal = runtime.Rehearsal(10, 120)
        rehearsal.add(10, sample(private_prompt="do not serialize"))
        rehearsal.mark(10.5, "standby_taken")
        rehearsal.add(11, sample("geometry_stale", geometry_age_ms=1500))
        rehearsal.mark(11.4, "worker_restarted")
        rehearsal.add(12, sample("geometry_not_advancing"))
        rehearsal.add(13, sample("live_aux_check"))
        rehearsal.mark(13.2, "returned_live")
        report = rehearsal.finish(14)

        self.assertEqual(report["sample_count"], 4)
        self.assertEqual(report["observed_live_samples"], 2)
        self.assertEqual(report["geometry_stale_samples"], 1)
        self.assertEqual(report["sampled_geometry_age_p95_ms"], 1500)
        self.assertEqual(report["samples"][0]["wall_size"], (1920, 1080))
        self.assertEqual([e["kind"] for e in report["events"]],
                         ["standby_taken", "worker_restarted", "returned_live"])
        self.assertEqual(report["worker_recoveries"], [dict(
            marker_elapsed_s=1.4, observed_live_elapsed_s=3, seconds_to_observed_live=1.6)])
        self.assertNotIn("private_prompt", json.dumps(report))
        self.assertFalse(report["live_visual_acceptance"])

    def test_recovery_does_not_cross_a_restart_or_setting_change(self):
        for changed in ({"provider": "depth_anything"}, {"display_mode": "single"},
                        {"wall_size": (1280, 720)}, {"profile": "5090"}):
            with self.subTest(changed=changed):
                rehearsal = runtime.Rehearsal(0, 120)
                rehearsal.add(0, sample("geometry_stale"))
                rehearsal.mark(0.1, "worker_restarted")
                rehearsal.mark(0.9, "worker_restarted")
                rehearsal.add(1, sample("geometry_wait", **changed))
                rehearsal.add(2, sample())
                recoveries = rehearsal.finish(3)["worker_recoveries"]
                self.assertEqual([r["seconds_to_observed_live"] for r in recoveries], [None, None])

    def test_no_recovery_estimate_with_no_recent_configuration_sample(self):
        rehearsal = runtime.Rehearsal(0, 120)
        rehearsal.add(0, sample("geometry_stale"))
        rehearsal.mark(5, "worker_restarted")
        rehearsal.add(6, sample())
        self.assertIsNone(rehearsal.finish(7)["worker_recoveries"][0]["seconds_to_observed_live"])

    def test_events_are_bounded_typed_and_only_recorded_during_the_window(self):
        rehearsal = runtime.Rehearsal(0, 10)
        with self.assertRaises(ValueError):
            rehearsal.mark(1, "arbitrary note")
        for _ in range(runtime.MAX_EVENTS):
            rehearsal.mark(1, "issue")
        with self.assertRaisesRegex(RuntimeError, "limit"):
            rehearsal.mark(2, "issue")
        with self.assertRaisesRegex(RuntimeError, "closed"):
            rehearsal.mark(10, "issue")
        self.assertEqual(len(rehearsal.finish(10)["events"]), runtime.MAX_EVENTS)


class PulseTests(unittest.TestCase):
    def setUp(self):
        runtime.reset()
        self.addCleanup(runtime.reset)
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.repo = Path(folder.name).resolve()
        self.project = self.repo / "projects"
        self.project.mkdir()

    def pulse(self, name, **overrides):
        options = dict(repo=self.repo, project_folder=self.project, profile="3080ti_16gb")
        return runtime.rehearsal_pulse(name, **dict(options, **overrides))

    def test_only_explicit_actions_write_and_export_uses_new_local_json(self):
        with patch.object(runtime.time, "monotonic", return_value=0):
            self.assertIsNone(self.pulse("Opslive"))
            self.assertEqual(self.pulse("Rehmark", kind="issue")["status"], "not_applied")
            self.assertEqual(self.pulse("Rehstart", profile="5090", duration=120)["status"], "not_applied")
            self.assertEqual(self.pulse("Rehstart", project_folder=self.repo, duration=120)["status"], "not_applied")
            self.assertEqual(self.pulse("Rehstart", duration=True)["status"], "not_applied")
            self.assertFalse(runtime.rehearsal_pending())
            self.assertEqual(self.pulse("Rehstart", duration=120)["status"], "sampling")
            self.assertEqual(self.pulse("Rehstart", duration=2)["status"], "not_applied")
            self.assertIn("Recording 0/120", runtime.rehearsal_readout(0))
        runtime._rehearsal.add(0, sample())
        with patch.object(runtime.time, "monotonic", return_value=3):
            self.assertEqual(self.pulse("Rehmark", kind="issue"), dict(kind="issue", elapsed_s=3))
            self.assertFalse((self.repo / "runtime").exists())
            result = self.pulse("Rehexport")
        self.assertFalse(runtime.rehearsal_pending())
        path = Path(result["report"])
        self.assertEqual(path.parent, self.repo / runtime.REHEARSAL_REPORTS)
        self.assertRegex(path.name, r"^rehearsal-3080-\d{8}T\d{6}Z-[0-9a-f]{8}\.json$")
        self.assertIn(path.name, runtime.rehearsal_readout(4))
        raw = path.read_text(encoding="utf-8")
        report = json.loads(raw)
        self.assertNotIn("projects", raw)
        self.assertEqual(report["events"], [dict(kind="issue", elapsed_s=3)])
        self.assertEqual(report["sample_count"], 1)
        runtime.reset()
        self.assertTrue(runtime.rehearsal_readout(5).startswith("Idle"))

    def test_expiration_and_io_failure_keep_the_run_for_export_retry(self):
        with patch.object(runtime.time, "monotonic", return_value=0):
            self.pulse("Rehstart", duration=2)
        runtime._rehearsal.add(0, sample("geometry_stale"))
        with patch.object(runtime.time, "monotonic", return_value=3):
            self.assertIn("Sampling ended", runtime.rehearsal_readout(0))
            self.assertEqual(self.pulse("Rehmark", kind="issue")["status"], "not_applied")
            with patch.object(Path, "open", side_effect=PermissionError("private path")):
                self.assertEqual(self.pulse("Rehexport")["status"], "not_applied")
            self.assertTrue(runtime.rehearsal_pending())
            self.assertIn("report retained", runtime.rehearsal_readout(0))
            self.assertNotIn("private path", runtime.rehearsal_readout(0))
            result = self.pulse("Rehexport")
        with Path(result["report"]).open(encoding="utf-8") as handle:
            report = json.load(handle)
        self.assertEqual(report["elapsed_s"], 2)
        self.assertEqual(report["geometry_stale_samples"], 1)

    def test_report_never_overwrites_or_consumes_an_existing_run_on_bad_path(self):
        target = self.repo / "runtime" / "used.json"
        target.parent.mkdir()
        target.write_text("keep", encoding="utf-8")
        runtime.start_rehearsal()
        for path in (target, self.project / "wrong.json", self.repo / "runtime/../wrong.json"):
            with self.assertRaises(ValueError):
                runtime.export_rehearsal(path, self.repo)
        self.assertEqual(target.read_text(encoding="utf-8"), "keep")
        self.assertTrue(runtime.rehearsal_pending())

    def test_5090_buttons_require_explicit_binding_and_export_a_separate_report(self):
        options = dict(profile="5090", expected_profile="5090", project_name="show-stage-local-5090.1.toe")
        with patch.object(runtime.time, "monotonic", return_value=0):
            for invalid in (
                dict(expected_profile="3080ti_16gb"), dict(profile="3080ti_16gb"),
                dict(project_name=None), dict(project_name="show-local-3080.toe"),
                dict(project_name="show-3080-5090.toe"), dict(project_folder=self.repo),
            ):
                with self.subTest(invalid=invalid):
                    self.assertEqual(self.pulse("Rehstart", duration=15, **dict(options, **invalid))["status"],
                                     "not_applied")
                    self.assertFalse(runtime.rehearsal_pending())
            self.assertEqual(self.pulse("Rehstart", duration=15, **options)["status"], "sampling")
        runtime._rehearsal.add(0, sample(profile="5090"))
        with patch.object(runtime.time, "monotonic", return_value=3):
            self.assertEqual(self.pulse("Rehmark", kind="issue", **options)["kind"], "issue")
            self.assertFalse((self.repo / "runtime").exists())
            result = self.pulse("Rehexport", **options)
        report = Path(result["report"])
        self.assertEqual(report.parent, self.repo / runtime.REHEARSAL_REPORTS)
        self.assertRegex(report.name, r"^rehearsal-5090-\d{8}T\d{6}Z-[0-9a-f]{8}\.json$")
        self.assertEqual(json.loads(report.read_text(encoding="utf-8"))["samples"][0]["profile"], "5090")


class InstallerTests(unittest.TestCase):
    def stage(self, profile="3080ti_16gb"):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        repo = Path(temp.name).resolve()
        folder = repo / "projects"
        folder.mkdir()
        tag = runtime.REHEARSAL_MACHINE_TAGS[profile]
        stage = folder / f"FlexShow-rehearsal-stage-local-{tag}.toe"
        backup = folder / f"FlexShow-accepted-local-{tag}.toe"
        wrong = folder / f"FlexShow-other-local-{'5090' if tag == '3080' else '3080'}.toe"
        for path in (stage, backup, wrong):
            path.write_bytes(bytes(1024))
        project = SimpleNamespace(name=stage.name, folder=str(folder))
        observer_path = SCOPE + "/" + readiness.NODE
        dat = SimpleNamespace(path=observer_path + "/readiness_runtime", family="DAT",
                              text="v1", module=SimpleNamespace(_rehearsal=None))
        ops = {"readiness_runtime": dat, "readiness_callbacks": object(), "STATUS": object()}
        observer = SimpleNamespace(path=observer_path, op=ops.get, fetch=lambda *_: readiness.OWNER)
        show = SimpleNamespace(path=SCOPE + "/SHOW_CONTROL", customPages=[], par=SimpleNamespace(
            Qualityprofile=par(profile), Experience=par("installation"), Wallwidth=par(1920), Wallheight=par(1080)))
        adapter = dict({name: SimpleNamespace(par=SimpleNamespace(Profile=par(profile)))
                        for name in readiness.GEOMETRY_BRIDGES}, STREAMDIFFUSION_HOST=object())
        role = SimpleNamespace(par=SimpleNamespace(Mode=par("local")))
        pipe = {"SHOW_CONTROL": show, readiness.NODE: observer, "ROLE_BRIDGE": role,
                "SOURCES/STREAMDIFFUSION_ADAPTER": SimpleNamespace(op=adapter.get)}
        for surface in controls.ops.SURFACES:
            for name in controls.ops.live_routes(surface):
                pipe[name] = SimpleNamespace(family="TOP")
        root = SimpleNamespace(path=ROOT, op={"WORKING_PIPELINE": SimpleNamespace(path=SCOPE, op=pipe.get)}.get)
        for mock in (patch.object(controls, "_checkout", return_value=repo),
                     patch.object(controls.rp, "_symbol", return_value=project)):
            mock.start()
            self.addCleanup(mock.stop)
        options = dict(backup_path=backup, working_name=stage.name)
        if profile != "3080ti_16gb":
            options["expected_profile"] = profile
        return SimpleNamespace(root=root, dat=dat, show=show, role=role, wrong=wrong, ops=ops,
                               observer=observer, project=project, repo=repo, pipe=pipe, adapter=adapter,
                               options=options)

    def test_preview_is_read_only_and_refuses_unowned_or_wrong_stage(self):
        f = self.stage()
        with patch.object(controls.rp, "_ensure") as write:
            result = controls.preview_install(f.root, **f.options)
            self.assertEqual(result["buttons"], 3)
            self.assertEqual(result["profile"], "3080ti_16gb")
            self.assertEqual(result["action"], "add_rehearsal_tab")
            self.assertFalse(result["applied"])
            self.assertEqual(f.dat.text, "v1")
            with self.assertRaises(ValueError):
                controls.preview_install(f.root, **dict(f.options, backup_path=f.wrong))
            with self.assertRaises(ValueError):
                controls.install(f.root, **dict(f.options, working_name="other-local-3080.toe"))
            with patch.object(f.show.par, "Qualityprofile", par("5090")):
                with self.assertRaises(ValueError):
                    controls.install(f.root, **f.options)
            with patch.object(f.role.par, "Mode", par("send_tcp")):
                with self.assertRaisesRegex(ValueError, "local installation"):
                    controls.install(f.root, **f.options)
            with patch.dict(f.ops, {"STATUS": None}):
                with self.assertRaisesRegex(ValueError, "verify Show Readiness"):
                    controls.install(f.root, **f.options)
            f.show.customPages.append(SimpleNamespace(name=controls.PAGE))
            with self.assertRaisesRegex(RuntimeError, "user owned"):
                controls.install(f.root, **f.options)
            write.assert_not_called()

    def test_install_does_not_discard_an_active_v1_capture(self):
        f = self.stage()
        f.dat.module._rehearsal = object()
        with patch.object(controls.rp, "_ensure") as write:
            with self.assertRaisesRegex(RuntimeError, "Finish and export"):
                controls.install(f.root, **f.options)
            write.assert_not_called()

    def test_5090_handoff_previews_all_three_and_keeps_environments_deferred(self):
        f = self.stage("5090")
        with patch.object(controls.rp, "_ensure") as build:
            result = controls.preview_5090_handoff(f.root, **f.options)
            self.assertEqual(result["readiness"]["action"], "refresh_existing")
            self.assertEqual(result["show_ops"]["action"], "add_show_ops")
            self.assertEqual(len(result["show_ops"]["outputs"]), 4)
            self.assertEqual(result["rehearsal"]["action"], "add_rehearsal_tab")
            self.assertEqual(result["worker_candidates"], dict(status="deferred", providers=("moge2", "depth_anything"),
                                                               installed=False, audited=False, activated=False))
            for flag in ("applied", "saved", "models_started", "projector_mapping_changed", "live_visual_acceptance",
                         "launcher_changed", "worker_environments_changed"):
                self.assertIs(result[flag], False)
            with patch.dict(f.pipe, {readiness.NODE: None}):
                first = controls.preview_5090_handoff(f.root, **f.options)
                self.assertEqual(first["readiness"]["action"], "add_readiness_tab")
                self.assertEqual(first["rehearsal"]["action"], "add_rehearsal_after_readiness")
                with self.assertRaisesRegex(ValueError, "verify Show Readiness"):
                    controls.install(f.root, **f.options)
            self.assertEqual(f.dat.text, "v1")
            self.assertEqual(f.show.customPages, [])
            build.assert_not_called()

    def test_5090_handoff_refuses_wrong_machine_and_existing_user_controls_before_any_install(self):
        f = self.stage("5090")
        with patch.object(controls.rp, "_ensure") as build:
            with self.assertRaisesRegex(ValueError, "explicit 5090"):
                controls.preview_5090_handoff(f.root, **dict(f.options, expected_profile="3080ti_16gb"))
            with self.assertRaises(ValueError):
                controls.preview_5090_handoff(f.root, **dict(f.options, backup_path=f.wrong))
            with self.assertRaises(ValueError):
                controls.preview_5090_handoff(f.root, **dict(f.options, working_name="other-5090.toe"))
            bridge = f.adapter[readiness.GEOMETRY_BRIDGES[0]]
            with patch.object(bridge.par, "Profile", par("3080ti_16gb")):
                with self.assertRaisesRegex(ValueError, readiness.GEOMETRY_BRIDGES[0]):
                    controls.preview_5090_handoff(f.root, **f.options)
            f.show.customPages.append(SimpleNamespace(name=controls.PAGE))
            with self.assertRaisesRegex(RuntimeError, "user owned"):
                controls.preview_5090_handoff(f.root, **f.options)
            build.assert_not_called()

    def test_install_only_adds_the_owned_page_and_its_pulse_handler(self):
        for profile in ("3080ti_16gb", "5090"):
            with self.subTest(profile=profile):
                self._assert_install_only_adds_owned_controls(profile)

    def _assert_install_only_adds_owned_controls(self, profile):
        f = self.stage(profile)
        f.dat.module = runtime
        callback = Mock(text="")
        new = SimpleNamespace(readOnly=False, menuNames=list(runtime.EVENTS))
        with patch.object(controls.rp, "_ensure", return_value=callback) as ensure, \
                patch.object(controls.rp, "_page") as page, \
                patch.object(controls.rp, "_custom", return_value=new) as custom, \
                patch.object(controls.rp, "_expr", return_value=True), \
                patch.object(controls.rp, "_set", return_value=True) as setting:
            result = controls.install(f.root, **f.options)
        ensure.assert_called_once()
        self.assertEqual(ensure.call_args.args[:3], (f.observer, "parameterexecuteDAT", controls.PULSES))
        page.assert_called_once_with(f.show, controls.PAGE)
        self.assertEqual({c.args[3] for c in custom.call_args_list}, set(controls.PARAMS))
        self.assertEqual(setting.call_args_list[0].args, (callback, "active", False))
        self.assertEqual(setting.call_args_list[-1].args, (callback, "active", True))
        self.assertTrue(new.readOnly)
        self.assertFalse(result["routes_changed"])
        self.assertFalse(result["saved"])
        self.assertFalse(result["models_started"])
        self.assertEqual(result["profile"], profile)

        stub = Mock()
        env = dict(op={f.dat.path: SimpleNamespace(module=stub)}.get, project=f.project)
        exec(compile(callback.text, controls.PULSES, "exec"), env)
        f.show.par.Rehseconds = par(42)
        f.show.par.Rehevent = par("worker_restarted")
        for name, duration, kind in (("Rehstart", 42, None), ("Rehmark", None, "worker_restarted"),
                                     ("Rehexport", None, None)):
            env["onPulse"](SimpleNamespace(name=name, owner=f.show))
            stub.rehearsal_pulse.assert_called_with(name, repo=str(f.repo), project_folder=f.project.folder,
                                                  profile=profile, expected_profile=profile,
                                                  project_name=f.project.name, duration=duration, kind=kind)
        env["onPulse"](SimpleNamespace(name="Opsstandby"))
        self.assertEqual(stub.rehearsal_pulse.call_count, 3)


if __name__ == "__main__":
    unittest.main()
