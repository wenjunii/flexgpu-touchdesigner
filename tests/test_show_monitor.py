import json
from pathlib import Path
from types import SimpleNamespace as NS
import unittest
from unittest.mock import Mock, patch

from tests import test_show_rehearsal as rehearsal_tests
from tests.test_compare_rehearsals import rehearsal
from tests.test_show_readiness import healthy
from tools import compare_rehearsals as compare
from touchdesigner import show_monitor as install
from touchdesigner import show_readiness_runtime as ready


def monitor_module():
    namespace = {}
    exec(compile(install._source(), "monitor_runtime", "exec"), namespace)
    return NS(**namespace)


def workload(**changes):
    return dict(dict(source_size=[1024, 567], geometry_size=[512, 284], point_budget=147456,
                     geometry_resolution=384, capture_fps=5, preserve_aspect=True,
                     completion="fog", look_digest="a" * 64), **changes)


def monitored(**changes):
    return rehearsal(**dict(dict(fps=42, gpu_memory_mb=8192, geometry_roundtrip_ms=130,
                                 workload=workload()), **changes))


class ReportTests(unittest.TestCase):
    def test_5090_worker_pairs_require_monitor_same_profile_and_workload(self):
        for provider in ready.BRIDGES:
            with self.subTest(provider=provider):
                guards = dict(expected_profile="5090", expected_provider=provider, require_monitor=True)
                opts = dict(profile="5090", provider=provider)
                a = monitored(**opts)
                b = monitored(**opts, fps=46, geometry_roundtrip_ms=None)
                result = compare.compare(a, b, **guards)
                self.assertEqual(result["expected_provider"], provider)
                self.assertEqual(result["deltas"]["sampled_fps_mean"], 4)
                self.assertNotIn("sampled_geometry_roundtrip_p95_ms", result["deltas"])
                other = monitored(profile="5090", provider=next(p for p in ready.BRIDGES if p != provider))
                wrong_pair = compare.compare(other, other, **guards)
                self.assertFalse(wrong_pair["deltas"])
                self.assertEqual(len(wrong_pair["reasons"]), 2)
                self.assertTrue(all(f"expected {provider}" in reason for reason in wrong_pair["reasons"]))
                for bad in (monitored(provider=provider), rehearsal(**opts),
                            monitored(**opts, workload=workload(look_digest="f" * 64)),
                            monitored(**opts, workload=workload(point_budget=200000)),
                            other):
                    result = compare.compare(a, bad, **guards)
                    self.assertEqual(result["status"], "review_needed")
                    self.assertFalse(result["deltas"])
                old = rehearsal(**opts)
                self.assertFalse(compare.compare(old, old, **guards)["deltas"])

    def test_measures_are_recalculated_and_no_identity_or_prompt_is_saved(self):
        a = monitored(private_prompt="do not expose", preset_name="private preset")
        b = monitored(fps=44, gpu_memory_mb=8100, geometry_roundtrip_ms=124)
        self.assertEqual(a["version"], ready.MONITOR_REPORT_VERSION)
        self.assertNotIn("private", json.dumps(a))
        b.update(sampled_fps_mean=1, sampled_gpu_memory_peak_mb=1, sampled_geometry_roundtrip_p95_ms=1)
        result = compare.compare(a, b, require_monitor=True, expected_profile="3080ti_16gb")
        self.assertEqual(result["status"], "comparable")
        for key, delta in (("sampled_fps_mean", 2), ("sampled_gpu_memory_peak_mb", -92),
                           ("sampled_geometry_roundtrip_p95_ms", -6)):
            self.assertEqual(result["deltas"][key], delta)
        text = "\n".join(compare._text(result))
        self.assertIn("1024x567", text)
        self.assertIn("512x284", text)
        self.assertIn("Peak GPU memory", text)
        self.assertFalse(result["live_visual_acceptance"])

    def test_all_conditions_block_deltas_even_when_provider_change_is_allowed(self):
        a = monitored()
        for key, value in dict(look_digest="b" * 64, source_size=[512, 512], geometry_size=[384, 384],
                               capture_fps=10, point_budget=400000, preserve_aspect=False,
                               geometry_resolution=512, completion="procedural").items():
            with self.subTest(key=key):
                b = monitored(workload=workload(**{key: value}), provider="depth_anything")
                result = compare.compare(a, b, allow_provider_change=True)
                self.assertEqual(result["status"], "review_needed")
                self.assertIn(compare.WORKLOAD[key], " ".join(result["reasons"]))
                self.assertFalse(result["deltas"])
                b["samples"][1]["workload"] = workload()
                self.assertTrue(any("during the run" in reason for reason in compare.summarize(b)["issues"]))
        other = monitored(provider="depth_anything")
        self.assertEqual(compare.compare(a, other, allow_provider_change=True)["comparison"], "provider_ab")

    def test_two_legacy_reports_keep_old_scope_but_cannot_mask_missing_context(self):
        legacy, current = rehearsal(), monitored()
        self.assertEqual(compare.compare(legacy, legacy)["status"], "comparable")
        for a, b in ((legacy, current), (current, legacy), (current, monitored(workload=None)),
                     (current, monitored(workload=workload(source_size=None)))):
            result = compare.compare(a, b)
            self.assertEqual(result["status"], "review_needed")
            self.assertFalse(result["deltas"])
        result = compare.compare(current, monitored(geometry_roundtrip_ms=None, gpu_memory_mb=None), require_monitor=True)
        self.assertEqual(result["status"], "comparable")
        self.assertNotIn("sampled_gpu_memory_peak_mb", result["deltas"])
        self.assertNotIn("sampled_geometry_roundtrip_p95_ms", result["deltas"])

    def test_untrusted_values_are_never_echoed(self):
        for key, bad in (("look_digest", "private"), ("point_budget", True), ("source_size", [0, 0]),
                         ("completion", "private"), ("preserve_aspect", 1), ("extra", "secret")):
            with self.subTest(key=key), self.assertRaises(compare.ReportError) as caught:
                report = monitored()
                report["samples"][0]["workload"][key] = bad
                compare.summarize(report)
            self.assertNotIn("private", str(caught.exception))
        report = monitored(workload=workload(prompt="private"), fps=float("inf"))
        self.assertNotIn("private", json.dumps(report, allow_nan=False))
        self.assertEqual(compare.compare(monitored(), report)["status"], "review_needed")
        report["samples"][0]["fps"] = float("inf")
        with self.assertRaises(compare.ReportError):
            compare.summarize(report)

    def test_recovery_does_not_span_a_look_change(self):
        a = monitored(restart=4.5, recovered=9)
        a["samples"][6]["workload"]["look_digest"] = "c" * 64
        self.assertEqual(compare.summarize(a)["recovery_seconds"], [None])

    def test_hour_fits_bounded_reader(self):
        a = monitored(count=3600, elapsed=3600, fps=60.0, geometry_roundtrip_ms=1499.999)
        self.assertLess(len(json.dumps(a, separators=(",", ":")).encode()), compare.MAX_BYTES)
        self.assertEqual(compare.summarize(a)["sample_count"], 3600)


