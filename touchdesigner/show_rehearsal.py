"""Install explicit Rehearsal controls on a named, machine-local staging TOE."""
from __future__ import annotations

from pathlib import Path

try:
    import show_ops as ops
    import show_readiness as readiness
    import show_readiness_runtime as runtime
except ImportError:
    from touchdesigner import show_ops as ops
    from touchdesigner import show_readiness as readiness
    from touchdesigner import show_readiness_runtime as runtime


rp = readiness.rp
OWNER = "flexgpu-show-rehearsal-controls/v1"
PAGE = "Rehearsal"
PULSES = "rehearsal_pulses"
PROFILE = runtime.REHEARSAL_PROFILE
DURATION = "Rehseconds"
EVENT = "Rehevent"
STATUS = "Rehstatus"
TAKES = tuple(zip(runtime.REHEARSAL_PULSES, ("Start Rehearsal", "Mark Event", "Finish & Export")))
PARAMS = (DURATION, EVENT, STATUS, *runtime.REHEARSAL_PULSES)


def _checkout():
    return Path(__file__).resolve().parents[1]


def _callback(dat, repo, expected_profile):
    return f"""def onPulse(par):
    name = par.name
    if name not in {runtime.REHEARSAL_PULSES!r}:
        return
    show = par.owner
    return op({dat!r}).module.rehearsal_pulse(
        name, repo={str(repo)!r}, project_folder=project.folder,
        profile=show.par.Qualityprofile.eval(), expected_profile={expected_profile!r},
        project_name=project.name,
        duration=show.par.{DURATION}.eval() if name == 'Rehstart' else None,
        kind=show.par.{EVENT}.eval() if name == 'Rehmark' else None)
"""


def _prepare(root, *, expected_profile, backup_path, working_name, planned_readiness=False):
    if expected_profile not in runtime.REHEARSAL_MACHINE_TAGS:
        raise ValueError("Choose the local 3080 or explicit 5090 rehearsal profile")
    if not isinstance(working_name, str) or not working_name.strip():
        raise ValueError("Provide the exact machine-local staging TOE basename")
    pipe, show, owns_readiness, source = readiness._prepare_install(root, expected_profile, backup_path, working_name)
    if (rp._value(pipe.op("ROLE_BRIDGE"), "Mode", "") != "local"
            or rp._value(show, "Experience", "") not in ("installation", "combined")):
        raise ValueError("Rehearsal controls require a local installation")
    repo = _checkout()
    if Path(rp._symbol("project").folder).resolve(strict=True) != repo / "projects":
        raise ValueError("Open the staging TOE from this checkout's projects folder")
    observer = pipe.op(readiness.NODE) if owns_readiness else None
    dat = observer.op("readiness_runtime") if observer is not None else None
    if ((observer is None and not planned_readiness)
            or (observer is not None and (dat is None or dat.family != "DAT"
                or observer.op("readiness_callbacks") is None or observer.op("STATUS") is None))):
        raise ValueError("Install and verify Show Readiness in the staging TOE first")
    pulses = observer.op(PULSES) if observer is not None else None
    owns_rehearsal = pulses is not None and pulses.fetch("managed_owner", None) == OWNER
    page = next((p for p in show.customPages if p.name == PAGE), None)
    params = [p for name in PARAMS if (p := rp._par(show, name)) is not None]
    if ((pulses is not None and not owns_rehearsal)
            or (not owns_rehearsal and (page is not None or params))
            or (owns_rehearsal and any(p.page.name != PAGE for p in params))):
        raise RuntimeError("Rehearsal operator or parameter names are user owned")
    observer_path = observer.path if observer is not None else pipe.path + "/" + readiness.NODE
    runtime_path = dat.path if dat is not None else observer_path + "/readiness_runtime"
    callback = _callback(runtime_path, repo, expected_profile)
    compile(callback, PULSES, "exec")
    return show, observer, dat, source, callback, owns_rehearsal, observer_path


