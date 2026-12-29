import json
from pathlib import Path
import queue
import subprocess
from types import SimpleNamespace as NS
import unittest
from unittest.mock import Mock, patch

from tests import test_show_rehearsal as stages
from tests.test_show_monitor import monitored, Node, workload
from tests.test_show_readiness import advance, healthy
from tools import compare_rehearsals as compare
from touchdesigner import show_performance as install
from touchdesigner import show_performance_runtime as perf
from touchdesigner import show_readiness_runtime as ready


GPU = "0, NVIDIA GeForce RTX 3080 Ti Laptop GPU, 14000, 16384, 98, 86.6, Active, Not Active"


def generator():
    node = Node(Streamactive=True, Pausestream=False, Status="12.911 fps, private-server")
    node.family = "COMP"
    slot = Node()
    slot.children = [node]
    slot.nodes["gen"] = node
    node.parent = lambda: slot
    node.op = Mock(side_effect=AssertionError("Generator internals are private"))
    host = Node(Source="slot", Payload="gen")
    host.nodes["PAYLOAD_SLOT"] = slot
    host.fetch = lambda *args: False
    return host, node


class MeasurementTests(unittest.TestCase):
    def test_device_selection_and_partial_driver_data(self):
        self.assertEqual(perf.parse_gpu(GPU, 1), {})
        self.assertEqual(perf.parse_gpu(GPU.replace("3080", "5090"), 0), {})
        self.assertEqual(perf.parse_gpu(GPU + "\n" + GPU, 0), {})
        data = perf.parse_gpu(GPU, 0)
        self.assertTrue(perf.thermal(data))
        self.assertEqual(data["gpu_temp_c"], 86.6)
        partial = perf.parse_gpu(GPU.replace("Active,", "[N/A],").replace("86.6", "nan")
                                 .replace("98,", "101,").replace("14000", "18000"), 0)
        self.assertIsNone(perf.thermal(partial))
        for name in ("gpu_used_mb", "gpu_util_pct", "gpu_temp_c"):
            self.assertIsNone(partial[name])
        self.assertFalse(perf.thermal(dict(sw_thermal=False, hw_thermal=False)))
        self.assertTrue(perf.thermal(dict(sw_thermal=None, hw_thermal=True)))

    def test_probe_never_blocks_or_reuses_stale_results(self):
        probe = perf.GpuProbe()
        with patch.object(perf.threading, "Thread") as thread:
            self.assertEqual(probe.sample("test", 0, 0), {})
            self.assertEqual(probe.sample("test", 0, 1), {})
            thread.assert_called_once()
            thread.return_value.start.assert_called_once()
            for token, index, now in (("test", 0, 5), ("other", 0, 6), ("other", 1, 7)):
                probe.pending[-1].put_nowait({"gpu_temp_c": 86.6})
                self.assertEqual(probe.sample(token, index, now), {})
            probe.pending[-1].put_nowait({"gpu_temp_c": 86.6})
            self.assertEqual(probe.sample("other", 1, 8), {"gpu_temp_c": 86.6})
        q = queue.Queue()
        with patch.object(perf, "query_gpu", side_effect=subprocess.TimeoutExpired("ignored", 1)):
            perf._query_once(0, q)
        self.assertEqual(q.get_nowait(), {})

    def test_generator_reports_not_caps_or_cached_paused_values(self):
        host, node = generator()
        fps = lambda: perf.generator_fps(host, ready._par)
        self.assertEqual(fps(), 12.911)
        node.par.Pausestream = stages.par(True)
        self.assertIsNone(fps())
        node.par.Pausestream = stages.par(False)
        for status in ("Limit 30fps", "offline", "-1 fps", "42 fpsXYZ", None):
            node.par.Status = stages.par(status)
            self.assertIsNone(fps())
        node.par.Status = stages.par("44 FPS")
        host.par.Payload = stages.par("../other")
        self.assertIsNone(fps())
        host.par.Payload = stages.par("")
        self.assertEqual(fps(), 44)
        host.fetch = lambda *_: True
        self.assertIsNone(fps())
        node.op.assert_not_called()

    def test_geometry_uses_acceptance_counters_and_resets(self):
        data = healthy()
        rate = perf.GeometryRate()
        self.assertIsNone(rate.sample(data, 10, 0))
        self.assertEqual(rate.sample(advance(data), 13, 1.5), 2)
        self.assertEqual(rate.sample(data, 13, 2.5), 0)
        self.assertIsNone(rate.sample(data, 0, 3.5))
        data.update(provider="depth_anything", show_provider="depth_anything")
        self.assertIsNone(rate.sample(data, 123, 4.5))
        self.assertIsNone(rate.sample(data, 124, 10))
        self.assertIsNone(rate.sample(dict(data, fresh_result=False), 125, 11))
        self.assertIsNone(rate.sample(data, 126, 12))
        self.assertIsNone(rate.sample(dict(data, epoch="changed"), 131, 13))

    def test_suggestions_prioritize_thermal_and_do_not_claim_a_cause(self):
        row = dict(perf.parse_gpu(GPU, 0), fps=15, geometry_hz=2, generator_fps=10,
                   code="live", workload=workload())
        self.assertIn("Thermal", perf.lines(row, 30)["warning"])
        row.update(sw_thermal=False, gpu_used_mb=16000)
        self.assertIn("VRAM", perf.advice(row, 30)[0])
        row.update(gpu_used_mb=11000)
        self.assertIn("GPU load", perf.advice(row, 30)[0])
        row.update(gpu_util_pct=40)
        self.assertIn("Geometry", perf.advice(row, 30)[0])
        row.update(generator_fps=1)
        self.assertIn("Generator", perf.advice(row, 30)[0])
        row.update(geometry_hz=5, generator_fps=11)
        self.assertIn("TD below", perf.advice(row, 30)[0])
        row.update(fps=32, sw_thermal=None)
        self.assertIn("Partial", perf.advice(row, 30)[0])
        self.assertIn("n/a", perf.lines(row, 30)["thermal"])


