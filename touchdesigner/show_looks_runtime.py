"""Embedded, pulse-only Show Looks. No workers, routes, or project saves."""
from __future__ import annotations

import json
import math
from pathlib import Path
import re
import stat


PROFILE = "3080ti_16gb"
MACHINE_TAGS = {PROFILE: "3080", "5090": "5090"}
PIPE = "/project1/flexgpu/WORKING_PIPELINE"
SHOW = PIPE + "/SHOW_CONTROL"
VERSION = "flexgpu-show-look/v1"
DIRECTORY = Path("runtime/show-looks") / PROFILE
MAX_BYTES = 16 * 1024
IDLE = "Idle - save a new look or preview an existing one."
PULSES = ("Looksave", "Lookpreview", "Lookapply", "Lookundo")
COMMON = {
    "Pointcloudscale": (0.5, 2.5), "Pointsize": (0.25, 128.0),
    "Fogdensity": (0.0, 1.5), "Brightness": (-1.0, 1.0),
    "Contrast": (0.0, 3.0), "Saturation": (0.0, 3.0), "Gamma": (0.2, 3.0),
    "Hueshiftdegrees": (-180.0, 180.0), "Temperature": (-1.0, 1.0), "Tint": (-1.0, 1.0),
}
PROVIDER_SCALE = {"moge2": "Moge2scale", "depth_anything": "Depthanythingscale"}
GEOMETRY_BRIDGES = ("MOGE2_BRIDGE", "DEPTH_ANYTHING_GEOMETRY_BRIDGE")
WALL = {side + control: bounds for side in ("Left", "Center", "Right") for control, bounds in (
    ("wallscale", (0.25, 4.0)), ("wallpanhorizontaldegrees", (-89.0, 89.0)),
    ("wallpanverticaldegrees", (-89.0, 89.0)),
)}
LAYOUT = {
    "single": {"Surfacefovdegrees": (10.0, 170.0)},
    "panoramic_wrap": dict(WALL, Wrapyawdegrees=(-89.0, 89.0), Wrapfovdegrees=(10.0, 170.0),
                           Wrapcoverage=(0.0, 1.0), Wrapnoise=(0.0, 1.0)),
    "artistic_multi_angle": dict(WALL, Surfacefovdegrees=(10.0, 170.0), Artisticyawdegrees=(-89.0, 89.0),
                                 Artisticoffsetmetres=(-5.0, 5.0), Artisticoffsetdirection=("outward", "inward")),
}
RESERVED = {"con", "prn", "aux", "nul", *(f"{suffix}{n}" for suffix in ("com", "lpt") for n in range(1, 10))}


class LookError(ValueError):
    pass


def _machine_tag(expected_profile):
    if expected_profile not in MACHINE_TAGS:
        raise LookError("Choose the 3080 default or explicit 5090 staging profile.")
    return MACHINE_TAGS[expected_profile]


def _value(node, name):
    par = getattr(getattr(node, "par", None), name, None)
    return par.eval() if par is not None else None


def context(pipe, show, *, expected_profile=PROFILE):
    """Observe the actual managed routes as well as the corresponding controls."""
    _machine_tag(expected_profile)
    if pipe is None or show is None or pipe.path != PIPE or show.path != SHOW:
        raise LookError("Verified FlexGPU Show Control required.")
    if (_value(pipe.op("ROLE_BRIDGE"), "Mode") != "local"
            or _value(show, "Experience") not in ("installation", "combined")
            or _value(show, "Qualityprofile") != expected_profile):
        raise LookError(f"Show Looks requires the local {expected_profile} installation profile.")
    provider = _value(show, "Geometryprovider")
    adapter = pipe.op("SOURCES/STREAMDIFFUSION_ADAPTER")
    if provider not in PROVIDER_SCALE or _value(adapter, "Geometrysource") != provider:
        raise LookError("Wait for the selected geometry provider to match the active route.")
    if expected_profile == "5090" and any(_value(adapter.op(name), "Profile") != expected_profile
                                          for name in GEOMETRY_BRIDGES):
        raise LookError("Both geometry bridges must match the 5090 staging profile.")
    layout = _value(show, "Displaymode")
    if layout not in LAYOUT or _value(pipe, "Displaymode") != layout:
        raise LookError("Wait for the selected wall layout to match the active layout.")
    completion = _value(show, "Completionmode")
    if completion not in ("fog", "procedural", "hybrid") or _value(pipe.op("COMPLETION"), "Mode") != completion:
        raise LookError("Wait for the selected completion mode to match the active mode.")
    width, height = (_value(show, name) for name in ("Wallwidth", "Wallheight"))
    if type(width) is not int or type(height) is not int or not (320 <= width <= 3840 and 180 <= height <= 2160):
        raise LookError("Check the configured wall dimensions first.")
    return dict(profile=expected_profile, provider=provider, layout=layout, completion=completion,
                wall_size=[width, height])