def _preview(root, *, expected_profile, backup_path, working_name, planned_readiness=False):
    _, observer, _, _, _, owned, path = _prepare(
        root, expected_profile=expected_profile, backup_path=backup_path,
        working_name=working_name, planned_readiness=planned_readiness)
    action = "review_existing" if owned else (
        "add_rehearsal_after_readiness" if observer is None else "add_rehearsal_tab")
    return dict(status="preview", action=action, profile=expected_profile, page=PAGE, buttons=len(TAKES),
                observer=path, applied=False, saved=False, models_started=False, routes_changed=False)


def preview_install(root, *, backup_path, working_name, expected_profile=PROFILE):
    """Check identity and scope without cooking, refreshing or changing the project."""
    return _preview(root, expected_profile=expected_profile, backup_path=backup_path, working_name=working_name)


def preview_5090_handoff(root, *, expected_profile, backup_path, working_name):
    """Plan three optional pages on one 5090 staging TOE; defer worker changes."""
    if expected_profile != "5090":
        raise ValueError("The handoff requires the explicit 5090 profile")
    options = dict(expected_profile=expected_profile, backup_path=backup_path, working_name=working_name)
    plan = ops.preview_handoff(root, **options)
    rehearsal = _preview(root, **options, planned_readiness=plan["readiness"]["action"] == "add_readiness_tab")
    return dict(plan, rehearsal=rehearsal, launcher_changed=False, worker_environments_changed=False,
                worker_candidates=dict(status="deferred", providers=tuple(runtime.BRIDGES),
                                       installed=False, audited=False, activated=False))


def _require(valid, detail):
    if not valid:
        raise RuntimeError(f"Rehearsal setup incomplete ({detail}); do not save a partial install")


def install(root, *, backup_path, working_name, expected_profile=PROFILE):
    """Add only the new page and reuse the existing passive observer; never save."""
    show, observer, dat, source, callback, _, _ = _prepare(
        root, expected_profile=expected_profile, backup_path=backup_path, working_name=working_name)
    old_runtime = dat.module
    # v1 observers did not expose rehearsal_pending. Protect a pending capture
    # from being lost when upgrading their embedded module, too.
    pending = getattr(old_runtime, "rehearsal_pending", None)
    active_run = pending() if callable(pending) else getattr(old_runtime, "_rehearsal", None) is not None
    if active_run:
        raise RuntimeError("Finish and export the previous rehearsal before installing")

    report = rp.BuildReport()
    pulses = rp._ensure(observer, "parameterexecuteDAT", PULSES, report)
    _require(pulses is not None and not report.warnings, "pulse DAT")
    _require(rp._set(pulses, "active", False), "disable pulse DAT during setup")
    pulses.store("managed_owner", OWNER)
    page = rp._page(show, PAGE)
    duration = rp._custom(show, page, "Int", DURATION, 120, label="Rehearsal Length (seconds)",
                          minimum=2, maximum=3600)
    _require(duration is not None, "duration")
    marker = rp._custom(show, page, "Menu", EVENT, "issue", tuple(runtime.EVENTS), label="Event to Mark")
    _require(marker is not None and tuple(marker.menuNames) == tuple(runtime.EVENTS), "event menu")
    marker.menuLabels = list(runtime.EVENTS.values())
    for name, label in TAKES:
        _require(rp._custom(show, page, "Pulse", name, False, label=label) is not None, label)

    if dat.text != source:
        dat.text = source
    _require(callable(getattr(dat.module, "rehearsal_pulse", None)), "embedded recorder")
    status = rp._custom(show, page, "Str", STATUS, "Idle", label="Rehearsal Status")
    _require(status is not None, "status")
    status.readOnly = False
    try:
        _require(rp._expr(show, STATUS, f"op({dat.path!r}).module.rehearsal_readout(absTime.seconds)"), "status expression")
    finally:
        status.readOnly = True
    pulses.text = callback
    for name, value in (("op", show.path), ("pars", " ".join(runtime.REHEARSAL_PULSES)),
                        ("valuechange", False), ("onpulse", True), ("active", True)):
        _require(rp._set(pulses, name, value), name)
    return dict(status="installed", profile=expected_profile, page=PAGE, buttons=len(TAKES),
                saved=False, models_started=False, routes_changed=False)