class Node:
    def __init__(self, **pars):
        self.par = NS(**{k: rehearsal_tests.par(v) for k, v in pars.items()})
        self.nodes = {}

    def op(self, path):
        return self.nodes.get(path)


class MonitorTests(unittest.TestCase):
    def setUp(self):
        self.module = monitor_module()
        self.status = ready.ReadinessMonitor().evaluate(healthy(), 0)
        self.show = Node(**{name: bounds[0] for name, bounds in self.module.LOOK_SPECS["panoramic_wrap"].items()},
                         Surfacefovdegrees=60, Moge2scale=1, Depthanythingscale=1, Lookname="private name")
        self.pipe = Node()
        self.bank = Node()
        self.bank.nodes.update(PERFORMANCE={"fps": rehearsal_tests.par(50.0),
                                            "gpumemused": rehearsal_tests.par(11500),
                                            "totalgpumem": rehearsal_tests.par(16384)},
                               monitor_runtime=NS(module=self.module))
        self.bank.fetch = lambda *_: ready.MONITOR_OWNER
        self.adapter = Node()
        self.raw = NS(width=1024, height=567, cookAbsFrame=10)
        self.adapter.nodes.update({"STREAMDIFFUSION_HOST/RAW_RGB": self.raw,
                                   "MOGE2_BRIDGE": Node(Capturefps=5),
                                   "DEPTH_ANYTHING_GEOMETRY_BRIDGE": Node(Capturefps=5)})
        ops = Node(Programmode="standby")
        ops.fetch = lambda *_: "flexgpu-show-ops/v1"
        self.pipe.nodes.update({"SHOW_CONTROL": self.show, "SHOW_OPS": ops, "SHOW_MONITOR": self.bank,
                                "SOURCES/STREAMDIFFUSION_ADAPTER": self.adapter,
                                "RECONSTRUCTION": Node(Geometryresolution=384, Preservegeometryaspect=True),
                                "RECONSTRUCTION/depth_to_position": NS(width=512, height=284, cookAbsFrame=11),
                                "POINT_RENDER": Node(Maxpoints=147456), "COMPLETION": Node(Mode="fog")})

    def sample(self, **overrides):
        return self.module.sample(self.bank, self.pipe, dict(self.status, **overrides), lambda node: node)

    def test_inputs_measure_the_current_not_the_selected_or_inactive_look(self):
        first = self.sample()
        self.assertEqual(first["program"], "STANDBY")
        self.assertEqual(first["fps"], 50)
        self.assertEqual(first["gpu_memory_mb"], 11500)
        digest = first["workload"]["look_digest"]
        self.assertRegex(digest, r"^[0-9a-f]{64}$")
        self.assertEqual(first["workload"], workload(look_digest=digest))
        self.show.par.Lookname = rehearsal_tests.par("different text")
        self.show.par.Depthanythingscale = rehearsal_tests.par(2)
        self.show.par.Leftwallscale = rehearsal_tests.par(1.8)
        self.assertEqual(first, self.sample())
        self.assertNotEqual(digest, self.sample(provider="depth_anything")["workload"]["look_digest"])
        self.show.par.Fogdensity = rehearsal_tests.par(0.7)
        self.assertNotEqual(digest, self.sample()["workload"]["look_digest"])
        self.assertNotIn("private", json.dumps(first))

    def test_unavailable_is_not_zero_or_a_false_live(self):
        self.raw.cookAbsFrame = -1
        self.show.par.Pointsize = rehearsal_tests.par(float("nan"))
        self.bank.nodes["PERFORMANCE"] = {"fps": rehearsal_tests.par(float("nan"))}
        self.pipe.nodes.pop("SHOW_OPS")
        result = self.sample()
        self.assertIsNone(result["fps"])
        self.assertIsNone(result["gpu_memory_mb"])
        self.assertIsNone(result["workload"]["source_size"])
        self.assertIsNone(result["workload"]["look_digest"])
        lines = self.module.lines(dict(self.status, **result))
        self.assertIn("n/a", lines["performance"])
        self.assertIn("not verified", lines["progress"])
        self.assertEqual(lines["program"], "UNVERIFIED")

    def test_dashboard_uses_the_existing_poll_and_rehearsal(self):
        observer = Mock()
        observer.parent.return_value = self.pipe
        self.pipe.parent = lambda: object()
        table = Mock()
        observer.op.return_value = table
        ready.reset()
        self.addCleanup(ready.reset)
        with patch.object(ready, "observe", return_value=dict(healthy(), geometry_roundtrip_ms=72)), \
                patch.object(ready.time, "monotonic", side_effect=(0, 0.1, 0.2, 1.2, 2.2)):
            ready.start_rehearsal(10)
            ready.tick(observer, passive=lambda node: node, lookup=None, app_seconds=10)
            self.assertIsNone(ready.tick(observer, passive=None, lookup=None, app_seconds=10.1))
            self.show.par.Fogdensity = rehearsal_tests.par(0.7)
            ready.tick(observer, passive=lambda node: node, lookup=None, app_seconds=11)
            result = ready.finish_rehearsal()
        self.assertEqual(table.clear.call_count, 2)
        self.assertEqual(result["version"], ready.MONITOR_REPORT_VERSION)
        self.assertEqual(result["sampled_geometry_roundtrip_p95_ms"], 72)
        self.assertEqual(result["sampled_fps_mean"], 50)
        self.assertNotEqual(*[s["workload"]["look_digest"] for s in result["samples"]])
        self.assertIn("STANDBY", str(table.appendRow.call_args_list))
        self.assertNotIn("private", json.dumps(result))

    def test_5090_sampler_requires_the_installed_profile_and_both_local_bridges(self):
        observer = NS(parent=lambda: self.pipe)
        status = dict(self.status, profile="5090")
        self.show.par.Qualityprofile = rehearsal_tests.par("5090")
        self.show.par.Experience = rehearsal_tests.par("installation")
        self.pipe.nodes["ROLE_BRIDGE"] = Node(Mode="local")
        for name in ready.BRIDGES.values():
            self.adapter.op(name).par.Profile = rehearsal_tests.par("5090")
        self.assertFalse(ready._dashboard(observer, status, lambda node: node))
        self.assertNotIn("workload", status)
        self.bank.fetch = lambda *_: ready.MONITOR_OWNERS["5090"]
        self.assertFalse(ready._dashboard(observer, self.status, None))
        self.assertNotIn("workload", self.status)
        lines = ready._dashboard(observer, status, lambda node: node)
        self.assertEqual(lines["program"], "STANDBY")
        self.assertEqual(status["fps"], 50)
        self.assertEqual(status["workload"]["geometry_size"], [512, 284])
        run = ready.Rehearsal(0, 10)
        run.add(0, status)
        report = run.finish(1)
        self.assertEqual(report["version"], ready.MONITOR_REPORT_VERSION)
        self.assertEqual(report["samples"][0]["profile"], "5090")
        self.adapter.op("DEPTH_ANYTHING_GEOMETRY_BRIDGE").par.Profile = rehearsal_tests.par(install.PROFILE)
        invalid = dict(self.status, profile="5090")
        self.assertIn("unavailable", ready._dashboard(observer, invalid, None)["performance"])
        self.assertIsNone(invalid["workload"])
        self.assertNotIn("fps", invalid)

    def test_inactive_unsupported_or_unowned_bank_cannot_inject_metrics(self):
        observer = NS(parent=lambda: self.pipe)
        for bank in (None, NS(fetch=lambda *_: "elsewhere")):
            self.pipe.nodes["SHOW_MONITOR"] = bank
            self.assertFalse(ready._dashboard(observer, self.status, None))
            self.assertNotIn("workload", self.status)
        self.assertFalse(ready._dashboard(None, {"profile": "4090"}, None))


