"""Embedded in a Parameter Execute DAT under the staged 3080 SHOW_CONTROL."""
import math


def grid(width, height, budget):
    """Cap the XY sample grid, not a prefix of the point buffer."""
    width, height, budget = max(1, int(width)), max(1, int(height)), max(1, int(budget))
    if width * height <= budget:
        return width, height
    x = min(width, budget, max(1, round(math.sqrt(budget * width / height))))
    return x, min(height, budget // x)


def sampling(render):
    source = render.op('POSITION_IN')
    width, height = max(1, source.width), max(1, source.height)
    x, y = grid(width, height, render.par.Maxpoints.eval())
    # Pointkeep refers to the full source. Don't thin a capped grid twice.
    fraction = min(1.0, max(0.0, render.par.Pointkeep.eval()) * width * height / (x * y))
    return x, y, 1.0 - (1.0 - fraction) ** (1.0 / 3.0)


def sync_previews(show, bindings):
    pipe = show.parent()
    mode = show.par.Displaymode.eval()
    if (show.par.Qualityprofile.eval() != '3080ti_16gb' or
            mode not in ('single', 'panoramic_wrap', 'artistic_multi_angle')):
        return
    for name, target, layout in bindings:
        window = pipe.op(name)
        if (window is None or window.type != 'window' or
                window.par.winop.eval() != pipe.op(target) or pipe.op(target) is None):
            continue
        # Only network thumbnails. Never open, close, disable or retarget a window.
        window.viewer = mode == layout


def onValueChange(par, prev):
    if par.name == 'Displaymode':
        sync_previews(par.owner, me.fetch('preview_bindings', ()))
