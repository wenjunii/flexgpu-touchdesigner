"""Optional downstream program feeds. An explicit button is the only take."""
from __future__ import annotations

try:
    import runtime_pipeline as rp
    import show_readiness as readiness
    from show_ops_shaders import SURFACES, card_source, standby_source
except ImportError:
    from touchdesigner import runtime_pipeline as rp
    from touchdesigner import show_readiness as readiness
    from touchdesigner.show_ops_shaders import SURFACES, card_source, standby_source


NODE = "SHOW_OPS"
PAGE = "Show Ops"
OWNER = "flexgpu-show-ops/v1"
MODES = ("live", "standby", "test_card")
TAKES = (
    ("Opsstandby", "Take Standby", "standby"),
    ("Opstestcard", "Show Wall Test Card", "test_card"),
    ("Opslive", "Return to Live", "live"),
)
STATUS = "Opsprogram"
CALLBACK = """def onPulse(par):
    mode = %r.get(par.name)
    if mode is not None:
        parent().par.Programmode.val = mode
    return
""" % {name: mode for name, _, mode in TAKES}


def live_routes(surface):
    """Returns the existing upstream TOP names, never an output owned here."""
    if surface not in SURFACES:
        raise ValueError("Unknown venue surface")
    if surface == "SINGLE":
        return ("OUT_INSTALLATION",)
    return ("OUT_TRIPLE_WRAP_" + surface, "OUT_TRIPLE_ARTISTIC_" + surface)


def _source_expr(scope, surface):
    sources = live_routes(surface)
    wrap = scope + "/" + sources[0]
    if len(sources) == 1:
        return repr(wrap)
    artistic = scope + "/" + sources[1]
    return "(%r if op(%r).par.Displaymode.eval() == 'artistic_multi_angle' else %r)" % (
        artistic, scope, wrap)


def _prepare(root, expected_profile, backup_path, working_name):
    if not isinstance(working_name, str) or not working_name.strip():
        raise ValueError("Provide the exact named staging TOE")
    pipe, show = readiness._target(root, expected_profile, backup_path, working_name=working_name)
    if (rp._value(pipe.op("ROLE_BRIDGE"), "Mode") != "local" or
            rp._value(show, "Experience") not in ("installation", "combined")):
        raise ValueError("Show Ops is intended for a local installation layout")
    for knob in ("Wallwidth", "Wallheight"):
        if rp._par(show, knob) is None:
            raise RuntimeError("The existing Show Control is missing " + knob)
    for name in sorted({name for surface in SURFACES for name in live_routes(surface)}):
        output = pipe.op(name)
        if output is None or output.family != "TOP":
            raise RuntimeError("Missing public live wall TOP: " + name)

    existing = pipe.op(NODE)
    owns = existing is not None and existing.fetch("managed_owner", None) == OWNER
    params = [rp._par(show, name) for name in (STATUS, *(n for n, _, _ in TAKES))]
    page = next((p for p in show.customPages if p.name == PAGE), None)
    if ((existing is not None and not owns)
            or (not owns and (page is not None or any(p is not None for p in params)))
            or (owns and any(p is not None and p.page.name != PAGE for p in params))):
        raise RuntimeError("Show Ops names already belong to user-owned operators or controls")
    compile(CALLBACK, "show_ops_pulses", "exec")
    return pipe, show


def preview_handoff(root, *, expected_profile, backup_path, working_name):
    """Run both install guards on one named staging TOE, without applying either."""
    monitor = readiness.preview_install(root, expected_profile=expected_profile,
                                       backup_path=backup_path, working_name=working_name)
    pipe, _ = _prepare(root, expected_profile, backup_path, working_name)
    bank = pipe.path + "/" + NODE
    return dict(
        status="preview", profile=expected_profile, readiness=monitor,
        show_ops=dict(action="review_existing" if pipe.op(NODE) is not None else "add_show_ops",
                      controls=len(TAKES), outputs=tuple(bank + "/OUT_PROGRAM_" + side for side in SURFACES)),
        applied=False, saved=False, models_started=False, projector_mapping_changed=False,
        live_visual_acceptance=False,
    )


def _require(ok, node, task):
    if not ok:
        raise RuntimeError(f"Show Ops {task} failed on {node.path}; do not save a partial install")