def _spec(scope):
    return {**COMMON, PROVIDER_SCALE[scope["provider"]]: (0.5, 2.5), **LAYOUT[scope["layout"]]}


def _slug(name):
    name = name.strip().lower() if isinstance(name, str) else ""
    if not re.fullmatch(r"[a-z][a-z0-9-]{0,47}", name) or name in RESERVED:
        raise LookError("Use a short look name such as crisp-wrap (letters, digits, and hyphens).")
    return name


def _checked(name, bounds, value):
    if isinstance(bounds[0], str):
        if isinstance(value, str) and value in bounds:
            return value
    elif type(value) in (int, float) and bounds[0] <= value <= bounds[1] and math.isfinite(value):
        return float(value)
    raise LookError(f"{name} is outside the supported look range.")


def _editable(show, name, mode):
    p = getattr(show.par, name, None)
    if (p is not None and mode is not None and p.mode == mode and p.isCustom
            and not p.readOnly and p.enable):
        return p
    return None


def _snapshot(show, spec, names, mode, *, skip_protected=False):
    values, skipped = {}, []
    for name in names:
        p = _editable(show, name, mode)
        if p is None:
            if not skip_protected:
                raise LookError(f"{name} is missing, driven, disabled, or read-only; no changes applied.")
            skipped.append(name)
            continue
        values[name] = _checked(name, spec[name], p.eval())
    return values, skipped


def _no_link(path, *, directory):
    try:
        info = path.lstat()
    except FileNotFoundError:
        return
    attrs = getattr(info, "st_file_attributes", 0)
    kind = stat.S_ISDIR if directory else stat.S_ISREG
    if not kind(info.st_mode) or attrs & getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 1024):
        raise LookError("Use only regular local look files and folders without links or junctions.")


def _project_repo(repo, folder, project_name, *, expected_profile=PROFILE):
    tag = _machine_tag(expected_profile)
    repo = Path(repo)
    if (not repo.is_absolute() or str(repo).startswith(("\\\\", "//"))
            or repo.resolve(strict=True) != repo or Path(folder).resolve(strict=True) != repo / "projects"):
        raise LookError(f"Open this checkout's local {tag} project.")
    if not isinstance(project_name, str) or any(x in project_name for x in "/\\") or not project_name.lower().endswith(".toe"):
        raise LookError(f"Open a named, local {tag} TOE first.")
    tags = {"3080" if p == "3080ti" else p for p in re.split(r"[-_.]", project_name.lower())
            if p in ("3080", "3080ti", "4090", "5090")}
    project_file = repo / "projects" / project_name
    if tags != {tag} or not project_file.is_file():
        raise LookError(f"Open a named, local {tag} TOE first.")
    _no_link(repo / "projects", directory=True)
    _no_link(project_file, directory=False)
    return repo


def _look_file(repo, name, profile):
    _machine_tag(profile)
    folder = repo
    for part in DIRECTORY.with_name(profile).parts:
        folder = folder / part
        _no_link(folder, directory=True)
    path = folder / (name + ".json")
    _no_link(path, directory=False)
    return path


def _save(repo, name, scope, values):
    path = _look_file(repo, name, scope["profile"])
    path.parent.mkdir(parents=True, exist_ok=True)
    path = _look_file(repo, name, scope["profile"])
    payload = json.dumps(dict(version=VERSION, name=name, context=scope, values=values), indent=2, allow_nan=False)
    try:
        with path.open("x", encoding="utf-8") as handle:
            handle.write(payload + "\n")
    except FileExistsError:
        raise LookError("That look already exists. Choose a new name to keep the original.") from None


