"""Opt-in operator monitor: 3080 by default, 5090 only on an explicit stage."""
from __future__ import annotations

import hashlib
from pathlib import Path

try:
    import show_looks as look_controls
    import show_looks_runtime as looks
    import show_monitor_runtime as monitor
    import show_rehearsal as rehearsal
except ImportError:
    from touchdesigner import show_looks as look_controls
    from touchdesigner import show_looks_runtime as looks
    from touchdesigner import show_monitor_runtime as monitor
    from touchdesigner import show_rehearsal as rehearsal


rp = rehearsal.rp
ready = rehearsal.readiness
PROFILE = rehearsal.PROFILE
OWNER = rehearsal.runtime.MONITOR_OWNER
NODE = "SHOW_MONITOR"
PAGE = "Show Monitor"
BUTTONS = {"Monopen": "Open Monitor", "Monclose": "Close Monitor"}
ADAPTER = "SOURCES/STREAMDIFFUSION_ADAPTER/"
RAW = ADAPTER + "STREAMDIFFUSION_HOST/OUT_RAW"
WALLS = rehearsal.runtime.WALLS
# Allow only the published, unmodified embedded sources from #38 / #43 / #44 / #49.
READINESS_DIGESTS = {
    "3ce80748a2d3d70d83149d616a50412ffbd6577e3065b4c90a5bf1165e8cf3ba",
    "708da185b14b517b7fd59eb200047e4af2a9b29ec64e938166c80404c967ddca",
    "23f68fbfa6c6f7500d8343f7ec7b73214243a27d5d3220de28bd82cd521f205e",
    "ab88d866e1015b0f9607e0a5abebbe390d746480fc6716b45a4db5d5e7a779f9",
}
BRIDGE_DIGEST = "a549a496943cd3a371753e81ee43a4a412cac398218bf438075a07c19d88fdaf"


def _digest(text):
    return hashlib.sha256(text.replace("\r\n", "\n").encode("utf-8")).hexdigest()


def _source():
    # Share the reviewed Look controls without importing the checkout on cold open.
    specs = {layout: {**looks.COMMON, **fields} for layout, fields in looks.LAYOUT.items()}
    source = Path(monitor.__file__).read_text(encoding="utf-8")
    return source + f"\nLOOK_SPECS = {specs!r}\nSCALES = {looks.PROVIDER_SCALE!r}\n"


def _callback(expected_profile=PROFILE):
    tag = looks._machine_tag(expected_profile)
    owner = rehearsal.runtime.MONITOR_OWNERS[expected_profile]
    return f"""def onPulse(par):
    bank = parent()
    panel = bank.op('DASHBOARD')
    if par.name == 'Monclose':
        panel.closeViewer()
    elif par.name == 'Monopen':
        pipe = bank.parent()
        rt = pipe.op('SHOW_READINESS/readiness_runtime').module
        if (bank.fetch('managed_owner', None) != {owner!r}
                or pipe.path != {looks.PIPE!r} or par.owner != pipe.op('SHOW_CONTROL')
                or par.owner.par.Qualityprofile.eval() != {expected_profile!r}
                or pipe.op('ROLE_BRIDGE').par.Mode.eval() != 'local'
                or not rt._rehearsal_project_matches(project.name, {expected_profile!r}, {tag!r})
                or ({expected_profile!r} == '5090' and not rt._monitor_5090_matches(pipe))):
            raise RuntimeError('Open the local {tag} monitoring stage and check its profiles.')
        panel.openViewer(unique=False, borders=True)
"""


def _check_source(dat, source):
    if dat is None or getattr(dat, "family", None) != "DAT":
        raise ValueError("Verify the embedded Readiness DAT before updating")
    if rp._value(dat, "file", ""):
        raise ValueError("Use the embedded, not an external, Readiness DAT")
    if dat.text.replace("\r\n", "\n") != source and _digest(dat.text) not in READINESS_DIGESTS:
        raise ValueError("Unrecognized Readiness source; review it without overwriting local changes")


