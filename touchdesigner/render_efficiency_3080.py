"""Bounded, local-only upgrade for the existing 3080 installation network."""
from pathlib import Path

try:
    import show_readiness as ready
    import render_efficiency_runtime as runtime
    import streamdiffusion_host_runtime as host_api
except ImportError:
    from touchdesigner import show_readiness as ready, render_efficiency_runtime as runtime
    from touchdesigner import streamdiffusion_host_runtime as host_api


rp = ready.rp
NAME = 'render_efficiency'
OWNER = 'flexgpu-render-efficiency-3080/v1'
PROFILE = '3080ti_16gb'
SIDES = ('LEFT', 'CENTER', 'RIGHT')
TARGETS = {'OUT_INSTALLATION': 'single', **{
    'OUT_TRIPLE_' + prefix + '_' + side: mode
    for prefix, mode in [('WRAP', 'panoramic_wrap'), ('ARTISTIC', 'artistic_multi_angle')]
    for side in SIDES}}
SAMPLE = "op('../SHOW_CONTROL/render_efficiency').module.sampling(parent())"
UNIFORM = 'uFlexFrame'
NEW = '1 if parent().par.Newframe and parent().par.Sourcevalid else 0'
VALID = '1 if parent().par.Sourcevalid else 0'

SHADERS = {
    'temporal_color': """// CONTRACT: COLOR + COLOR_HISTORY + TEMPORAL_STATE -> PERSISTENT_COLOR
uniform vec4 uFlexFrame; // x = accepted frame pulse; y = source valid
out vec4 fragColor;
void main()
{
    vec2 uv = vUV.st;
    vec3 rgb = texture(sTD2DInputs[0], uv).rgb;
    vec4 history = texture(sTD2DInputs[1], uv);
    vec4 state = texture(sTD2DInputs[2], uv);
    vec3 color = history.rgb;
    if (uFlexFrame.x > 0.5) {
        // Fresh RGB exists even where depth is missing. The completion pass
        // uses RGB independently of alpha, so never backfill from a past shot.
        float difference = length(rgb - history.rgb);
        float change = smoothstep(0.08, 0.32, difference);
        float weight = mix(0.42 * clamp(state.r, 0.0, 1.0), 1.0, change);
        color = (state.b < 0.5 || history.a < 0.001) ? rgb : mix(history.rgb, rgb, weight);
    } else if (uFlexFrame.y < 0.5 && state.a < 0.5) {
        color = vec3(0.0);
    }
    fragColor = TDOutputSwizzle(vec4(color, state.r));
}
""",
    'temporal_persistence': """// CONTRACT: POSITION + ADVECTED_HISTORY + TEMPORAL_STATE -> PERSISTENT_POSITION
uniform vec4 uFlexFrame;
out vec4 fragColor;
void main()
{
    vec2 uv = vUV.st;
    vec4 current = texture(sTD2DInputs[0], uv);
    vec4 history = texture(sTD2DInputs[1], uv);
    vec4 state = texture(sTD2DInputs[2], uv);
    vec4 held = vec4(history.xyz, min(history.a, state.r) * state.a);
    if (uFlexFrame.x > 0.5) {
        if (state.b < 0.5 || current.a < 0.001) {
            held = vec4(0.0); // completion owns newly invalid pixels
        } else {
            float relativeJump = abs(current.z - history.z) / max(0.05, abs(history.z));
            float change = smoothstep(0.04, 0.20, relativeJump);
            float weight = mix(0.36 * clamp(state.r, 0.0, 1.0), 1.0, change);
            vec3 xyz = history.a < 0.001 ? current.xyz : mix(history.xyz, current.xyz, weight);
            held = vec4(xyz, current.a);
        }
    }
    fragColor = TDOutputSwizzle(held);
}
""",
}


def _check(condition, message):
    if not condition:
        raise ValueError(message)


def _bindings(pipe):
    """Opt in only existing, visible previews of the known local wall TOPs."""
    bindings = []
    for name in ('window1', 'window2', 'window3'):
        node = pipe.op(name)
        if node is None or node.type != 'window' or not node.viewer:
            continue
        target = node.par.winop
        if str(target.mode) != 'ParMode.CONSTANT':
            continue
        top = target.eval()
        if top is not None and top.name in TARGETS and top == pipe.op(top.name):
            bindings.append((name, top.name, TARGETS[top.name]))
    return bindings