def _unique(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise LookError("Look JSON contains duplicate keys.")
    return result


def _load(repo, name, scope, spec):
    try:
        with _look_file(repo, name, scope["profile"]).open("rb") as handle:
            data = handle.read(MAX_BYTES + 1)
    except FileNotFoundError:
        raise LookError("No saved look by that name in this checkout.") from None
    if len(data) > MAX_BYTES:
        raise LookError("Look file exceeds the size limit.")
    try:
        item = json.loads(data, object_pairs_hook=_unique)
    except (ValueError, RecursionError):
        raise LookError("Look is not valid JSON.") from None
    if (not isinstance(item, dict) or set(item) != {"version", "name", "context", "values"}
            or item["version"] != VERSION or item["name"] != name):
        raise LookError("Unsupported look format or name.")
    if item["context"] != scope:
        raise LookError("Look profile, provider, wall layout/size, or completion mode differs.")
    raw = item["values"]
    if not isinstance(raw, dict) or not raw or any(key not in spec for key in raw):
        raise LookError("Look contains unsupported or out-of-scope controls.")
    return {key: _checked(key, spec[key], raw[key]) for key in sorted(raw)}


def _same(a, b):
    return a == b or (isinstance(a, float) and isinstance(b, float)
                      and math.isclose(a, b, rel_tol=1e-6, abs_tol=1e-7))


def _write(show, mode, spec, expected, target):
    live, _ = _snapshot(show, spec, expected, mode)
    if live != expected:
        raise LookError("Current look values changed. Preview again or leave your manual edits in place.")
    try:
        for key, value in target.items():
            p = _editable(show, key, mode)
            if p is None:
                raise LookError("A look control is no longer editable.")
            if not _same(p.eval(), value):
                p.val = value
        actual, _ = _snapshot(show, spec, target, mode)
        if any(not _same(actual[key], value) for key, value in target.items()):
            raise LookError("Look readback did not match the requested values.")
    except Exception:
        try:
            for key, value in expected.items():
                p = _editable(show, key, mode)
                if p is not None and not _same(p.eval(), value):
                    p.val = value
            restored, _ = _snapshot(show, spec, expected, mode)
            if any(not _same(restored[key], value) for key, value in expected.items()):
                raise LookError("Rollback readback failed.")
        except Exception:
            raise LookError("Could not verify rollback. Do not save this TOE; reopen the verified backup.") from None
        raise LookError("Write failed. Previous look values were restored.") from None
    return actual


class LookSession:
    def __init__(self):
        self.pending = None
        self.undo = None
        self.status = IDLE
        self.details = ()

    def _action(self, action, pipe, show, repo, folder, project_name, mode, expected_profile):
        plan, self.pending = self.pending, None
        repo = _project_repo(repo, folder, project_name, expected_profile=expected_profile)
        scope = context(pipe, show, expected_profile=expected_profile)
        spec = _spec(scope)
        identity = (repo, project_name, scope)
        if action == "Lookundo":
            if self.undo is None or self.undo[0] != identity:
                raise LookError("No last apply to undo in this project and look context.")
            _, name, previous, applied = self.undo
            _write(show, mode, spec, applied, previous)
            self.undo = None
            return "undone", f"Undid {name}.", ()
        name = _slug(_value(show, "Lookname"))
        if action == "Looksave":
            values, skipped = _snapshot(show, spec, spec, mode, skip_protected=True)
            if not values:
                raise LookError("No editable look controls to save.")
            _save(repo, name, scope, values)
            return "saved", f"Saved {name} ({len(values)} controls, {len(skipped)} skipped).", tuple(
                f"Skipped protected or missing control: {key}" for key in skipped)
        if action == "Lookapply" and (plan is None or plan[:2] != (identity, name)):
            raise LookError("Preview this look in the current context before applying.")
        after = _load(repo, name, scope, spec)
        before, _ = _snapshot(show, spec, after, mode)
        changed = tuple(key for key in after if not _same(before[key], after[key]))
        if action == "Lookpreview":
            if not changed:
                return "unchanged", f"{name} already matches the saved values.", ()
            self.pending = (identity, name, before, after)
            width, height = scope["wall_size"]
            heading = (f"{scope['profile']} / {scope['provider']} / {scope['layout']} / "
                       f"{width}x{height} / {scope['completion']}")
            return "preview", f"Preview {name}: {len(changed)} changes. Apply Look to confirm.", (
                heading, *(f"{key}: {before[key]} -> {after[key]}" for key in changed))
        if plan != (identity, name, before, after):
            raise LookError("The look file or current values changed. Preview again before applying.")
        actual = _write(show, mode, spec, before, after)
        self.undo = (identity, name, {key: before[key] for key in changed}, {key: actual[key] for key in changed})
        return "applied", f"Applied {name} ({len(changed)} changes). Undo Last Apply is available.", ()

    def pulse(self, action, pipe, show, repo, folder, project_name, constant_mode, *, expected_profile=PROFILE):
        if action not in PULSES:
            return None
        try:
            result, self.status, self.details = self._action(action, pipe, show, repo, folder, project_name,
                                                            constant_mode, expected_profile)
        except LookError as error:
            result, self.status, self.details = "refused", str(error), ()
        except (OSError, TypeError, ValueError, RuntimeError, AttributeError):
            result, self.status, self.details = "refused", "Could not verify the project or access the local look.", ()
        return dict(status=result, message=self.status)


_session = LookSession()


def pulse(action, pipe, show, repo, folder, project_name, constant_mode, *, expected_profile=PROFILE):
    return _session.pulse(action, pipe, show, repo, folder, project_name, constant_mode,
                          expected_profile=expected_profile)


def readout(_display_change):
    return _session.status


def preview_text():
    return "\n".join((_session.status, *_session.details)) + "\n"