def _prepare(root, backup_path, working_name, expected_profile, *, handoff=False):
    options = dict(backup_path=backup_path, working_name=working_name, expected_profile=expected_profile)
    show, observer, dat, source, _, _, _ = rehearsal._prepare(root, **options, planned_readiness=handoff)
    pipe = root.op("WORKING_PIPELINE")
    if pipe.path != looks.PIPE or show.path != looks.SHOW:
        raise ValueError("Expected the managed FlexGPU installation")
    existing = pipe.op(NODE)
    page_used = any(page.name == PAGE for page in show.customPages)
    buttons = [rp._par(show, name) for name in BUTTONS]
    if handoff and existing is not None:
        if (observer is None or not page_used
                or existing.fetch("managed_owner", None) != rehearsal.runtime.MONITOR_OWNERS[expected_profile]
                or any(p is None or p.page.name != PAGE for p in buttons)
                or any(existing.op(n) is None for n in ("DASHBOARD", "monitor_runtime", "monitor_pulses", "PERFORMANCE"))):
            raise RuntimeError("Show Monitor is unrecognized or incomplete; review it without reinstalling")
    elif existing is not None or page_used or any(p is not None for p in buttons):
        raise RuntimeError("Show Monitor already present or names occupied; refusing to replace controls")
    tops = [RAW, "OUT_SOURCE_COLOR", *(n for group in WALLS.values() for n in group)]
    if expected_profile == "5090":
        project = rp._symbol("project")
        looks._project_repo(rehearsal._checkout(), project.folder, project.name, expected_profile=expected_profile)
        looks.context(pipe, show, expected_profile=expected_profile)
        tops.extend((ADAPTER + "STREAMDIFFUSION_HOST/RAW_RGB", "RECONSTRUCTION/depth_to_position"))
    for name in tops:
        if getattr(pipe.op(name), "family", None) != "TOP":
            raise ValueError("Required public preview TOP is missing: " + name)
    if dat is not None:
        _check_source(dat, source)
    compile(_source(), "monitor_runtime", "exec")
    compile(_callback(expected_profile), "monitor_pulses", "exec")
    return pipe, show, observer, dat, source


def _preview(root, *, backup_path, working_name, expected_profile, handoff=False):
    pipe, _, _, dat, source = _prepare(root, backup_path, working_name, expected_profile, handoff=handoff)
    action = "add_show_monitor_after_readiness" if dat is None else "add_show_monitor"
    if pipe.op(NODE) is not None:
        action = "review_existing"
    return dict(status="preview", profile=expected_profile, action=action,
                refresh_readiness=dat is not None and dat.text.replace("\r\n", "\n") != source,
                applied=False, saved=False, opened=False, routes_changed=False, models_started=False,
                bridges_changed=False, live_visual_acceptance=False)


def preview_install(root, *, backup_path, working_name, expected_profile=PROFILE):
    return _preview(root, backup_path=backup_path, working_name=working_name, expected_profile=expected_profile)


def preview_5090_handoff(root, *, expected_profile, backup_path, working_name):
    """Plan five pages on one 5090 stage. Never load a DAT module, install or start anything."""
    options = dict(expected_profile=expected_profile, backup_path=backup_path, working_name=working_name)
    plan = look_controls.preview_5090_handoff(root, **options)
    return dict(plan, show_monitor=_preview(root, **options, handoff=True),
                timing_upgrade="deferred", bridges_changed=False,
                comparison=dict(expected_profile=expected_profile, require_monitor=True,
                                allow_provider_change=False, report_version=rehearsal.runtime.MONITOR_REPORT_VERSION))


def _bridge_plan(root, backup_path, working_name, expected_profile):
    # A separate, optional maintenance operation. No DAT writes during preview
    # or the dashboard install, and never reset an enabled bridge.
    if not isinstance(working_name, str) or not working_name.strip():
        raise ValueError("Provide the exact staging TOE basename")
    tag = looks._machine_tag(expected_profile)
    pipe, show, _, observer_source = ready._prepare_install(root, expected_profile, backup_path, working_name)
    repo = rehearsal._checkout()
    if (Path(rp._symbol("project").folder).resolve(strict=True) != repo / "projects"
            or pipe.path != looks.PIPE or show.path != looks.SHOW
            or rp._value(pipe.op("ROLE_BRIDGE"), "Mode") != "local"
            or rp._value(show, "Experience") not in ("installation", "combined")):
        raise ValueError(f"Use the local {tag} installation staging copy in this checkout")
    observer = ready._owned(root)
    observer_dat = observer.op("readiness_runtime")
    _check_source(observer_dat, observer_source)
    if _pending(observer_dat):
        raise RuntimeError("Finish and export the rehearsal first")
    hint = "_EMBEDDED_FLEXGPU_SRC = %r" % str(repo / "src")
    report = rp.BuildReport()
    source = rp._moge2_runtime_source(report)
    if report.warnings or source.count(hint) != 1:
        raise RuntimeError("Could not verify the public bridge source for this checkout")
    compile(source, "bridge_runtime", "exec")
    changes = []
    for name in ready.GEOMETRY_BRIDGES:
        bridge = pipe.op(ADAPTER + name)
        dat = bridge.op("bridge_runtime")
        if (rp._value(bridge, "Enabled") not in (False, 0) or rp._value(bridge, "Resultvalid") not in (False, 0)
                or dat is None or dat.family != "DAT" or rp._value(dat, "file", "")):
            raise ValueError("Use disabled, idle embedded geometry bridges in a staging copy")
        current = dat.text.replace("\r\n", "\n")
        if current != source:
            normalized = current.replace(hint, '_EMBEDDED_FLEXGPU_SRC = ""', 1)
            if current.count(hint) != 1 or _digest(normalized) != BRIDGE_DIGEST:
                raise ValueError("Unrecognized geometry bridge; keep the existing source: " + name)
            changes.append((name, dat, current))
        if dat.module.status().get("state") not in ("disabled", "stopped"):
            raise ValueError("Stop the geometry bridges and workers before updating the timing probe")
    return changes, source


