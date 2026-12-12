"""Read-only 3080 dashboard. Embedded without imports from a checkout."""
import hashlib
import json
import math


# Populated by the installer from the same allowlists as Show Looks.
LOOK_SPECS = {}
SCALES = {}
MODES = {"single": "Single", "panoramic_wrap": "Panoramic", "artistic_multi_angle": "Artistic"}
PROGRAM = {"live": "LIVE ROUTE", "standby": "STANDBY", "test_card": "TEST CARD"}


def _par(node, name):
    try:
        return getattr(node.par, name).eval()
    except Exception:
        return None


def _size(node, passive):
    try:
        top = passive(node)
        w, h = top.width, top.height
        if (top.cookAbsFrame > 0 and type(w) is int and type(h) is int
                and 1 < w <= 65536 and 1 < h <= 65536):
            return [w, h]
    except Exception:
        pass
    return None


def _int(node, name, low, high):
    value = _par(node, name)
    return value if type(value) is int and low <= value <= high else None


def _look(show, layout, provider):
    """Hash evaluated controls, never the name field, file, or private generator."""
    if layout not in LOOK_SPECS or provider not in SCALES:
        return None
    scale = SCALES[provider]
    values = {}
    for name, bounds in {**LOOK_SPECS[layout], scale: (0.5, 2.5)}.items():
        value = _par(show, name)
        if isinstance(bounds[0], str):
            if value not in bounds:
                return None
        elif type(value) not in (int, float) or not bounds[0] <= value <= bounds[1]:
            return None
        else:
            value = round(float(value), 6) or 0.0
        values["active_scale" if name == scale else name] = value
    payload = json.dumps(values, sort_keys=True, allow_nan=False, separators=(",", ":"))
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def _metric(chop, name, maximum):
    try:
        value = float(chop[name].eval())
        if math.isfinite(value) and 0 <= value <= maximum:
            return round(value, 3)
    except Exception:
        pass
    return None


def sample(bank, pipe, status, passive):
    """One sample per Readiness poll. No TOP readbacks or calls to cook()."""
    show = pipe.op("SHOW_CONTROL")
    adapter = pipe.op("SOURCES/STREAMDIFFUSION_ADAPTER")
    recon = pipe.op("RECONSTRUCTION")
    program = pipe.op("SHOW_OPS")
    route = "UNVERIFIED"
    if program is not None and program.fetch("managed_owner", None) == "flexgpu-show-ops/v1":
        route = PROGRAM.get(_par(program, "Programmode"), route)
    completion = _par(pipe.op("COMPLETION"), "Mode")
    aspect = _par(recon, "Preservegeometryaspect")
    provider, layout = status["provider"], status["display_mode"]
    bridge = {"moge2": "MOGE2_BRIDGE", "depth_anything": "DEPTH_ANYTHING_GEOMETRY_BRIDGE"}.get(provider)
    workload = dict(
        source_size=_size(adapter.op("STREAMDIFFUSION_HOST/RAW_RGB"), passive),
        geometry_size=_size(pipe.op("RECONSTRUCTION/depth_to_position"), passive),
        geometry_resolution=_int(recon, "Geometryresolution", 64, 2048),
        preserve_aspect=bool(aspect) if aspect in (0, 1) else None,
        capture_fps=_int(adapter.op(bridge), "Capturefps", 1, 60) if bridge else None,
        point_budget=_int(pipe.op("POINT_RENDER"), "Maxpoints", 1000, 10000000),
        completion=completion if completion in ("fog", "procedural", "hybrid") else None,
        look_digest=_look(show, layout, provider),
    )
    perf = bank.op("PERFORMANCE")
    used = _metric(perf, "gpumemused", 1048576)
    return dict(workload=workload, program=route, fps=_metric(perf, "fps", 10000),
                gpu_memory_mb=used or None, gpu_total_mb=_metric(perf, "totalgpumem", 1048576) or None)


def _fmt(value, suffix=""):
    return "n/a" if value is None else f"{value:.1f}{suffix}"


def _dims(size):
    return "%sx%s" % tuple(size) if size and all(size) else "n/a"


def lines(status):
    """Fixed labels: never display an untrusted path, model name or prompt."""
    active = status.get("workload") or {}
    fps = status.get("fps")
    used, total = status.get("gpu_memory_mb"), status.get("gpu_total_mb")
    memory = _fmt(used) + (" / " + _fmt(total) if total else "") + " MB"
    return {
        "program": status.get("program", "UNVERIFIED"),
        "performance": f"TD   {_fmt(fps, ' fps')}   |   GPU   {memory}",
        "timing": "Round trip   %s    |    Age   %s" % (
            _fmt(status.get("geometry_roundtrip_ms"), " ms"), _fmt(status["geometry_age_ms"], " ms")),
        "progress": "Geometry   %s    |    Walls   %s" % tuple(
            "advancing" if status[k] else "not verified" for k in ("geometry_advancing", "output_advancing")),
        "sizes": "RGB   %s    /    XYZ   %s" % (
            _dims(active.get("source_size")), _dims(active.get("geometry_size"))),
        "layout": "%s    /    %s per wall" % (
            MODES.get(status["display_mode"], "Unknown layout"), _dims(status["wall_size"])),
        "look": "Look   %s    /    %s" % (
            (active.get("look_digest") or "unverified")[:10], active.get("completion") or "n/a"),
    }