def diagnostic(**options):
    report = monitored(**options)
    report.update(performance_version=perf.VERSION, performance={"gpu_temp_peak_c": 1})
    for row in report["samples"]:
        row.update(perf.parse_gpu(GPU, 0), generator_fps=12.911, geometry_hz=4.95)
    return report


class ComparisonTests(unittest.TestCase):
    def test_deltas_are_recomputed_and_require_comparable_evidence(self):
        a, b = diagnostic(), diagnostic()
        for row in b["samples"]:
            row.update(gpu_temp_c=79, sw_thermal=False, generator_fps=15)
        result = compare.compare(a, b)
        self.assertEqual(result["status"], "comparable")
        self.assertEqual(result["deltas"]["thermal_active_pct"], -100)
        self.assertEqual(result["deltas"]["gpu_temp_peak_c"], -7.6)
        self.assertEqual(result["deltas"]["generator_fps_mean"], 2.089)
        self.assertIn("Thermal slowdown", "\n".join(compare._text(result)))
        for row in b["samples"][:7]:
            row.update(sw_thermal=None)
        self.assertNotIn("thermal_active_pct", compare.compare(a, b)["deltas"])
        for other in (monitored(), diagnostic(workload=workload(point_budget=200000)),
                      diagnostic(provider="depth_anything")):
            self.assertEqual(compare.compare(a, other)["deltas"], {})
        self.assertEqual(compare.compare(a, diagnostic(provider="depth_anything"),
                                         allow_provider_change=True)["status"], "comparable")

    def test_invalid_reports_and_maximum_size(self):
        for key, value in (("profile", "5090"), ("gpu_util_pct", 101), ("gpu_used_mb", 19000),
                           ("sw_thermal", 1), ("generator_fps", "private"), ("geometry_hz", float("inf"))):
            bad = diagnostic()
            bad["samples"][1][key] = value
            with self.assertRaises(compare.ReportError) as caught:
                compare.summarize(bad)
            self.assertNotIn("private", str(caught.exception))
        hour = diagnostic(count=3600, elapsed=3600)
        self.assertLess(len(json.dumps(hour, separators=(",", ":")).encode()), compare.MAX_BYTES)
        self.assertEqual(compare.summarize(hour)["sample_count"], 3600)