def upgrade_timing(root, *, backup_path, working_name, expected_profile=PROFILE, apply=False):
    """Optional preview-first refresh for pre-monitor embedded bridges."""
    changes, source = _bridge_plan(root, backup_path, working_name, expected_profile)
    if apply is True:
        written = []
        try:
            for _, dat, old in changes:
                written.append((dat, old))
                dat.text = source
                if dat.text != source or not callable(dat.module.status):
                    raise RuntimeError("Geometry timing update did not verify; do not save")
        except Exception:
            for dat, old in reversed(written):
                dat.text = old
            raise
    return dict(status="updated" if apply is True else "preview", profile=expected_profile,
                bridges=[item[0] for item in changes],
                saved=False, routes_changed=False, models_started=False)


def _pending(dat):
    pending = getattr(dat.module, "rehearsal_pending", None)
    return pending() if callable(pending) else getattr(dat.module, "_rehearsal", None) is not None


def _require(ok, detail):
    if not ok:
        raise RuntimeError(f"Monitor setup failed ({detail}); discard the partial staging copy")


def _settings(node, **pairs):
    for key, value in pairs.items():
        _require(rp._set(node, key, value), f"{node.name}.{key}")


def _dashboard(bank, observer, report):
    """Three 336x189 columns; only the active wall TOP paths are referenced."""
    dash = rp._ensure(bank, "containerCOMP", "DASHBOARD", report)
    dash.viewer = False
    _settings(dash, w=1080, h=640, bgcolorr=0.028, bgcolorg=0.039, bgcolorb=0.065, bgalpha=1)
    data = observer.op("STATUS").path
    dat = observer.op("readiness_runtime").path
    mode = f"op({looks.PIPE!r}).par.Displaymode.eval()"
    columns = (20, 372, 724)
    mint = (0.32, 0.94, 0.81)
    amber = (1.0, 0.78, 0.40)
    white = (0.91, 0.94, 1.0)

    def panel(name, x, y, w, h):
        node = rp._ensure(dash, "containerCOMP", name, report)
        node.viewer = False
        node.nodeX, node.nodeY = x * 2, y * 5
        _settings(node, x=x, y=y, w=w, h=h, topfill="best",
                  bgcolorr=0.055, bgcolorg=0.075, bgcolorb=0.110, bgalpha=1)
        return node

    def label(name, x, y, w, h, expr, size=15, ink=white):
        tile = panel(name, x, y, w, h)
        title = rp._ensure(dash, "textTOP", name + "_TEXT", report)
        title.viewer = False
        title.nodeX, title.nodeY = tile.nodeX + 210, tile.nodeY
        _settings(title, outputresolution="custom", resolutionw=w, resolutionh=h, resmult=False,
                  fontautosize="fitiffat", fontsizex=size, keepfontratio=True,
                  fontcolorr=ink[0], fontcolorg=ink[1], fontcolorb=ink[2], bgalpha=0,
                  alignx="center", aligny="center")
        _require(rp._expr(title, "text", expr), name)
        _settings(tile, top=title.path)

    def field(key):
        return ready._expression(data, dat, key)

    label("TITLE", 20, 588, 236, 36, repr("FLEXGPU    /    MONITOR"), 16, mint)
    label("HEALTH", 264, 588, 530, 36, field("summary"), 17)
    label("PROGRAM", 802, 588, 258, 36, "'PROGRAM    /    ' + " + field("program"), 15, amber)
    label("RAW_LABEL", 20, 550, 336, 26, "'01    GENERATOR    /    ' + " + field("source"), 14, mint)
    label("REF_LABEL", 372, 550, 336, 26, repr("02    SYNCHRONIZED RGB"), 14, mint)
    label("METRICS", 724, 550, 336, 26, field("geometry"), 15, mint)
    for name, path, x in (("GENERATOR", RAW, 20), ("REFERENCE", "OUT_SOURCE_COLOR", 372)):
        _settings(panel(name, x, 357, 336, 189), top=looks.PIPE + "/" + path)
    for i, key in enumerate(("performance", "timing", "progress", "sizes", "layout", "look")):
        label(key.upper(), 724, 517 - 32 * i, 336, 29, field(key), 14)

    for i, side in enumerate(("LEFT", "CENTER", "RIGHT")):
        paths = {layout: looks.PIPE + "/" + (names[i] if len(names) == 3 else names[0])
                 for layout, names in WALLS.items() if len(names) == 3 or i == 1}
        titles = {layout: ("SINGLE    /    POINT CLOUD" if layout == "single" else
                           f"{monitor.MODES[layout].upper()}    /    {side}") for layout in paths}
        label(side + "_LABEL", columns[i], 314, 336, 28, f"{titles!r}.get({mode}, '—')", 14, mint)
        surface = panel(side, columns[i], 121, 336, 189)
        _require(rp._expr(surface, "top", f"{paths!r}.get({mode}, '')"), side)
    label("AUDIO", 20, 78, 336, 30, "'Audio    /    ' + " + field("audio"))
    label("SENSOR", 372, 78, 336, 30, "'Sensor    /    ' + " + field("interaction"))
    label("ROUTING", 724, 78, 336, 30, repr("Upstream preview   /   before Show Ops"), 14, amber)
    label("NEXT", 20, 22, 1040, 42, field("next"), 17, amber)
    return dash