class InstallerTests(unittest.TestCase):
    def stage(self, profile=install.PROFILE):
        f = rehearsal_tests.InstallerTests.stage(self, profile)
        f.pipe[install.RAW] = f.pipe["OUT_SOURCE_COLOR"] = NS(family="TOP")
        f.dat.text = Path(ready.__file__).read_text(encoding="utf-8")
        f.dat.module = ready
        f.ops["STATUS"] = NS(path=f.observer.path + "/STATUS")
        f.show.nodeX = f.show.nodeY = 0
        if profile == "5090":
            pipe = f.root.op("WORKING_PIPELINE")
            pipe.par = NS(Displaymode=rehearsal_tests.par("single"))
            f.show.par.Displaymode = rehearsal_tests.par("single")
            f.show.par.Completionmode = rehearsal_tests.par("fog")
            f.show.par.Geometryprovider = rehearsal_tests.par("moge2")
            f.pipe["COMPLETION"] = Node(Mode="fog")
            f.pipe["SOURCES/STREAMDIFFUSION_ADAPTER"].par = NS(Geometrysource=rehearsal_tests.par("moge2"))
            f.pipe[install.ADAPTER + "STREAMDIFFUSION_HOST/RAW_RGB"] = NS(family="TOP")
            f.pipe["RECONSTRUCTION/depth_to_position"] = NS(family="TOP")
            checkout = patch.object(install.look_controls, "_checkout", return_value=f.repo)
            checkout.start()
            self.addCleanup(checkout.stop)
        return f

    def test_5090_handoff_plans_five_panels_before_and_after_readiness_without_writes(self):
        f = self.stage("5090")
        original = f.dat.text
        with patch.object(install.rp, "_ensure") as create, patch.object(install, "_pending") as module_read, \
                patch.object(install, "_bridge_plan") as timing:
            for exists in (False, True):
                with self.subTest(readiness=exists), patch.dict(f.pipe, {install.ready.NODE: f.observer if exists else None}):
                    plan = install.preview_5090_handoff(f.root, **f.options)
                    self.assertEqual(plan["readiness"]["action"], "refresh_existing" if exists else "add_readiness_tab")
                    self.assertEqual(plan["show_ops"]["action"], "add_show_ops")
                    self.assertEqual(plan["rehearsal"]["action"],
                                     "add_rehearsal_tab" if exists else "add_rehearsal_after_readiness")
                    self.assertEqual(plan["show_looks"]["action"], "add_show_looks")
                    self.assertEqual(plan["show_monitor"]["action"],
                                     "add_show_monitor" if exists else "add_show_monitor_after_readiness")
                    self.assertEqual(plan["show_monitor"]["profile"], "5090")
                    self.assertEqual(plan["timing_upgrade"], "deferred")
                    self.assertEqual(plan["worker_candidates"]["status"], "deferred")
                    self.assertEqual(plan["comparison"], dict(expected_profile="5090", require_monitor=True,
                                                              allow_provider_change=False, report_version=ready.MONITOR_REPORT_VERSION))
                    for flag in ("saved", "applied", "bridges_changed", "look_files_changed", "launcher_changed",
                                 "worker_environments_changed", "models_started", "projector_mapping_changed",
                                 "live_visual_acceptance"):
                        self.assertIs(plan[flag], False)
                    if not exists:
                        with self.assertRaisesRegex(ValueError, "verify Show Readiness"):
                            install.install(f.root, **f.options)
            create.assert_not_called()
            module_read.assert_not_called()
            timing.assert_not_called()
        self.assertEqual(f.dat.text, original)
        self.assertEqual(f.show.customPages, [])
        self.assertFalse((f.repo / "runtime").exists())

    def test_5090_handoff_rejects_cross_machine_incomplete_or_custom_stages(self):
        f = self.stage("5090")
        with patch.object(install.rp, "_ensure") as create:
            for change in (dict(expected_profile=install.PROFILE), dict(expected_profile="4090"),
                           dict(working_name="other-5090.toe"), dict(backup_path=f.wrong),
                           dict(backup_path=f.repo / "projects" / f.project.name)):
                with self.subTest(change=change), self.assertRaises(ValueError):
                    install.preview_5090_handoff(f.root, **dict(f.options, **change))
            with self.assertRaisesRegex(ValueError, "tag does not match"):
                install.install(f.root, working_name=f.project.name, backup_path=f.options["backup_path"])
            for name in install.ready.GEOMETRY_BRIDGES:
                with patch.object(f.adapter[name].par, "Profile", rehearsal_tests.par(install.PROFILE)), \
                        self.assertRaisesRegex(ValueError, name):
                    install.preview_5090_handoff(f.root, **f.options)
            for top in (install.RAW, "OUT_SOURCE_COLOR", "RECONSTRUCTION/depth_to_position"):
                with patch.dict(f.pipe, {top: None}), self.assertRaisesRegex(ValueError, "preview TOP"):
                    install.preview_5090_handoff(f.root, **f.options)
            with patch.dict(f.pipe, {install.NODE: NS(fetch=lambda *_: install.OWNER)}), \
                    self.assertRaisesRegex(RuntimeError, "unrecognized"):
                install.preview_5090_handoff(f.root, **f.options)
            with patch.object(f.dat, "par", NS(file=rehearsal_tests.par("linked.py")), create=True), \
                    self.assertRaisesRegex(ValueError, "external"):
                install.preview_5090_handoff(f.root, **f.options)
            f.dat.text = f.dat.text.replace("\n", "\r\n")
            self.assertFalse(install.preview_5090_handoff(f.root, **f.options)["show_monitor"]["refresh_readiness"])
            f.dat.text = "private edit"
            with self.assertRaisesRegex(ValueError, "Unrecognized Readiness"):
                install.preview_5090_handoff(f.root, **f.options)
            create.assert_not_called()
        self.assertEqual(f.dat.text, "private edit")

    def test_preview_verifies_links_target_rollback_and_collisions(self):
        f = self.stage()
        with patch.object(install.rp, "_ensure") as writer:
            receipt = install.preview_install(f.root, **f.options)
            self.assertFalse(receipt["opened"] or receipt["applied"] or receipt["saved"])
            for name in (install.RAW, "OUT_SOURCE_COLOR", "OUT_INSTALLATION", "OUT_TRIPLE_WRAP_LEFT"):
                with patch.dict(f.pipe, {name: None}), self.assertRaises(ValueError):
                    install.install(f.root, **f.options)
            with patch.dict(f.pipe, {install.NODE: object()}), self.assertRaises(RuntimeError):
                install.install(f.root, **f.options)
            with self.assertRaises(ValueError):
                install.install(f.root, **dict(f.options, backup_path=f.wrong))
            with patch.object(f.show.par, "Qualityprofile", rehearsal_tests.par("5090")), self.assertRaises(ValueError):
                install.install(f.root, **f.options)
            with patch.object(ready, "_rehearsal", object()), self.assertRaises(RuntimeError):
                install.install(f.root, **f.options)
            f.dat.text = "local modifications"
            with self.assertRaisesRegex(ValueError, "Unrecognized"):
                install.install(f.root, **f.options)
            writer.assert_not_called()

    def test_simulated_install_and_open_close_without_show_ops_takes(self):
        for profile in (install.PROFILE, "5090"):
            with self.subTest(profile=profile):
                self._install_and_check(profile)

    def _install_and_check(self, profile):
        f = self.stage(profile)
        built = {}
        storage = {}

        def ensure(parent, kind, name, report):
            node = NS(name=name, path=parent.path + "/" + name, viewer=True, parent=lambda: parent,
                      op=built.get, module=monitor_module() if name == "monitor_runtime" else None,
                      store=storage.__setitem__, fetch=storage.get, openViewer=Mock(), closeViewer=Mock())
            built[name] = node
            return node

        def parameter(node, key, value):
            setattr(node, key, value)
            return True

        with patch.object(install.rp, "_ensure", side_effect=ensure), \
                patch.object(install.rp, "_set", side_effect=parameter), \
                patch.object(install.rp, "_expr", side_effect=parameter), \
                patch.object(install.rp, "_page"), patch.object(install.rp, "_custom") as custom:
            result = install.install(f.root, **f.options)
            self.assertEqual({args.args[3] for args in custom.call_args_list}, set(install.BUTTONS))
        self.assertFalse(result["opened"] or result["routes_changed"] or result["saved"])
        self.assertEqual(result["profile"], profile)
        self.assertEqual(storage["managed_owner"], ready.MONITOR_OWNERS[profile])
        panel = built["DASHBOARD"]
        panel.openViewer.assert_not_called()
        self.assertFalse(panel.viewer)
        self.assertTrue(built["GENERATOR"].top.endswith("/OUT_RAW"))
        self.assertTrue(built["REFERENCE"].top.endswith("/OUT_SOURCE_COLOR"))
        scope = {"parent": lambda: built[install.NODE], "project": f.project}
        exec(compile(built["monitor_pulses"].text, "monitor_pulses", "exec"), scope)
        pipe = f.root.op("WORKING_PIPELINE")
        f.pipe["SHOW_READINESS/readiness_runtime"] = f.dat
        scope["onPulse"](NS(name="Opslive", owner=f.show))
        panel.openViewer.assert_not_called()
        scope["onPulse"](NS(name="Monopen", owner=f.show))
        panel.openViewer.assert_called_once_with(unique=False, borders=True)
        scope["onPulse"](NS(name="Monclose", owner=f.show))
        panel.closeViewer.assert_called_once_with()
        if profile == "5090":
            with patch.object(f.adapter["MOGE2_BRIDGE"].par, "Profile", rehearsal_tests.par(install.PROFILE)), \
                    self.assertRaises(RuntimeError):
                scope["onPulse"](NS(name="Monopen", owner=f.show))
            bank = built[install.NODE]
            f.pipe[install.NODE] = bank
            page = NS(name=install.PAGE)
            f.show.customPages.append(page)
            for name in install.BUTTONS:
                setattr(f.show.par, name, NS(page=page))
            self.assertEqual(install.preview_5090_handoff(f.root, **f.options)["show_monitor"]["action"],
                             "review_existing")
            with self.assertRaisesRegex(RuntimeError, "refusing to replace"):
                install.install(f.root, **f.options)
        f.project.name = f.wrong.name
        with self.assertRaises(RuntimeError):
            scope["onPulse"](NS(name="Monopen", owner=f.show))

        for mode, names in ready.WALLS.items():
            pipe.par = NS(Displaymode=rehearsal_tests.par(mode))
            paths = [eval(built[side].top, {"op": lambda path: pipe}) for side in ("LEFT", "CENTER", "RIGHT")]
            clean = [path.rsplit("/", 1)[1] for path in paths if path]
            self.assertEqual(clean, list(names))
            if mode == "single":
                self.assertEqual(paths, ["", pipe.path + "/OUT_INSTALLATION", ""])
        for node in built.values():
            if node.name.endswith("_TEXT"):
                compile(node.text, node.name, "eval")

    def test_timing_upgrade_optional_stopped_only_and_no_writes_on_mixed_sources(self):
        for profile in (install.PROFILE, "5090"):
            with self.subTest(profile=profile):
                self._check_timing(profile)

    def _check_timing(self, profile):
        f = self.stage(profile)
        f.root.op = {"WORKING_PIPELINE": f.root.op("WORKING_PIPELINE"),
                     "WORKING_PIPELINE/SHOW_READINESS": f.observer}.get
        hint = "_EMBEDDED_FLEXGPU_SRC = %r" % str(f.repo / "src")
        current = hint + "\nversion = 2\n"
        old = hint + "\nversion = 1\n"
        digest = install._digest('_EMBEDDED_FLEXGPU_SRC = ""\nversion = 1\n')
        dats = []
        for name in install.ready.GEOMETRY_BRIDGES:
            dat = NS(text=old, family="DAT", module=NS(status=lambda: {"state": "disabled"}))
            node = Node(Enabled=False, Resultvalid=False, Profile=profile)
            node.nodes["bridge_runtime"] = dat
            f.pipe[install.ADAPTER + name] = node
            dats.append(dat)
        with patch.object(install.rp, "_moge2_runtime_source", return_value=current), \
                patch.object(install, "BRIDGE_DIGEST", digest):
            preview = install.upgrade_timing(f.root, **f.options)
            self.assertEqual(preview["status"], "preview")
            self.assertEqual(preview["profile"], profile)
            self.assertEqual([d.text for d in dats], [old, old])
            node.par.Enabled = rehearsal_tests.par(True)
            with self.assertRaisesRegex(ValueError, "disabled"):
                install.upgrade_timing(f.root, apply=True, **f.options)
            node.par.Enabled = rehearsal_tests.par(False)
            dat.text = "user changes"
            with self.assertRaisesRegex(ValueError, "Unrecognized"):
                install.upgrade_timing(f.root, apply=True, **f.options)
            self.assertEqual(dats[0].text, old)
            dat.text = old
            install.upgrade_timing(f.root, apply=True, **f.options)
            self.assertEqual([d.text for d in dats], [current, current])
            self.assertEqual(install.upgrade_timing(f.root, **f.options)["bridges"], [])
