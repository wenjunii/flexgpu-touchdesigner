"""Plan the five supported panels and inventory #54 on a separate 5090 stage.

No installer, worker probe, pixel read, embedded module execution or save.
The 3080 Performance and render installers are deliberately not called.
"""

try:
    import show_monitor as monitor
    import show_performance as performance
except ImportError:
    from touchdesigner import show_monitor as monitor
    from touchdesigner import show_performance as performance


def _branch_present(render, side):
    if render is None:
        return False
    suffix = "" if side == "INSTALLATION" else "_" + side
    points = render.op("POSITION_TO_POINTS" + suffix)
    thin = render.op("VISIBLE_POINT_THIN" + suffix)
    view = render.op("VIEW_POSITION_" + side)
    color = render.op("COLOR_IN")
    return (getattr(points, "type", None) == "topto"
            and getattr(thin, "type", None) == "delete" and list(thin.inputs) == [points]
            and view is not None and color is not None
            and monitor.rp._value(points, "input0top") == view
            and monitor.rp._value(points, "input1top") == color)


def preview(root, *, expected_profile, working_name, backup_path):
    """Fail closed on the wrong project, then report public stage structure only."""
    plan = monitor.preview_5090_handoff(
        root, expected_profile=expected_profile, working_name=working_name, backup_path=backup_path)
    pipe = root.op("WORKING_PIPELINE")
    show = pipe.op("SHOW_CONTROL")
    render = pipe.op("POINT_RENDER")
    temporal = pipe.op("TEMPORAL_WORLD")
    occupied = (pipe.op(performance.NODE) is not None
                or any(page.name == performance.PAGE for page in show.customPages)
                or any(monitor.rp._par(show, name) is not None for name in performance.PARAMS))
    index = monitor.rp._value(show, "Gpuindex")
    branches = [side for side in ("INSTALLATION", "LEFT", "CENTER", "RIGHT")
                if not _branch_present(render, side)]
    shaders = []
    for name in ("temporal_color", "temporal_persistence"):
        shader = temporal.op(name) if temporal is not None else None
        dat = temporal.op(name + "_PIXEL") if temporal is not None else None
        if (shader is None or dat is None or monitor.rp._value(shader, "pixeldat") != dat
                or monitor.rp._value(dat, "file") != ""
                or monitor.rp._value(dat, "syncfile") not in (False, 0)):
            shaders.append(name)
    # A matching inventory is not a port: device matching, callbacks, point
    # budgets, shader contents and projector destinations still need review.
    plan["pr54"] = dict(
        status="port_required", hardware_checked=False, renderer_changed=False,
        performance_names_occupied=occupied,
        gpu_index_configured=type(index) is int and 0 <= index <= 31,
        render_callback_occupied=show.op("render_efficiency") is not None,
        point_controls_present=all(monitor.rp._par(render, name) is not None
                                   for name in ("Maxpoints", "Pointkeep")),
        review_point_branches=branches, review_temporal_shaders=shaders,
    )
    return plan
