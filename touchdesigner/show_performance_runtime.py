"""Opt-in Performance sampler. Only the NVIDIA query runs off the TD thread."""
import json
import math
import os
from pathlib import Path
import queue
import re
import subprocess
import threading
import time
from datetime import datetime, timezone
from uuid import uuid4


PROFILE = "3080ti_16gb"
OWNER = "flexgpu-show-performance-3080/v1"
VERSION = "flexgpu-performance/v1"
PIPE = "/project1/flexgpu/WORKING_PIPELINE"
ADAPTER = "SOURCES/STREAMDIFFUSION_ADAPTER"
QUERY = ("index,name,memory.used,memory.total,utilization.gpu,temperature.gpu,"
         "clocks_event_reasons.sw_thermal_slowdown,clocks_event_reasons.hw_thermal_slowdown")
LIMITS = {
    "gpu_used_mb": 1048576, "gpu_total_mb": 1048576, "gpu_util_pct": 100,
    "gpu_temp_c": 150, "generator_fps": 1000, "geometry_hz": 1000,
}
FLAGS = ("sw_thermal", "hw_thermal")
METRICS = (
    ("generator_fps", "generator_fps_mean", "Mean generator FPS"),
    ("geometry_hz", "geometry_hz_mean", "Mean accepted geometry Hz"),
    ("gpu_temp_c", "gpu_temp_peak_c", "Peak GPU temperature (C)"),
    ("gpu_util_pct", "gpu_util_mean_pct", "Mean GPU utilization (%)"),
    ("gpu_used_mb", "gpu_used_peak_mb", "Peak device VRAM (MiB)"),
    ("thermal", "thermal_active_pct", "Thermal slowdown samples (%)"),
)


def _number(raw, maximum):
    try:
        value = float(raw)
    except (TypeError, ValueError, OverflowError):
        return None
    if not isinstance(raw, bool) and math.isfinite(value) and 0 <= value <= maximum:
        return round(value, 3)
    return None


def parse_gpu(text, index):
    """Ignore other devices and never keep raw driver output or identifiers."""
    fields = [v.strip() for v in text.strip().split(",")]
    if (len(fields) != 8 or fields[0] != str(index)
            or fields[1] != "NVIDIA GeForce RTX 3080 Ti Laptop GPU"):
        return {}
    flags = {"Active": True, "Not Active": False}
    gpu = {k: _number(v, LIMITS[k]) for k, v in zip(
        ("gpu_used_mb", "gpu_total_mb", "gpu_util_pct", "gpu_temp_c"), fields[2:6])}
    if not gpu["gpu_total_mb"] or (gpu["gpu_used_mb"] or 0) > gpu["gpu_total_mb"]:
        gpu.update(gpu_used_mb=None, gpu_total_mb=None)
    gpu.update({k: flags.get(v) for k, v in zip(FLAGS, fields[6:])})
    return gpu


def query_gpu(index):
    if type(index) is not int or not 0 <= index <= 31 or os.name != "nt":
        return {}
    system = Path(os.environ.get("SystemRoot", "")) / "System32" / "nvidia-smi.exe"
    if not system.is_absolute() or not system.is_file():
        return {}
    result = subprocess.run(
        [str(system), "-i", str(index), "--query-gpu=" + QUERY, "--format=csv,noheader,nounits"],
        timeout=1.5, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
        creationflags=subprocess.CREATE_NO_WINDOW, encoding="utf-8", errors="replace", check=False)
    return parse_gpu(result.stdout, index) if result.returncode == 0 else {}


def _query_once(index, results):
    # No TD objects, file writes, shell, delays or callbacks to TouchDesigner.
    try:
        gpu = query_gpu(index)
    except (OSError, subprocess.SubprocessError):
        gpu = {}
    results.put_nowait(gpu)


