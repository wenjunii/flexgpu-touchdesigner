"""Install an isolated, opt-in Performance test on a backed-up 3080 stage."""
from pathlib import Path

try:
    import show_monitor as monitor
    import show_performance_runtime as perf
except ImportError:
    from touchdesigner import show_monitor as monitor
    from touchdesigner import show_performance_runtime as perf


rp = monitor.rp
NODE = "SHOW_PERFORMANCE"
PAGE = "Performance"
BUTTONS = {"Perfstart": "Start Performance Test", "Perffinish": "Finish & Export"}
FIELDS = {
    "Perfstatus": ("Test status", "status"),
    "Perftdfps": ("TouchDesigner FPS", "td"),
    "Perfgenfps": ("Generator FPS (reported)", "generation"),
    "Perfgeometry": ("Geometry (accepted Hz)", "geometry"),
    "Perfgpu": ("GPU temp / utilization", "gpu"),
    "Perfvram": ("Device VRAM used / total", "vram"),
    "Perfthermal": ("Thermal slowdown", "thermal"),
    "Perfsignal": ("Possible bottleneck", "warning"),
    "Perfadvice": ("Suggested check", "tip"),
    "Perflast": ("Last export (peak / slowdown)", "last"),
}
PARAMS = ("Perfseconds", "Perftarget", *BUTTONS, *FIELDS)


def _prepare(root, backup_path, working_name):
    if not isinstance(working_name, str) or not working_name.strip():
        raise ValueError("Provide the exact 3080 staging TOE basename")
    pipe, show, _, recorder = monitor.ready._prepare_install(
        root, perf.PROFILE, backup_path, working_name)
    repo = monitor.rehearsal._checkout()
    index = rp._value(show, "Gpuindex")
    if (Path(rp._symbol("project").folder).resolve(strict=True) != repo / "projects"
            or pipe.path != perf.PIPE or show.path != perf.PIPE + "/SHOW_CONTROL"
            or rp._value(pipe.op("ROLE_BRIDGE"), "Mode") != "local"
            or rp._value(show, "Experience") not in ("installation", "combined")
            or type(index) is not int or not 0 <= index <= 31):
        raise ValueError("Use this checkout's local 3080 installation stage with a valid GPU index")
    if (pipe.op(NODE) is not None or any(p.name == PAGE for p in show.customPages)
            or any(rp._par(show, name) is not None for name in PARAMS)):
        raise RuntimeError("Performance names occupied; no controls will be replaced")
    # Private instances of the public samplers: no upgrade to a saved Readiness,
    # Monitor or worker DAT, and no checkout imports on a cold project open.
    sources = dict(recorder_runtime=recorder, workload_runtime=monitor._source(),
                   performance_runtime=Path(perf.__file__).read_text(encoding="utf-8"))
    callbacks = dict(
        performance_pulses=f"""def onPulse(par):
    bank = parent()
    return bank.op('performance_runtime').module.pulse(par, bank, project, {str(repo)!r})
""",
        performance_callbacks=f"""def onFrameEnd(frame):
    bank = parent()
    bank.op('performance_runtime').module.tick(bank, project, {str(repo)!r}, passive, op)
""")
    for name, source in {**sources, **callbacks}.items():
        compile(source, name, "exec")
    return pipe, show, sources, callbacks


def preview_install(root, *, backup_path, working_name):
    _prepare(root, backup_path, working_name)
    return dict(status="preview", action="add_performance_tab", profile=perf.PROFILE,
                applied=False, saved=False, models_started=False, routes_changed=False, sampling=False)


def _require(valid, detail):
    if not valid:
        raise RuntimeError(f"Performance setup failed ({detail}); do not save the partial stage")


def _set(node, **values):
    for name, value in values.items():
        _require(rp._set(node, name, value), name)


def _position(pipe, show, bank):
    # Prefer the Readiness row. Leave existing nodes, including custom ones, in place.
    x, y = show.nodeX + 680, show.nodeY
    obstacles = [(node.nodeY - max(90, node.nodeHeight), node.nodeY + max(90, node.nodeHeight))
                 for node in pipe.children if node != bank
                 and node.nodeX < x + 285 and node.nodeX + node.nodeWidth > x - 40]
    for lower, upper in sorted(obstacles):
        if lower - 40 < y < upper + 40:
            y = upper + 60
    return x, y


def install(root, *, backup_path, working_name):
    pipe, show, sources, callbacks = _prepare(root, backup_path, working_name)
    report = rp.BuildReport()
    bank = rp._ensure(pipe, "baseCOMP", NODE, report)
    rp._style(bank, *_position(pipe, show, bank), (0.15, 0.35, 0.50),
              "3080 diagnostics / explicit tests only", 245, 90)
    for i, (name, source) in enumerate(sources.items()):
        dat = rp._text(bank, name, source, report)
        dat.nodeX, dat.nodeY = 230 * i, 0
        _require(dat.module is not None, name)
    perform = rp._ensure(bank, "performCHOP", "PERFORMANCE", report)
    perform.viewer = False
    perform.nodeY = -180
    for name in ("fps", "gpumemused", "totalgpumem"):
        if rp._par(perform, name) is not None:
            _set(perform, **{name: True})
    pulses = rp._ensure(bank, "parameterexecuteDAT", "performance_pulses", report)
    _set(pulses, active=False)
    frames = rp._ensure(bank, "executeDAT", "performance_callbacks", report)
    _set(frames, active=False)
    _require(not report.warnings, "operator creation")
    for i, node in enumerate((pulses, frames), 1):
        node.nodeX, node.nodeY = 230 * i, -180
        node.text = callbacks[node.name]
    _set(pulses, op=show.path, pars=" ".join(BUTTONS), valuechange=False, onpulse=True)
    _set(frames, start=False, frameend=True)
    page = rp._page(show, PAGE)
    for name, label, default, lo, hi in (
        ("Perfseconds", "Duration (s)", 120, 2, 3600),
        ("Perftarget", "TD FPS target (advice only)", 30, 1, 240),
    ):
        _require(rp._custom(show, page, "Int", name, default, label=label,
                            minimum=lo, maximum=hi) is not None, label)
    for name, label in BUTTONS.items():
        _require(rp._custom(show, page, "Pulse", name, False, label=label) is not None, label)
    runtime = bank.op("performance_runtime")
    for name, (label, key) in FIELDS.items():
        p = rp._custom(show, page, "Str", name, "", label=label)
        _require(p is not None, name)
        expr = f"op({runtime.path!r}).module.readout({key!r}, absTime.seconds)"
        _require(rp._expr(show, name, expr), name)
        p.readOnly = True
    bank.store("managed_owner", perf.OWNER)
    _set(frames, active=True)
    _set(pulses, active=True)
    return dict(status="installed", profile=perf.PROFILE, page=PAGE, observer=bank.path,
                saved=False, sampling=False, models_started=False, routes_changed=False,
                live_visual_acceptance=False)