def _prepare(root, working_name, backup_path):
    _check(isinstance(working_name, str) and working_name.strip(), 'Name the exact saved 3080 stage')
    pipe, show, _, _ = ready._prepare_install(root, PROFILE, backup_path, working_name)
    folder = Path(rp._symbol('project').folder).resolve(strict=True)
    _check(folder == Path(__file__).resolve().parents[1] / 'projects' and
           rp._value(pipe.op('ROLE_BRIDGE'), 'Mode') == 'local' and
           show.par.Experience.eval() in ('installation', 'combined'),
           'Use a local 3080 installation stage in this checkout')
    host = pipe.op('SOURCES/STREAMDIFFUSION_ADAPTER/STREAMDIFFUSION_HOST')
    payload = host_api.selected_payload(host)
    _check(not show.par.Workerpid.eval() and not show.par.Sdstreamenabled.eval()
           and (payload is None or host_api.server_flags(payload) == (False, False)),
           'Stop the geometry worker and generator and disarm Send RGB to 3D first')
    old = show.op(NAME)
    source = Path(runtime.__file__).read_text(encoding='utf-8')
    compile(source, NAME, 'exec')
    if old is not None:
        _check(old.type == 'parexec' and old.fetch('managed_owner', None, search=False) == OWNER
               and not old.par.file.eval() and not old.par.syncfile.eval()
               and old.text.strip() == source.strip(), 'Occupied or edited render callback')
    bindings = old.fetch('preview_bindings', (), search=False) if old is not None else _bindings(pipe)
    render = pipe.op('POINT_RENDER')
    temporal = pipe.op('TEMPORAL_WORLD')
    _check(render is not None and render.op('POSITION_IN') is not None and temporal is not None,
           'Missing point render or temporal world')
    branches = []
    for side in ('INSTALLATION', *SIDES):
        suffix = '' if side == 'INSTALLATION' else '_' + side
        points = render.op('POSITION_TO_POINTS' + suffix)
        thin = render.op('VISIBLE_POINT_THIN' + suffix)
        _check(points is not None and thin is not None and points.type == 'topto'
               and thin.type == 'delete' and list(thin.inputs) == [points]
               and points.par.rgba.eval() == 'pactive'
               and render.op('VIEW_POSITION_' + side) is not None and render.op('COLOR_IN') is not None
               and points.par.input0top.eval() == render.op('VIEW_POSITION_' + side)
               and points.par.input1top.eval() == render.op('COLOR_IN')
               and thin.par.thinenabled.eval(), 'Unexpected point branch: ' + side)
        original = '1.0 - pow(max(0.0, 1.0 - parent().par.Pointkeep.eval()), 1.0 / 3.0)'
        _check(thin.par.thinrandom.expr == (SAMPLE + '[2]' if old is not None else original),
               'Custom point thinning: ' + side)
        for idx, axis in enumerate('xy'):
            enabled = getattr(points.par, 'overrideres' + axis)
            size = getattr(points.par, 'res' + axis)
            _check(str(enabled.mode) == 'ParMode.CONSTANT' and
                   bool(enabled.eval()) == (old is not None) and
                   (size.expr == SAMPLE + f'[{idx}]' if old is not None
                    else str(size.mode) == 'ParMode.CONSTANT'),
                   'Custom sampling resolution: ' + side)
        branches.append((points, thin))
    shaders = []
    for name, code in SHADERS.items():
        shader = temporal.op(name)
        dat = temporal.op(name + '_PIXEL')
        expected = code if old is not None else rp.SHADERS[name]
        _check(shader is not None and dat is not None and shader.par.pixeldat.eval() == dat
               and not dat.par.file.eval() and not dat.par.syncfile.eval()
               and dat.text.strip() == expected.strip(), 'Missing or edited shader: ' + name)
        _check(shader.seq.vec.numBlocks == 1 and
               str(shader.par.vec0name.mode) == 'ParMode.CONSTANT' and
               shader.par.vec0name.eval() == (UNIFORM if old is not None else '') and
               all((p.expr == expr if old is not None else str(p.mode) == 'ParMode.CONSTANT')
                   for p, expr in [(shader.par.vec0valuex, NEW), (shader.par.vec0valuey, VALID)]),
               'Custom shader uniforms: ' + name)
        shaders.append((shader, dat, code))
    return show, source, bindings, branches, shaders


def preview_install(root, *, working_name, backup_path):
    show, _, bindings, branches, shaders = _prepare(root, working_name, backup_path)
    return dict(status='preview', profile=PROFILE, already_installed=show.op(NAME) is not None,
                previews=bindings, branches=len(branches), shaders=len(shaders), saved=False)


def install(root, *, working_name, backup_path):
    """Preflight every edit before writing. No saves, worker launches or output rewiring."""
    show, source, bindings, branches, shaders = _prepare(root, working_name, backup_path)
    if show.op(NAME) is not None:
        runtime.sync_previews(show, bindings)
        return dict(status='already_installed', saved=False)
    callback = rp._ensure(show, 'parameterexecuteDAT', NAME, rp.BuildReport())
    callback.par.active = False
    callback.store('managed_owner', OWNER)
    callback.store('preview_bindings', bindings)
    callback.text = source
    callback.par.op = show.path
    callback.par.pars = 'Displaymode'
    callback.par.valuechange = True
    callback.par.onpulse = False
    callback.nodeX, callback.nodeY = -580, -300
    for points, thin in branches:
        points.par.resx.expr = SAMPLE + '[0]'
        points.par.resy.expr = SAMPLE + '[1]'
        points.par.overrideresx = True
        points.par.overrideresy = True
        thin.par.thinrandom.expr = SAMPLE + '[2]'
    for shader, dat, code in shaders:
        shader.par.vec0name = UNIFORM
        shader.par.vec0valuex.expr = NEW
        shader.par.vec0valuey.expr = VALID
        dat.text = code
    runtime.sync_previews(show, bindings)
    callback.par.active = True
    return dict(status='installed', profile=PROFILE, previews=bindings, saved=False)