class GpuProbe:
    """One bounded request at a time. Never reuse data across tests or stalls."""

    def __init__(self):
        self.pending = None

    def sample(self, run, index, now):
        gpu = {}
        if self.pending:
            previous, device, started, results = self.pending
            try:
                reading = results.get_nowait()
            except queue.Empty:
                return {}
            if previous is run and device == index and 0 <= now - started <= 2.5:
                gpu = reading
        results = queue.Queue(maxsize=1)
        thread = threading.Thread(target=_query_once, args=(index, results), daemon=True)
        thread.start()
        self.pending = run, index, now, results
        return gpu


def thermal(row):
    states = [row.get(k) for k in FLAGS]
    return True if True in states else (False if states == [False, False] else None)


def statistics(rows):
    """Reused by offline comparison after validating the individual samples."""
    stats, counts = {}, {}
    for field, key, _ in METRICS:
        values = [thermal(r) if field == "thermal" else r.get(field) for r in rows]
        values = [v for v in values if v is not None]
        counts[key] = len(values)
        stats[key] = None
        if values:
            if field in ("gpu_temp_c", "gpu_used_mb"):
                stats[key] = max(values)
            else:
                scale = 100 if field == "thermal" else 1
                stats[key] = round(scale * sum(values) / len(values), 3)
    return stats, counts


def generator_fps(host, par):
    """Only the selected slot root's public status; never inspect its children."""
    if par(host, "Source") != "slot":
        return None
    slot = host.op("PAYLOAD_SLOT")
    name = par(host, "Payload")
    if slot is None:
        return None
    if isinstance(name, str) and name.isidentifier():
        payload = slot.op(name)
    elif not name and not host.fetch("slot_selection_cleared", False):
        choices = [node for node in slot.children if node.family == "COMP"]
        payload = choices[0] if len(choices) == 1 else None
    else:
        return None
    if (payload is None or payload.family != "COMP" or payload.parent() != slot
            or par(payload, "Streamactive") not in (True, 1)
            or par(payload, "Pausestream") not in (False, 0, None)):
        return None
    raw = par(payload, "Status")
    if isinstance(raw, str):
        match = re.match(r"^\s*(\d{1,4}(?:\.\d+)?)\s*fps\b", raw, re.IGNORECASE)
        if match:
            return _number(match.group(1), LIMITS["generator_fps"])
    return None


class GeometryRate:
    def __init__(self):
        self.previous = None

    def sample(self, data, accepted, now):
        old, self.previous = self.previous, None
        if (data["bridge_state"] != "running" or not data["bridge_enabled"]
                or not data["fresh_result"] or not data["atlas_published"]
                or data["timeline"] is not True or data["rgb_gate"] != 1
                or data["provider"] != data["show_provider"] or data["source_routes"] != (1, 1)
                or data["frame_id"] is None or accepted is None):
            return None
        source = data["provider"], data["epoch"], data["capture_fps"]
        self.previous = source, accepted, data["frame_id"], now
        if old is not None and old[0] == source and data["frame_id"] >= old[2]:
            seconds = now - old[3]
            if 0 < seconds <= 2.5:
                return _number((accepted - old[1]) / seconds, LIMITS["geometry_hz"])
        return None


def advice(row, target):
    """Suggestions only. A sampled correlation is not proof of root cause."""
    if thermal(row):
        return "Thermal slowdown", "Check cooling; try a lower capture rate before raising quality."
    total, used = row.get("gpu_total_mb"), row.get("gpu_used_mb")
    if total and used is not None and used >= total * 0.90:
        return "VRAM pressure", "Try a smaller generator input or close unused GPU apps."
    if row["code"] not in ("live", "live_aux_check"):
        return "Live feed not verified", "Check Readiness, RGB routing and the selected worker."
    fps, util = row["fps"], row.get("gpu_util_pct")
    if fps is not None and fps < target and util is not None and util >= 95:
        return "High GPU load / TD below target", "Try fewer points; keep wall resolution fixed."
    capture = (row.get("workload") or {}).get("capture_fps")
    rate, generator = row.get("geometry_hz"), row.get("generator_fps")
    if capture and generator is not None and generator < 0.8 * capture:
        return "Generator below capture rate", "Check the generation preview; try a smaller input."
    if capture and rate is not None and rate < 0.8 * capture:
        return "Geometry below capture rate", "Check worker timing; try a lower geometry resolution."
    if fps is not None and fps < target:
        return "TD below target", "Inspect cook times in Performance Monitor before tuning."
    if any(v is None for v in (fps, rate, generator, thermal(row), total, used, util, row.get("gpu_temp_c"))):
        return "Partial data", "Check public FPS status and local NVIDIA telemetry."
    return "No current warning", "Inspect motion and seams; compare a longer run."


