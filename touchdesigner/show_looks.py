"""Opt-in Show Looks installer for a verified machine-local staging TOE."""
from __future__ import annotations

from pathlib import Path

try:
    import show_looks_runtime as runtime
    import show_readiness as readiness
    import show_rehearsal as rehearsal
except ImportError:
    from touchdesigner import show_looks_runtime as runtime
    from touchdesigner import show_readiness as readiness
    from touchdesigner import show_rehearsal as rehearsal


rp = readiness.rp
NODE = "SHOW_LOOKS"
PAGE = "Show Looks"
OWNER = "flexgpu-show-looks/v1"
RUNTIME = "looks_runtime"
DIFF = "LOOK_DIFF"
CALLBACK = "looks_pulses"
NAME = "Lookname"
STATUS = "Lookstatus"
ACTIONS = tuple(zip(runtime.PULSES, ("Save Look", "Preview Changes", "Apply Look", "Undo Last Apply")))
PARAMS = (NAME, STATUS, *runtime.PULSES)


def _checkout():
    return Path(__file__).resolve().parents[1]


def _callback(repo, module, diff, expected_profile):
    return f'''def onPulse(par):
    if par.name not in {runtime.PULSES!r}:
        return
    looks = op({module!r}).module
    looks.pulse(par.name, op({runtime.PIPE!r}), par.owner, {str(repo)!r},
                project.folder, project.name, ParMode.CONSTANT, expected_profile={expected_profile!r})
    op({diff!r}).text = looks.preview_text()
'''


def _prepare(root, backup_path, working_name, expected_profile):
    runtime._machine_tag(expected_profile)
    if not isinstance(working_name, str) or not working_name.strip():
        raise ValueError("Provide the exact machine-local staging TOE basename")
    pipe, show = readiness._target(root, expected_profile, backup_path, working_name=working_name)
    project = rp._symbol("project")
    checkout = runtime._project_repo(_checkout(), project.folder, project.name, expected_profile=expected_profile)
    scope = runtime.context(pipe, show, expected_profile=expected_profile)

    existing = pipe.op(NODE)
    owned = existing is not None and existing.fetch("managed_owner", None) == OWNER
    page = next((p for p in show.customPages if p.name == PAGE), None)
    used = [name for name in PARAMS if rp._par(show, name) is not None]
    if ((existing is not None and not owned) or (not owned and (page is not None or used))
            or (owned and any(rp._par(show, n).page.name != PAGE for n in used))):
        raise RuntimeError("Show Looks operator or parameter names are user owned")
    bank_path = pipe.path + "/" + NODE
    source = Path(runtime.__file__).read_text(encoding="utf-8")
    callback = _callback(checkout, bank_path + "/" + RUNTIME, bank_path + "/" + DIFF, expected_profile)
    compile(source, RUNTIME, "exec")
    compile(callback, CALLBACK, "exec")
    return pipe, show, scope, existing, bank_path, source, callback


def preview_install(root, *, backup_path, working_name, expected_profile=runtime.PROFILE):
    """Check target, rollback, scope, and ownership without changing the TOE."""
    _, _, scope, existing, path, _, _ = _prepare(root, backup_path, working_name, expected_profile)
    return dict(status="preview", action="review_existing" if existing is not None else "add_show_looks",
                context=scope, page=PAGE, preview_dat=path + "/" + DIFF, applied=False, saved=False,
                models_started=False, routes_changed=False, look_files_changed=False)


def preview_5090_handoff(root, *, backup_path, working_name, expected_profile):
    """Plan all four pages on the same local stage. Never install or start anything."""
    if expected_profile != "5090":
        raise ValueError("The handoff requires the explicit 5090 profile")
    options = dict(backup_path=backup_path, working_name=working_name, expected_profile=expected_profile)
    plan = rehearsal.preview_5090_handoff(root, **options)
    return dict(plan, show_looks=preview_install(root, **options), look_files_changed=False)


def _require(ok, action):
    if not ok:
        raise RuntimeError(f"Show Looks setup incomplete ({action}); do not save a partial install")


def install(root, *, backup_path, working_name, expected_profile=runtime.PROFILE):
    """Add only the managed look bank and page; do not apply a look or save."""
    pipe, show, scope, existing, _, source, callback = _prepare(root, backup_path, working_name, expected_profile)
    if existing is not None:
        raise RuntimeError("Show Looks is already present; review it without reinstalling over the current session")
    report = rp.BuildReport()
    bank = rp._ensure(pipe, "baseCOMP", NODE, report)
    bank.store("managed_owner", OWNER)
    rp._style(bank, show.nodeX + 340, show.nodeY - 270, (0.41, 0.30, 0.52),
              "Local artistic presets; review LOOK_DIFF before applying", 240, 95)
    callback_dat = rp._ensure(bank, "parameterexecuteDAT", CALLBACK, report)
    _require(rp._set(callback_dat, "active", False), "disable during setup")
    dat = rp._text(bank, RUNTIME, source, report)
    diff = rp._text(bank, DIFF, runtime.IDLE + "\n", report)
    _require(not report.warnings and callable(getattr(dat.module, "pulse", None)), "embed look runtime")

    page = rp._page(show, PAGE)
    _require(rp._custom(show, page, "Str", NAME, "crisp-look", label="Look Name") is not None, NAME)
    for name, label in ACTIONS:
        _require(rp._custom(show, page, "Pulse", name, False, label=label) is not None, label)
    status = rp._custom(show, page, "Str", STATUS, runtime.IDLE, label="Look Status")
    _require(status is not None, STATUS)
    status.readOnly = False
    try:
        # The preview DAT changes only on pulses, and session state is fresh
        # after a cold reopen even if old diff text was saved in the TOE.
        expr = f"op({dat.path!r}).module.readout(op({diff.path!r}).text)"
        _require(rp._expr(show, STATUS, expr), "read-only status")
    finally:
        status.readOnly = True
    callback_dat.text = callback
    for name, value in (("op", show.path), ("pars", " ".join(runtime.PULSES)),
                        ("valuechange", False), ("onpulse", True), ("active", True)):
        _require(rp._set(callback_dat, name, value), name)
    return dict(status="installed", context=scope, page=PAGE, preview_dat=diff.path,
                saved=False, look_applied=False, models_started=False, routes_changed=False)