def _graphic(comp, name, text, show, report):
    dat = rp._text(comp, name + "_PIXEL", text, report)
    top = rp._ensure(comp, "glslTOP", name, report)
    _require(rp._set(top, ("pixeldat", "pixelshader"), dat.path), top, "shader assignment")
    for param, value in (("outputresolution", "custom"), ("resmult", False),
                         ("outputaspect", "resolution"), ("format", "rgba8fixed")):
        _require(rp._set(top, param, value), top, param)
    for param, control in (("resolutionw", "Wallwidth"), ("resolutionh", "Wallheight")):
        _require(rp._expr(top, param, f"int(op({show.path!r}).par.{control}.eval())"), top, param)
    return top, dat


def _build_surface(pipe, show, comp, surface, x, report):
    select = rp._ensure(comp, "selectTOP", "LIVE_" + surface, report)
    _require(rp._expr(select, ("top", "topselect"), _source_expr(pipe.path, surface)), select, "live route")
    standby, sd = _graphic(comp, "STANDBY_" + surface, standby_source(surface), show, report)
    card, cd = _graphic(comp, "CARD_" + surface, card_source(surface), show, report)
    take = rp._ensure(comp, "switchTOP", "TAKE_" + surface, report)
    for index, source in enumerate((select, standby, card)):
        _require(rp._connect(source, take, index, report=report, replace=True), take, f"input {index}")
    _require(rp._expr(take, "index", "parent().par.Programmode.menuIndex"), take, "program mode")
    # Use Input keeps the live branch untouched; standby and card render at
    # that show's configured per-wall budget without a 5,760-wide mosaic.
    _require(rp._set(take, "outputresolution", "useinput"), take, "resolution passthrough")
    out = rp._ensure(comp, "nullTOP", "OUT_PROGRAM_" + surface, report)
    _require(rp._connect(take, out, report=report, replace=True), out, "program output")
    for n, y in ((sd, 270), (cd, 145), (select, 530), (standby, 395), (card, 20), (take, -130), (out, -265)):
        rp._style(n, x, y, (0.23, 0.42, 0.5), surface.title(), 170, 85)
    return out.path


def install(root, *, expected_profile, backup_path, working_name):
    """Build only the optional program bank and its three manual controls."""
    pipe, show = _prepare(root, expected_profile, backup_path, working_name)
    report = rp.BuildReport()
    comp = rp._ensure(pipe, "baseCOMP", NODE, report)
    comp.store("managed_owner", OWNER)
    rp._style(comp, show.nodeX + 340, show.nodeY - 120, (0.19, 0.49, 0.57),
              "Explicit takes for audience program feeds; no automatic failover", 240, 95)
    mode = rp._custom(comp, rp._page(comp, PAGE), "Menu", "Programmode", "live", MODES, label="Program Mode")
    _require(mode is not None and tuple(mode.menuNames) == MODES, comp, "program menu")
    callback = rp._ensure(comp, "parameterexecuteDAT", "show_ops_pulses", report)
    _require(rp._set(callback, "active", False), callback, "disable during build")
    outputs = tuple(_build_surface(pipe, show, comp, s, i * 235, report) for i, s in enumerate(SURFACES))
    rp._text(comp, "README_FIRST", "Use OUT_PROGRAM_SINGLE for one wall or OUT_PROGRAM_LEFT, "
             "OUT_PROGRAM_CENTER and OUT_PROGRAM_RIGHT for three walls. Inspect STANDBY_* "
             "and CARD_* before taking them. Use the Show Ops tab in main SHOW_CONTROL. "
             "This does not reroute existing windows, start workers or change audio/cues.", report)
    rp._style(callback, -235, 530, (0.30, 0.39, 0.43), "Three explicit Take buttons", 200, 90)
    if report.warnings:
        raise RuntimeError("Show Ops incomplete: " + "; ".join(report.warnings))

    page = rp._page(show, PAGE)
    for name, label, _ in TAKES:
        _require(rp._custom(show, page, "Pulse", name, False, label=label) is not None, show, label)
    status = rp._custom(show, page, "Str", STATUS, "Not connected", label="Audience Program")
    _require(status is not None, show, "program status")
    status.readOnly = False
    try:
        labels = {"live": "Live Render", "standby": "Standby Still", "test_card": "Wall Test Card"}
        _require(rp._expr(show, STATUS, "%r.get(op(%r).par.Programmode.eval(), 'Unknown')" % (labels, comp.path)),
                 show, "program status expression")
    finally:
        status.readOnly = True
    callback.text = CALLBACK
    for name, value in (("op", show.path), ("pars", " ".join(n for n, _, _ in TAKES)),
                        ("valuechange", False), ("onpulse", True), ("active", True)):
        _require(rp._set(callback, name, value), callback, name)
    return dict(status="installed", mode=mode.eval(), outputs=outputs,
                saved=False, models_started=False, projector_mapping_changed=False)