def lines(row, target):
    def fmt(key):
        v = row.get(key)
        return "n/a" if v is None else f"{v:.1f}"

    def flag(key):
        return {True: "ACTIVE", False: "off", None: "n/a"}[row.get(key)]

    warning, tip = advice(row, target)
    return dict(td=fmt("fps"), generation=fmt("generator_fps"), geometry=fmt("geometry_hz"),
                gpu=fmt("gpu_temp_c") + " C  /  " + fmt("gpu_util_pct") + " %",
                vram=fmt("gpu_used_mb") + " / " + fmt("gpu_total_mb") + " MiB",
                thermal="SW " + flag("sw_thermal") + "  /  HW " + flag("hw_thermal"),
                warning=warning, tip=tip)


def _device(bank, project, recorder, repo):
    pipe = bank.parent()
    show = pipe.op("SHOW_CONTROL")
    adapter = pipe.op(ADAPTER)
    par = recorder._par
    index = par(show, "Gpuindex")
    if (bank.path != PIPE + "/SHOW_PERFORMANCE" or bank.fetch("managed_owner", None) != OWNER
            or not recorder._rehearsal_project_matches(project.name, PROFILE, "3080")
            or Path(project.folder).resolve(strict=True) != Path(repo) / "projects"
            or par(show, "Qualityprofile") != PROFILE
            or par(show, "Experience") not in ("installation", "combined")
            or par(pipe.op("ROLE_BRIDGE"), "Mode") != "local"
            or adapter is None or any(par(adapter.op(b), "Profile") != PROFILE for b in recorder.BRIDGES.values())
            or type(index) is not int or not 0 <= index <= 31):
        return None
    return index


class PerformanceTest:
    def __init__(self, recorder, now, seconds, target, index):
        self.run = recorder.Rehearsal(now, seconds)
        self.observer = recorder.ReadinessMonitor()
        self.target = target
        self.index = index
        self.rate = GeometryRate()
        self.token = object()
        self.last = None
        self.fields = {}
        self.note = ""

    def sample(self, now, bank, recorder, passive, lookup, probe):
        pipe = bank.parent()
        adapter = pipe.op(ADAPTER)
        data = recorder.observe(pipe.parent(), passive=passive, lookup=lookup)
        status = self.observer.evaluate(data, now)
        sampler = bank.op("workload_runtime").module
        status.update(sampler.sample(bank, pipe, status, passive))
        # TD 2025.32820 uses different names for Perform's toggles and channels.
        if status.get("gpu_memory_mb") is None:
            status["gpu_memory_mb"] = sampler._metric(bank.op("PERFORMANCE"), "gpu_mem_used", 1048576)
        bridge_name = recorder.BRIDGES.get(data["provider"])
        bridge = adapter.op(bridge_name) if bridge_name else None
        counts = bridge.op("STATUS") if bridge is not None else None
        accepted = recorder._integer(recorder._cell(counts, "accepted_results"))
        hz = self.rate.sample(data, accepted, now)
        fps = generator_fps(adapter.op("STREAMDIFFUSION_HOST"), recorder._par)
        gpu = probe.sample(self.token, self.index, now)
        self.run.add(now, status)
        row = self.run.rows[-1]
        row.update({key: gpu.get(key) for key in (*LIMITS, *FLAGS)})
        row.update(generator_fps=fps, geometry_hz=hz)
        self.fields = lines(row, self.target)
        self.last = now

    def export(self, now, recorder, repo):
        report = self.run.finish(now)
        stats, counts = statistics(self.run.rows)
        report.update(version=recorder.MONITOR_REPORT_VERSION, performance_version=VERSION,
                      target_td_fps=self.target, performance=stats, performance_counts=counts)
        stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        name = f"performance-3080-{stamp}-{uuid4().hex[:8]}.json"
        path = recorder.report_path(recorder.REHEARSAL_REPORTS / name, repo)
        payload = json.dumps(report, allow_nan=False, separators=(",", ":")) + "\n"
        path.parent.mkdir(parents=True, exist_ok=True)
        with recorder.report_path(path, repo).open("x", encoding="utf-8") as handle:
            handle.write(payload)
        peak, active = stats["gpu_temp_peak_c"], stats["thermal_active_pct"]
        last = "n/a" if peak is None else f"{peak:.1f} C"
        last += " / " + ("n/a" if active is None else f"{active:.1f}%")
        last += f" ({counts['thermal_active_pct']}/{len(self.run.rows)} known)"
        return dict(status="saved", report=str(path), samples=len(self.run.rows), thermal_summary=last,
                    live_visual_acceptance=False)