def install(root, *, backup_path, working_name, expected_profile=PROFILE):
    """Install on a named local copy only. Leave the dashboard closed."""
    pipe, show, observer, dat, source = _prepare(root, backup_path, working_name, expected_profile)
    if _pending(dat):
        raise RuntimeError("Finish and export the rehearsal first")
    report = rp.BuildReport()
    bank = rp._ensure(pipe, "baseCOMP", NODE, report)
    rp._style(bank, show.nodeX + 680, show.nodeY - 340, (0.07, 0.39, 0.35),
              f"{looks._machine_tag(expected_profile)} operator monitor / no audience routing", 245, 90)
    pulses = rp._ensure(bank, "parameterexecuteDAT", "monitor_pulses", report)
    _settings(pulses, active=False)
    runtime = rp._text(bank, "monitor_runtime", _source(), report)
    _require(callable(getattr(runtime.module, "sample", None)), "monitor runtime")
    perform = rp._ensure(bank, "performCHOP", "PERFORMANCE", report)
    perform.viewer = False
    for name in ("fps", "gpumemused", "totalgpumem"):
        if rp._par(perform, name) is not None:
            _settings(perform, **{name: True})
    dash = _dashboard(bank, observer, report)
    for i, node in enumerate((runtime, perform, dash, pulses)):
        node.nodeX, node.nodeY = 240 * i, 0
    _require(not report.warnings, "operator creation")
    page = rp._page(show, PAGE)
    for name, label in BUTTONS.items():
        _require(rp._custom(show, page, "Pulse", name, False, label=label) is not None, label)
    pulses.text = _callback(expected_profile)
    _settings(pulses, op=show.path, pars=" ".join(BUTTONS), valuechange=False, onpulse=True)
    if dat.text.replace("\r\n", "\n") != source:
        dat.text = source
    owner = rehearsal.runtime.MONITOR_OWNERS[expected_profile]
    _require(getattr(dat.module, "MONITOR_OWNERS", {}).get(expected_profile) == owner, "readiness sampler")
    bank.store("managed_owner", owner)
    _settings(pulses, active=True)
    return dict(status="installed", profile=expected_profile, dashboard=dash.path, saved=False, opened=False,
                models_started=False, routes_changed=False, bridges_changed=False, live_visual_acceptance=False)