class ControlTests(unittest.TestCase):
    stage = stages.InstallerTests.stage

    def setUp(self):
        self.f = self.stage()
        self.f.show.par.Gpuindex = stages.par(0)

    def test_position_avoids_custom_tiles_in_any_order(self):
        show = NS(nodeX=-1080, nodeY=640)
        pipe = NS(children=[NS(nodeX=-400, nodeY=y, nodeHeight=90, nodeWidth=180)
                            for y in (840, 640)])
        self.assertEqual(install._position(pipe, show, None), (-400, 990))

    def test_preview_checks_project_backup_profiles_and_conflicts_without_writes(self):
        f = self.f
        with patch.object(install.rp, "_ensure") as write, patch.object(perf, "query_gpu") as query:
            self.assertFalse(install.preview_install(f.root, **f.options)["applied"])
            with self.assertRaises(ValueError):
                install.install(f.root, **dict(f.options, backup_path=f.wrong))
            with self.assertRaises(ValueError):
                install.install(f.root, **dict(f.options, working_name=""))
            for node, key, value in ((f.show, "Qualityprofile", "4090"), (f.role, "Mode", "send_tcp"),
                                     (f.adapter["MOGE2_BRIDGE"], "Profile", "5090")):
                with patch.object(node.par, key, stages.par(value)), self.assertRaises(ValueError):
                    install.install(f.root, **f.options)
            for name in install.PARAMS:
                with patch.object(f.show.par, name, object(), create=True), self.assertRaises(RuntimeError):
                    install.install(f.root, **f.options)
            with patch.dict(f.pipe, {install.NODE: object()}), self.assertRaises(RuntimeError):
                install.install(f.root, **f.options)
            write.assert_not_called()
            query.assert_not_called()

    def install_stage(self):
        f, nodes = self.f, {}
        pipe = f.root.op("WORKING_PIPELINE")
        pipe.parent = lambda: f.root
        pipe.children = []
        bank = NS(path=perf.PIPE + "/" + install.NODE, parent=lambda: pipe,
                  store=Mock(), fetch=lambda *_: perf.OWNER, op=nodes.get)
        f.show.nodeX = f.show.nodeY = 0

        def ensure(parent, kind, name, report):
            if name == install.NODE:
                return bank
            nodes[name] = NS(name=name, par=NS(), path=bank.path + "/" + name)
            return nodes[name]

        def text(parent, name, source, report):
            dat = ensure(parent, "textDAT", name, report)
            namespace = {}
            exec(compile(source, name, "exec"), namespace)
            dat.module = NS(**namespace)
            return dat

        def custom(show, page, kind, name, default, **kwargs):
            p = stages.par(default)
            p.owner, p.name = show, name
            setattr(show.par, name, p)
            return p

        with patch.multiple(install.rp, _style=Mock(), _ensure=ensure, _text=text,
                            _custom=custom, _page=Mock(), _set=Mock(return_value=True),
                            _expr=Mock(return_value=True)):
            result = install.install(f.root, **f.options)
        self.assertFalse(result["sampling"])
        self.assertEqual(f.dat.text, "v1")
        self.assertTrue(all(getattr(f.show.par, n).readOnly for n in install.FIELDS))
        self.assertTrue(all(hasattr(f.show.par, n) for n in install.PARAMS))
        bank.store.assert_called_once_with("managed_owner", perf.OWNER)
        ns = dict(parent=lambda: bank, project=f.project, passive=lambda x: x, op=Mock())
        for name in ("performance_callbacks", "performance_pulses"):
            exec(nodes[name].text, ns)
        self.runtime = bank.op("performance_runtime").module
        self.tick = lambda: ns["onFrameEnd"](1)
        self.pulse = lambda name: ns["onPulse"](getattr(f.show.par, name))
        self.probe = Mock(return_value=perf.parse_gpu(GPU, 0))
        self.runtime._probe.sample = self.probe
        clock = patch.object(perf.time, "monotonic", return_value=0)
        self.clock = clock.start()
        self.addCleanup(clock.stop)
        self.data = healthy()
        self.counts = {("accepted_results", 1): 0}
        f.adapter["MOGE2_BRIDGE"].op = lambda name: self.counts
        f.adapter["STREAMDIFFUSION_HOST"], self.payload = generator()
        bank.op("recorder_runtime").module.observe = lambda *a, **kw: self.data
        bank.op("workload_runtime").module.sample = lambda *a: dict(
            workload=workload(), fps=15, gpu_memory_mb=None)
        nodes["PERFORMANCE"] = {"gpu_mem_used": stages.par(8192)}

    def test_cold_install_to_export_and_compare(self):
        self.install_stage()
        self.tick()
        self.probe.assert_not_called()
        self.assertEqual(self.pulse("Perfstart")["status"], "sampling")
        self.assertIsNone(self.pulse("Perfstart"))
        for second in range(30):
            self.clock.return_value = second
            advance(self.data)
            self.counts["accepted_results", 1] = 5 * second
            self.tick()
            self.tick()
        self.assertEqual(self.probe.call_count, 30)
        self.assertEqual(self.runtime.readout("geometry", 0), "5.0")
        self.assertIn("ACTIVE", self.runtime.readout("thermal", 0))
        self.assertFalse((self.f.repo / "runtime").exists())
        self.clock.return_value = 30
        with patch.object(Path, "open", side_effect=OSError):
            self.assertIsNone(self.pulse("Perffinish"))
        self.assertIn("retained", self.runtime.readout("status", 0))
        self.tick()
        result = self.pulse("Perffinish")
        self.assertEqual(self.probe.call_count, 30)
        path = Path(result["report"])
        self.assertEqual(path.parent, self.f.repo / ready.REHEARSAL_REPORTS)
        report = compare._read(path)
        self.assertEqual(report["sample_count"], 30)
        self.assertNotIn("private-server", json.dumps(report))
        self.assertNotIn(self.f.project.name, json.dumps(report))
        self.assertEqual(report["performance"]["geometry_hz_mean"], 5)
        self.assertEqual(report["sampled_gpu_memory_peak_mb"], 8192)
        self.assertEqual(report["performance_counts"]["geometry_hz_mean"], 29)
        self.assertEqual(self.runtime.readout("last", 0), "86.6 C / 100.0% (30/30 known)")
        self.assertEqual(compare.compare(report, report)["status"], "comparable")
        self.payload.op.assert_not_called()

    def test_deadline_or_profile_change_stops_probes(self):
        self.install_stage()
        f = self.f
        with patch.object(f.project, "name", "copy-5090.toe"):
            self.assertIsNone(self.pulse("Perfstart"))
        self.pulse("Perfstart")
        self.tick()
        self.clock.return_value = 120
        self.tick()
        self.probe.assert_called_once()
        self.assertIn("Stopped", self.runtime.readout("status", 0))
        self.assertEqual(self.runtime.readout("thermal", 0), "—")
        self.pulse("Perffinish")
        self.pulse("Perfstart")
        self.tick()
        f.show.par.Qualityprofile = stages.par("5090")
        self.clock.return_value = 122
        self.tick()
        self.assertIsNone(self.pulse("Perffinish"))
        self.assertEqual(self.probe.call_count, 2)
        self.assertIn("Stopped", self.runtime.readout("status", 0))