_probe = GpuProbe()
_test = None
_message = "Idle. Start a test to measure."
_last_export = "—"


def pulse(par, bank, project, repo):
    global _test, _message, _last_export
    show = bank.parent().op("SHOW_CONTROL")
    if par.owner != show or par.name not in ("Perfstart", "Perffinish"):
        return None
    recorder = bank.op("recorder_runtime").module
    index = _device(bank, project, recorder, repo)
    if index is None:
        _message = "Check this 3080 project, profiles and local GPU selection."
        if _test:
            _test.note = _message
        return None
    now = time.monotonic()
    if par.name == "Perfstart":
        if _test:
            _test.note = "Finish & Export the pending test first."
            return None
        seconds = recorder._par(show, "Perfseconds")
        target = recorder._par(show, "Perftarget")
        if (type(seconds) is not int or not 2 <= seconds <= 3600
                or type(target) is not int or not 1 <= target <= 240):
            _message = "Choose 2–3600 seconds and 1–240 target FPS."
            return None
        _test = PerformanceTest(recorder, now, seconds, target, index)
        return dict(status="sampling")
    if _test is None:
        _message = "No test in progress."
        return None
    try:
        result = _test.export(now, recorder, repo)
    except (OSError, ValueError):
        _test.note = "Export failed. Test retained; check the folder and retry."
        return None
    _message = f"Saved {Path(result['report']).name} ({result['samples']} samples)"
    _last_export = result["thermal_summary"]
    _test = None
    return result


def tick(bank, project, repo, passive, lookup):
    if _test is None:
        return
    now = time.monotonic()
    if (not _test.run.recording(now)
            or (_test.last is not None and now - _test.last < 1.0)):
        return
    try:
        recorder = bank.op("recorder_runtime").module
        if _device(bank, project, recorder, repo) != _test.index:
            _test.run.finish(now)
            _test.note = "Sampling stopped: check the local profile and GPU."
            return
        _test.sample(now, bank, recorder, passive, lookup, _probe)
    except Exception:
        # A missing operator or probe failure must not spam every frame.
        _test.run.finish(now)
        _test.note = "Sampling interrupted. Check Performance operators; export partial data."


def readout(key, _app_seconds):
    if key == "last":
        return _last_export
    if _test is None:
        return _message if key == "status" else "—"
    now = time.monotonic()
    run = _test.run
    recording = run.recording(now)
    if key == "status":
        phase = (f"Recording {int(run.elapsed(now))}/{run.duration}s" if recording
                 else "Stopped — Finish & Export")
        return f"{phase} | {len(run.rows)} samples" + (" | " + _test.note if _test.note else "")
    if not recording or _test.last is None or now - _test.last > 2.5:
        return "—"
    return _test.fields.get(key, "—")
