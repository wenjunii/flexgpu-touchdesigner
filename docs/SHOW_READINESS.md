# Show Readiness

`SHOW_CONTROL → Readiness` is a passive preflight for a **local installation**
(single, panoramic, or artistic walls). Use it to tell a generator preview
from a running 3D feed and to find the next check when a wall is blank or
frozen. It does not start or stop generation, change a route, force a render,
or verify the physical projector, audio device, image quality or headset.

| Readout | What it checks |
| --- | --- |
| Show Readiness / Next action | Live RGB/depth routing, generator gate, current geometry and active wall feeds; shows the first condition that needs attention. |
| Generator | The loaded host's public activity flags. A running server by itself is not streaming. |
| Geometry | The actual selected provider and bridge state. `Live` requires a fresh, uploaded atlas whose source frame ID advances and reaches the world. |
| Active wall TOPs | Cooked dimensions for the active layout against the configured width and height. All three feeds must be observed for a triple layout. |
| Audio / Interaction | Audio routing and depth-sensor validity, not listening or physical interaction acceptance. Intentional mute and disabled interaction are allowed. |

The first sample cannot establish progress. Let the selected wall outputs cook
and wait a few samples. Uncooked TOPs have unknown dimensions. A stale sample
shows `Observer not current`, or `Timeline paused — not live` while paused.
Resume the timeline or explicitly sample the observer. Split transport and
VR-only are outside this check. `Live` is a metadata check, not a visual verdict.

## Install in a separate machine-local working copy

If your machine-local rehearsal TOE already has the tab (for example, 3080
`.48`), skip installation. Otherwise preserve the accepted TOE and its launch
config. Open the accepted TOE in TouchDesigner and use **Save As** with a new
staging basename in the same `projects/` folder, such as
`FlexShow-readiness-stage-local-3080.toe`. A filesystem copy alone can reopen
under the original project name. Confirm the title bar shows the staging name
before installing. Keep stage names separate from any unnumbered TOE the
launcher uses; TouchDesigner may also refresh that companion on a numbered
Save As.

In the Textport, import the helper and locate the FlexGPU root (assuming the
working TOE is in the repo's `projects/` folder):

```python
from pathlib import Path
import sys
repo = Path(project.folder).parent
tdpath = str(repo / 'touchdesigner')
sys.path.insert(0, tdpath) if tdpath not in sys.path else None
import show_readiness as rd
root = op('/project1/flexgpu')
```

For a new 3080 staging copy, run the installer once, using the actual accepted
rollback file for your checkout:

```python
rd.install(root, expected_profile='3080ti_16gb', backup_path=repo / 'projects' / 'FlexShow-moge2-embody-podcast-local-3080.47.toe')
```

Paste into the Textport as individual statements (or wrap the complete snippet
in `exec(...)`). The install requires a distinct same-folder saved rollback
whose machine tag matches the live profile. It never saves the project. Open
the **main** Show Control under `WORKING_PIPELINE` (not the nested podcast
controls). Inspect the panel, then Save As a new 3080 version if accepted. Do
not copy that TOE or its local paths to a 4090/5090. On either workstation,
install from its own checkout against its own working copy and rollback using
its own profile (`4090` or `5090`). `rd.refresh(root)` takes a passive sample
while troubleshooting.

## Prepare a later 5090 update

**Preparation only.** Use one reviewed revision for the eight updates
#47–#54. The checked parent is #46 (`d8d04ba`), which already includes
Readiness, Show Ops, Rehearsal, the worker review and offline comparison.
This handoff does not patch Pillow. Recheck the
[dependency review](DEPENDENCY_MAINTENANCE.md) before any worker trial.

| PR | Included change |
| --- | --- |
| #47 (`a06728e`) | Save, preview, apply and undo named Show Looks. |
| #48 (`80dc053`) | Isolate 5090 looks and preview the first four panels. |
| #49 (`57edf27`) | Add Show Monitor and compare v3 workload measurements. |
| #50 (`0b557f6`) | Preview all five panels on 5090 and verify the recorded provider. |
| #51 (`0f15b30`) | Check optional Codex defaults. Never transfer local Codex or MCP settings. |
| #52 (`57169c6`) | Pin Transformers 5.27.1 for both Depth Anything paths. No installed environment travels with Git. |
| #53 (`b46b5cf`) | Introduce the source-only Git check. Its original baseline stops at #52; use the updated checker in this handoff. |
| #54 (`2fc4f42`) | Add 3080 Performance reports and rendering changes. Inventory only on the 5090; no workstation install. |

**For the 5090 agent, only when authorized:** verify the source as described
below, the accepted local rollback and the separate stage. If the
stage does not exist, get approval for a new staging Save As first. Run the
five-panel preview and #54 inventory. Report each action, any refusal, the
`pr54` section and the deferred worker and timing status. Stop for review
before installing, saving changes, updating packages, starting a worker, or
changing any output or launcher.

### Verify the reviewed source first

Confirm the intended workstation, FlexGPU checkout, GitHub origin and clean
`main` first. Obtain the full merge SHA **of the reviewed handoff PR containing
this checker** independently from GitHub. Do not use the current HEAD as its
own approval. If a source sync is authorized, fast-forward only to that
reviewed commit on origin/main. Stop on local edits, divergence, unavailable
history or a newer checkout. Never reset, downgrade or copy a laptop project.

From the checkout root, with Python 3.11+ and Git supporting `--no-lazy-fetch`:

```powershell
$reviewed = Read-Host 'Paste the full reviewed handoff merge SHA'
python -I -B .\tools\check_5090_handoff.py --expected-commit $reviewed
if ($LASTEXITCODE -ne 0) { throw 'Stop and review the source checkout' }
```

Only `verified_source_only` exits 0. The checker reads local Git, verifies
the eight first-parent commits, their #46 parent and the #54 tree, then permits
only the named handoff documentation, checker, preview, tests and release
script to differ. Require `preview_in_checkout=true` on the receiver. The
default #54 baseline predates the preview; use the reviewed **handoff**
merge SHA. A later revision missing the tracked preview or its local file
returns `stop_missing_handoff_preview`. Stop and review the checkout;
do not copy in a loose script or bypass the check.
The checker does not fetch, verify the remote or GPU, open TouchDesigner,
read private settings or install anything. Next run
`.\scripts\Test-FlexShowRelease.ps1 -Mode Quick` using the workstation's
separate test Python. The optional #51 defaults check is not a show requirement.

### Stage the controls with the existing workers

Preserve the accepted 5090 TOE, launcher, local profile, worker Python
paths, installed environments, and venue settings. Do not copy 3080 TOEs,
configs, private inputs, reports, or look files.

On the 5090, use native **Save As** to make a separate, same-folder staging
TOE with `5090` in its name. Leave audio muted, generation and workers stopped,
and existing output mappings alone. Finish/export pending rehearsals first.
Use a fresh TouchDesigner session and the Textport import snippet above.
Substitute the exact staging basename and actual accepted 5090 rollback:

```python
import show_ops as ops
import show_rehearsal as rehearsal
import show_looks as looks
import show_monitor as mon
import preview_5090_handoff as handoff
options = dict(expected_profile='5090',
               working_name='FlexShow-show-stage-local-5090.toe',
               backup_path=Path(project.folder) / 'FlexShow-accepted-local-5090.toe')
plan = handoff.preview(root, **options)
print(plan)
```

Use the actual versioned staging basename shown by TouchDesigner, not its
unnumbered companion. The preview checks the exact stage, same-folder 5090
rollback, main Show Control and both geometry bridge profiles, existing
generator host, local installation role, original wall TOPs, and ownership
of all five sets of controls, including the active look context. It checks
the public generator preview, synchronized source and XYZ paths without
opening a viewer or reading pixels. A rejection stops the rollout.

- `add_rehearsal_after_readiness` or `add_show_monitor_after_readiness`:
  add Readiness first. `refresh_readiness` on the monitor indicates an
  older recognized recorder. Unrecognized or externally linked code blocks
  the upgrade; do not overwrite it.
- `review_existing`: inspect the managed controls; do not reinstall. Earlier
  previews remain available, but do not check all five panels.
- `worker_candidates.status=deferred` and `timing_upgrade=deferred`: nothing
  was installed, audited, launched or activated. This is not a hardware,
  license or visual check.

#### Stop at the #54 inventory

`pr54.status=port_required` is expected even if both review lists are empty.
Report occupied Performance names or a render callback, a missing GPU index
or point controls, and the names in `review_point_branches` and
`review_temporal_shaders`. Do not clear conflicts. These checks inspect the
four public point routes and the two temporal shader references, not their
pixel values, shader behavior, calibrated windows or actual GPU identity.

Do **not** invoke `show_performance.install` or `render_efficiency_3080.install`
on the workstation. A future port needs its own 5090 device check, report
identity and comparison validation. Keep the 5090's point budget and viewer
settings. Establish a local v3 rehearsal baseline with each accepted worker
before evaluating any rendering changes. Use ordinary v3 reports, not laptop
Performance reports. A separate renderer trial should verify actual point
counts at two budgets, temporal recovery across cuts, and the single and
six triple views against the reference source. Keep projector mappings fixed.
Do not combine a renderer trial with a worker upgrade.

#### After separate approval for the five existing panels

Only after review and explicit approval, use `rd.install(root, **options)`
for missing Readiness and `ops.install(root, **options)` for missing Show Ops.
Then run `rehearsal.preview_install(root, **options)` and, if requested and
missing, `rehearsal.install(root, **options)`. For missing Show Looks, use
`looks.install(root, **options)` after its preview passes. Last, preview a
missing monitor with `mon.preview_install(root, **options)`. Only for
`add_show_monitor`, use `mon.install(root, **options)`. Use the **same**
explicit 5090 options throughout. The window starts closed and the monitor
does not change either geometry bridge. Do not save a partial install if
any guard or build fails.

Save a new 5090 candidate and cold-reopen it before changing worker packages.
Check recursive errors, the seven Readiness fields, all three Show Ops takes,
and the configured single and triple-wall TOP sizes. With the timeline running
but generation and audio off, use Start, Mark, wait for several samples, then
Finish & Export. Confirm the local `rehearsal-5090-*.json` has version
`flexgpu-show-rehearsal/v3` with 5090 samples and that an idle run is not
labeled live. Keep the launcher, Perform Mode, and projector mappings intact.

Check **Open Monitor** and **Close Monitor** on the new stage. With a live
source, verify the raw and synchronized previews and all seven render TOPs
(single, panoramic L/C/R, artistic L/C/R) at the intended 1920×1080 per
wall. Verify Standby stays on the program TOPs while the monitor shows the
upstream renders. Compare FPS with the viewer open and closed. If round
trip reads `n/a` with fresh results, the
[optional timing upgrade](#optional-round-trip-timing-for-older-embedded-bridges)
is a separate decision. Use the **5090** `options` for that procedure,
never the laptop examples. Do it before both trials or after both.

With the same staging TOE and existing workers, [try a fresh local
look](#save-and-recall-show-looks) on the 5090. Save it, change one creative
control, preview the diff, apply, and undo. Confirm that the file lives in
`runtime/show-looks/5090/`, and that Apply and Undo do not change routing or
the worker. Check the actual wall feeds with a fixed live source before
accepting the candidate. Keep the original TOE and launcher available.

### Review the worker pins separately

The candidate retains PR #42's OpenCV 5.1.0.95 and Hugging Face Hub 2.5.0 for
both providers. Depth Anything now targets Transformers 5.27.1; see the
[security review and remaining Pillow advisory](DEPENDENCY_MAINTENANCE.md).
The 3080 offline checks are not 5090 acceptance. Pulling source does not
install any package.
The installers' previews identify the local Python 3.11 and CUDA 12.8 wheel
targets; check those against the destination before installing. Verify the
reviewed checkout's manifests still match this safety review before creating
new candidate environments. Do not downgrade a working environment in place.

**PR #52 is a Depth Anything change.** Leave the accepted MoGe-2 environment
alone unless its earlier #42 update is also outstanding and separately approved.
Record the exact Python paths shown by both Depth Anything launcher previews
on the destination. Both normally use `.venv\depth-anything\Scripts\python.exe`.
If already on the reviewed pins, audit before considering another install.

At a later approved maintenance window, choose a fresh candidate name. Preview
first. Install only with separate approval by adding `-Install` to the relevant
initializer. Never reinstall into the working environment, copy a laptop
venv or use `-DownloadModel` when the verified local model is available.

```powershell
if (Test-Path -LiteralPath .\.venv\depth-anything-candidate-5090-pr52-review) {
    throw 'Choose an unused 5090 candidate name throughout'
}
.\scripts\Initialize-DepthAnything.ps1 -CandidateName 5090-pr52-review
```

After a separate install, use the destination's verified GPU index in place
of 0 if necessary. These are audits and previews only, not live starts:

```powershell
$ErrorActionPreference = 'Stop'
$gpu = 0
$depth = (Resolve-Path .\.venv\depth-anything-candidate-5090-pr52-review\Scripts\python.exe).Path
& $depth -I -B -m pip check
if ($LASTEXITCODE -ne 0) { throw 'Stop: inconsistent worker dependencies' }
.\scripts\Test-WorkerCandidate.ps1 -Provider depth_anything -Profile 5090 -WorkerPython $depth -AuditOnly -Report runtime/validation/5090-pr52-depth-audit.json
.\scripts\Start-DepthAnythingGeometryWorker.ps1 -Profile 5090 -GpuIndex $gpu -WorkerPython $depth
.\scripts\Start-DepthAnythingWorker.ps1 -Profile 5090 -GpuIndex $gpu -WorkerPython $depth -Capture mock
```

The current `-RunGpuSmoke` contract is 3080-only; do not use it to certify
the 5090. For a later live test, use the 5090's own GPU index and an explicit
`-WorkerPython` override for **one provider at a time**, without changing the
saved launcher. Follow the existing [5090 geometry start order](5090_MIGRATION.md#rebuild-inference-environments)
using the staging TOE and the destination's port and profile settings.
Keep `-WorkerPython $depth` for the trial; normal Show Control buttons launch
the default instead. The mock capture preview does not test a sensor. Before
changing a shared default, separately verify the sensor path with synthetic
input and, only if authorized, its actual camera. Until then keep both live
defaults unchanged. Keep the trusted generator and downstream mappings intact.
For a separate MoGe-2 trial follow [candidate staging](DEPENDENCY_MAINTENANCE.md#safe-staging-and-verification)
with a new 5090-tagged name, `-Profile 5090`, and metadata audit only.

### Compare accepted and candidate workers on the 5090

1. After checking the panels on the staged 5090 TOE, record a baseline using
   the **accepted** worker and its existing Python path. Use a repeatable
   workload and one provider at a time. Export the local v3 rehearsal report.
   An idle Start/Mark/Export check verifies the buttons only; it is not a
   usable live baseline.
2. In the **same staging TOE**, stop the accepted worker and start only the
   candidate for that provider with its explicit `-WorkerPython` path. Keep
   the generator source, input size, wall layout and dimensions, duration,
   monitor open/closed state and rehearsal actions the same. Use the same
   5090-local look. The comparator checks evaluated controls, not the preset
   name, viewer state, private settings, or worker executable. Verify the
   worker path yourself. If rehearsing recovery, use Standby and matching
   restart marks. Export a second local report. Repeat separately for the
   other provider.
3. Compare the two reports. Substitute the actual filenames shown at export
   for the examples below. Use `-ExpectedProfile 5090` so even two matching
   exports from the wrong profile suppress deltas. This checks recorded
   labels only. Add `-RequireMonitor` to reject older reports and require
   matching v3 workloads. Set `-ExpectedProvider moge2` or
   `-ExpectedProvider depth_anything` for the provider under test. This
   catches even two matching reports accidentally selected from the other
   provider. Do not combine this with `-AllowProviderChange`.

   ```powershell
   .\scripts\Compare-FlexShowRehearsals.ps1 `
     -Baseline .\runtime\validation\rehearsals\moge2-5090-accepted.json `
     -Candidate .\runtime\validation\rehearsals\moge2-5090-candidate.json `
     -ExpectedProfile 5090 -ExpectedProvider moge2 -RequireMonitor
   ```

`Review needed` is a reason to fix the rehearsal setup or collect better
samples, not to override the gates. A comparable result is evidence about
sampled timing, freshness, and recovery only. Verify actual wall content and
synchronized freshness in single, panoramic, and artistic layouts, manual
Standby/recovery, and a sustained thermal soak before requesting promotion.
Keep the accepted TOE and worker paths available for rollback. No preview,
audit, or comparison changes the launcher or promotes a candidate.
On failure, use Standby if needed, stop only the trial worker, and return to
the accepted local TOE and interpreter. Remove the override only if that was
the accepted default. Confirm fresh synchronized output before Return to Live.

## Rehearsal controls on the 3080

Use **SHOW_CONTROL → Rehearsal** to record without opening the Textport.
This is an optional add-on to the existing Readiness observer. It defaults
to the 3080; only an explicit, guarded [5090 staging install](#prepare-a-later-5090-update)
enables it there. It does not change Show Ops, wall feeds, timing, audio, or workers.

1. With the timeline running, set **Rehearsal Length** (default 120 seconds)
   and press **Start Rehearsal**. Check that the sample count rises. Pausing
   playback can leave gaps; it does not extend the recording window.
2. Select **Event to Mark**, then press **Mark Event** after the corresponding
   manual action. Use **Issue noticed**, **Standby taken**, **Worker restarted**,
   or **Returned to Live**. A marker is just a timestamp; it never takes a cue,
   restarts a worker, or writes a file.
3. Press **Finish & Export** at any time, including after sampling ends. This
   writes a new metadata-only JSON under `runtime/validation/rehearsals/` and
   shows its filename. If export fails, the run remains available for retry in
   the current session. Export before closing the project; the TOE does not
   store the run. No prompts, media, free-form notes, or local paths are logged.

Both v2 and v3 reports include elapsed times, readiness counts, wall settings,
sampled frame interval and geometry age p95, and the time from each **Worker
restarted** mark to the first observed healthy geometry and wall feeds under
the same sampled settings. No estimate is given when those settings were not
recently observed, they change, another restart intervenes, or recovery isn't
observed. This is sampled about once per second, not exact downtime, GPU
latency, or proof that visuals, audio, or a projector are healthy. A restart
marker alone does not prove that the feed dropped; check the readiness samples.
Keep the same source, layout, wall size, and test duration when comparing providers.

To add the tab to a separate 3080 staging TOE, open the reviewed `.49` with
Show Ops and Readiness, then use native **Save As** with a fresh basename in
`projects/`. TouchDesigner may append a version number; use the actual
basename in its title bar. Use the Textport import snippet above, then
substitute that staging name and the verified same-folder 3080 rollback:

```python
import show_rehearsal as rehearsal
options = dict(working_name='FlexShow-rehearsal-stage-local-3080.toe',
               backup_path=Path(project.folder) / 'FlexShow-show-ops-local-3080.49.toe')
print(rehearsal.preview_install(root, **options))
```

If the preview matches the intended copy, run `rehearsal.install(root, **options)`.
Keep the generator and workers off for the first control check. Try a short
recording, mark an issue, and export; the idle run should not count as live.
Verify zero new recursive errors before saving the separate candidate. The
installer does not save or retarget the launcher, and it refuses another
machine profile, a non-local installation, or an active rehearsal.

## Rehearse a show and a recovery

1. Select one geometry provider and the intended layout. Check wall width and
   height (normally 1920 × 1080 per wall). Start the trusted local generator
   in its native controls and inspect **Generation Preview**. Start only the
   selected geometry worker using its existing control. Enable **Send RGB
   to 3D** when the preview is good. Check the Readiness rows, then inspect
   the wall images: direction and perspective, distinct side views, usable
   seams, and no blank/stale feed or unintended duplicate plate.
2. With the show feed stable, use the Rehearsal controls above, or import
   `rd` and set `root` in the Textport using the first snippet above. Start a
   bounded metadata sample without reinstalling the panel:

   ```python
   rd.start_rehearsal(root, seconds=120)
   ```

   Close the Textport and let the show run. At the end (or to finish early):

   ```python
   rd.save_rehearsal(root, 'runtime/validation/rehearsal-moge2-3080.json')
   ```

   Use a new filename per run. No files are written until export. Sampling is
   at most once a second for 2–3,600 seconds; the recorder captures readiness
   states, frame IDs, result age and existing heartbeat frame timing. The p95s
   describe sampled data, not GPU inference latency. No images, prompts,
   audio, sensor frames, private paths or credentials are recorded.
3. During a **supervised rehearsal**, stop the selected geometry worker with
   the existing control. Check that `Live` clears and the world fails closed;
   check the rehearsed fallback cue yourself. Keep a reviewed still or demo
   cue ready to select manually. Restart only that worker when ready and
   verify the frame ID advances and the wall content recovers. Nothing in the
   Readiness tab switches feeds for you. Stop that worker before rehearsing
   the other provider; use a separate report.
4. After visual and recovery checks, run a supervised thermal soak on the
   real workload. If desired, check the intended GPU index with `nvidia-smi`
   and monitor temperature, memory and utilization locally (replace `0` if
   necessary; Ctrl+C to stop):

   ```powershell
   nvidia-smi --query-gpu=index,name --format=csv
   nvidia-smi -i 0 --query-gpu=timestamp,temperature.gpu,memory.used,utilization.gpu --format=csv -l 2
   ```

Only promote a rehearsal copy to the launcher once it has passed the user's
visual and recovery checks. Keep TOEs, calibration, recordings and rehearsal
reports out of Git.

## 3080 render efficiency upgrade

The local 3080 `.52` rehearsal file already contains both this upgrade and
the Performance tab. Skip the installers on that file. After a cold open,
verify the selected display and point budget, then run the
[Performance test](#3080-performance-test) from step 3. Keep the previous
launcher target available until live recovery and sustained thermal checks pass.

This optional installer targets an existing, backed-up **local 3080** stage,
not the 4090/5090 builds. It does not change the selected display, output
resolution, generator, worker profiles, projector destinations or launcher.
Stop generation and the geometry worker and disarm Send RGB to 3D first.
Follow the separate-stage and Textport setup below, then use your exact
staging filename and a different, known-good same-folder 3080 backup:

```python
import render_efficiency_3080 as efficiency
opts = dict(working_name='FlexShow-performance-stage-local-3080.1.toe', backup_path=repo / 'projects' / 'FlexShow-rehearsal-local-3080.51.toe')
print(efficiency.preview_install(root, **opts))
```

Check the reported preview targets, four branches and two shaders. Run
`print(efficiency.install(root, **opts))` only on that stage. Reject any
errors or unexpected targets; discard an incomplete stage without saving.
Check the results below before saving an accepted stage under a new name.

* **Display Mode** switches previously enabled `window1`–`window3` network
  previews that directly reference known wall feeds. In Single mode the
  artistic thumbnails no longer pull three full-resolution renders. Explicit
  viewers, open output windows and external consumers can still request them.
  Use the selected wall or `OUT_DISPLAY_ACTIVE` to drive the desired output.
* **Point Budget** caps the full-image sampling grid on each of the four
  TOP-to-POP branches. The native Max Points field is inactive in this input
  mode. Integer rounding can leave a few samples unused. `Pointkeep` is
  relative to the original source, not a second thinning of an already
  sparse grid. Check `VISIBLE_POINT_THIN` point counts at two budgets;
  a slider value alone is not proof. Keep `Pointkeep` and viewer state
  identical for comparisons: reports don't record those operator settings.
* **Scene changes**: the frame pulse gates both feedback shaders. Small color
  and depth differences still blend. Strong local changes take the new sample,
  and newly invalid depth releases the previous point while retaining the new
  RGB for completion. Compare source and completed color across a scene cut,
  check geometry and all wall views, then run a Performance test. This does
  not change the separate StreamDiffusion host smoothing control.

## 3080 Performance test

This optional tab is for the local **RTX 3080 Ti Laptop** installation only.
It works independently of Show Monitor and Rehearsal. It does not replace an
existing observer, change quality, start a worker, take a cue or auto-save.

1. Keep the known-good `.toe` as rollback. In a fresh TouchDesigner session,
   use **Save As** to create a distinct stage in this checkout's `projects/`
   folder. Use a new basename, not the launcher's companion file. Confirm the
   title bar. Run the [Textport setup](#install-in-a-separate-machine-local-working-copy)
   through `root = op('/project1/flexgpu')`, then use your actual filenames:

   ```python
   import show_performance as perf
   opts = dict(working_name='FlexShow-performance-stage-local-3080.1.toe', backup_path=repo / 'projects' / 'FlexShow-rehearsal-local-3080.51.toe')
   print(perf.preview_install(root, **opts))
   ```

2. Check for `add_performance_tab` and `3080ti_16gb`. Only then run
   `print(perf.install(root, **opts))`. Check recursive errors and the
   **main SHOW_CONTROL → Performance** page. Discard an incomplete stage
   without saving. Occupied names, other profiles and split transport are refused.
3. Start generation and the selected worker as usual. Verify synchronized
   imagery, then keep the selected wall feeds cooking. Leave **Duration** at
   120 seconds for a first comparison. **TD FPS target** is a reference for
   suggestions, not a frame limiter. Both settings are captured at Start.
4. Press **Start Performance Test**. The first samples establish progress.
   Sampling stops at the duration or on **Finish & Export**. Press that button
   even after expiry to write `runtime/validation/rehearsals/performance-3080-*.json`.
   Retry a failed export before closing TD. Unexported tests live in memory
   only. **Last export** shows peak temperature, the fraction of known
   samples with thermal slowdown, and how many had a known result.
   Reports contain sampled metadata, not images, prompts, raw status
   strings, device IDs or local paths.

| Reading | Interpretation |
| --- | --- |
| TD FPS | Perform CHOP sample. It can differ from both generation and geometry cadence. |
| Generator FPS | FPS reported in the selected generator's public Status while streaming, not a configured cap or proof of unique frames. Unrecognized, paused or missing status is unavailable. |
| Geometry Hz | Change in accepted worker results divided by elapsed time, gated by fresh valid results. Not a count of renders or unique projected images. A stale bridge, counter reset, provider switch or long gap needs a new baseline. |
| Device VRAM, GPU load and temperature | Device-wide readings from the selected physical GPU, including other processes. The separate rehearsal GPU-memory metric comes from TD. |
| Thermal slowdown | NVIDIA software and hardware thermal flags. Active means the driver reported a thermal event at that sample. Missing flags do not prove the absence of throttling. Power limits are not thermal events. |

The test samples about once a second. One bounded background query of
Windows System32 `nvidia-smi.exe` may be in flight; no driver query runs
on the TD thread. Readings can lag one poll. A missing utility, unknown
device, unsupported field or timeout can leave readings at `n/a`.
Check **Possible bottleneck** and **Suggested check** as hints only.
For example, if thermal slowdown is active, check cooling before increasing
point density. If TD FPS is low with high GPU load, try fewer points first,
keeping the walls at 1920×1080. Verify motion and detail yourself.

For [offline comparison](#compare-two-rehearsal-exports), use two Performance
exports with matching workload and viewer state. The v3 reports include a
`flexgpu-performance/v1` extension. The comparator recalculates all changes
from samples; each extra metric needs at least 20 readings and 80% coverage
in each test. Thermal percentage counts samples with a known result, not
elapsed time. Two short tests do not replace a sustained thermal soak or
inspection of every wall. Save an accepted stage separately; keep the
original launcher and workstation projects untouched.

## 3080 Show Monitor

Use a **separate 3080 staging copy** with the existing Readiness observer
and Rehearsal controls. The optional monitor starts closed. It never opens a
generator, launches workers, takes Standby/Live, saves a TOE, or changes a
projector mapping. For the workstation, use the [explicit 5090
handoff](#prepare-a-later-5090-update) instead of these 3080 options.

1. Use the [staging procedure](#install-in-a-separate-machine-local-working-copy)
   with the reviewed source checkout. Close or export any pending rehearsal.
   Keep the saved original alongside the differently named staging TOE.
   Start a fresh TD session so the installer and its imports come from that
   checkout. Run the Textport setup above, then adapt **both** example names:

   ```python
   import show_monitor as mon
   opts = dict(working_name='FlexShow-monitor-stage-3080.1.toe',
               backup_path=repo / 'projects' / 'FlexShow-moge2-embody-podcast-local-3080.51.toe')
   print(mon.preview_install(root, **opts))
   ```

2. Verify `add_show_monitor` and the Readiness refresh flag. After review,
   run `print(mon.install(root, **opts))` **only in that stage**. The installer
   embeds the updated observer and adds the **Show Monitor** page and
   `WORKING_PIPELINE/SHOW_MONITOR` bank. It refuses occupied names or
   unrecognized Readiness source. On an incomplete install discard the
   unsaved stage. Do not rerun over an existing monitor.
3. In the main **SHOW_CONTROL → Show Monitor**, press **Open Monitor**.
   Compare the generator preview before smoothing with synchronized RGB,
   then the single point-cloud wall or the selected three wall feeds. The
   single view uses only the center tile. Close with **Close Monitor** or the
   viewer's X. The panel references only upstream render TOPs. **Program**
   shows the selected Show Ops route, not proof of what a projector displays.
   It reads **Unverified** without a recognized Show Ops bank.
4. Check recursive errors, FPS with the window closed/open, and the generator,
   depth and wall images with both providers. Check every single, panoramic,
   and artistic feed, orientation and seams, and confirm that Standby stays
   on the audience outputs while the preview remains upstream. Opening a
   viewer can cause those TOPs to cook. Keep its state the same in both
   rehearsals. Cold-reopen a new accepted staging save before considering
   any launcher change. No visual or performance acceptance is implied.

The installed sampler uses the existing roughly one-second Readiness poll,
including when the window is closed. It reads TD FPS and GPU memory from a
[Perform CHOP](https://docs.derivative.ca/Perform_CHOP). These samples are
not per-worker VRAM accounting. No pixel readbacks or external GPU polling.
**Age** measures time since a result arrived. **Round trip** measures from
the local geometry request's array capture through processing and receipt of
the matching result, not model-only inference or final display latency. Missing
metrics read `n/a`; a stale result is not a current latency measurement.

### Optional round-trip timing for older embedded bridges

Skip this if timing already works or the bridges must stay running. A
monitor install **does not** rewrite the two geometry bridges. On the
separate machine-local stage, stop both workers, disable both bridges, wait
for both results to become invalid and finish/export any rehearsal. Use
`opts` from the 3080 example or set `opts = options` from the 5090 handoff
after verifying the actual current staging name and rollback. Preview first:

```python
print(mon.upgrade_timing(root, **opts))
```

An empty list means no update is needed. If the named public bridge DATs
are expected and the update is approved, run
`print(mon.upgrade_timing(root, apply=True, **opts))`. It checks both
embedded sources and their checkout before replacing either. If rejected,
leave them alone; the rest of the monitor works without round-trip data.
Check errors and restart only the selected bridge and worker in the usual order.

## Compare two rehearsal exports

Run the read-only comparison from PowerShell. Substitute two actual reports
from the same workstation. If comparing MoGe-2 against Depth Anything, run
each separately and keep the generator source, input resolution, wall layout,
wall size, and rehearsal actions the same.

```powershell
.\scripts\Compare-FlexShowRehearsals.ps1 `
  -Baseline .\runtime\validation\rehearsals\moge2-3080.json `
  -Candidate .\runtime\validation\rehearsals\depth-anything-3080.json `
  -AllowProviderChange
```

For two runs with the same provider, omit `-AllowProviderChange`. To require
a specific provider on **both** sides, use `-ExpectedProvider moge2` or
`-ExpectedProvider depth_anything` (Python: `--expected-provider`). This
checks the recorded provider even when filenames suggest something else.
The tool reports coverage, fractions of observed live and stale samples, sampled
frame interval and geometry age p95, and each marked restart's time to an
observed live sample. Change is candidate minus baseline. An unobserved
recovery stays unknown. It shows a recovery delta only for one measured restart
in each run; check multi-restart results individually.

If PowerShell startup is slow, the same read-only comparison is available
directly from the repository root with Python. Use the actual report paths:

```text
python -B tools/compare_rehearsals.py --baseline runtime/validation/rehearsals/baseline.json --candidate runtime/validation/rehearsals/candidate.json --expected-profile 3080ti_16gb --require-monitor
```

With the local monitor installed, **v3** also reports sampled mean TD FPS,
peak sampled GPU memory and p95 geometry round trip. It verifies stable
generator and reconstructed XYZ sizes, geometry resolution, preserve-aspect
setting, capture rate, point budget, completion and an evaluated look
fingerprint. This uses the active layout's Show Looks controls including
the active provider's scale, not a preset filename. Manual edits count
even without the Show Looks tab. A missing or changed condition suppresses
deltas. Provider A/B permission does not override a different scale or
other differences. Two **v2** reports keep their previous checks with a
warning; mixed v2/v3 runs require review. Use `-RequireMonitor` (Python:
`--require-monitor`) to require **two v3 reports**, even for a provider A/B.
Omit that switch when intentionally comparing older v2 exports. It does
not require the viewer to stay open or the optional bridge timing update.
Neither format proves identical imagery or checks settings inside a private TOX.

Changes are suppressed when a recorded profile, wall layout or size differs,
settings change during a run, restart counts differ, or either run never
observed live wall feeds. Use at least 20 samples and 80% coverage (roughly one
sample per second) in both runs; the shorter elapsed window must be at least 90%
of the longer one. Each timing delta needs at least 20 measured values per run.
These are comparison gates, not acceptance thresholds. Different GPU profile
labels cannot be compared, even with `-AllowProviderChange`. To require an
exact recorded label for both files, pass `-ExpectedProfile 3080ti_16gb` or
`-ExpectedProfile 5090` as appropriate. This does not inspect the GPU.

Add `-Json` for a metadata-only summary on stdout. Status codes: `0` comparable,
`1` review needed (shows values without deltas), `2` invalid or missing input.
The script doesn't change either report, write files, open a TOE, or start a
worker. Export a new report if you only have a v1 file. The measurements don't
verify identical source content or generator settings, prove actual downtime,
or replace inspection of wall visuals and a thermal soak. Keep reports and any
redirected summary in local ignored storage.

## Save and recall Show Looks

**Show Looks** is an optional tab on the main `SHOW_CONTROL`. It stores
creative settings in ignored local JSON under `runtime/show-looks/3080ti_16gb/`
for the default 3080 install or `runtime/show-looks/5090/` for an [explicit,
guarded 5090 stage](#prepare-a-later-5090-update). It does not store a TOE, a
prompt, an image, or a worker or model path. Do not move these files between
workstations. A look labeled for another profile is rejected even if copied
into the current profile's directory.

### Install on a separate 3080 stage

Leave generation and workers stopped for installation. Keep the accepted
3080 TOE and launcher unchanged. Use native **Save As** to create a new 3080
staging basename in this checkout's `projects/` folder, beside its verified
rollback TOE. Use the earlier Textport import snippet to set `repo` and
`root`, then substitute the actual stage and backup filenames:

```python
import show_looks as looks
options = dict(working_name='FlexShow-looks-stage-3080.1.toe',
               backup_path=Path(project.folder) / 'FlexShow-accepted-3080.toe')
print(looks.preview_install(root, **options))
```

The preview does not install anything. Verify `add_show_looks`, the active
3080 profile and local installation, and the intended provider/layout. If
approved, run `looks.install(root, **options)`. This adds a parameter page
and a small `WORKING_PIPELINE/SHOW_LOOKS` DAT bank only. It does not save,
apply a look, start a worker, or reroute outputs. If it
refuses the stage or reports an incomplete installation, stop and do not
save over the accepted TOE. An existing Look bank is not reinstalled in place.

### Save, preview, apply, undo

1. Set the creative controls on the separate stage. In **Show Looks**, enter
   a name such as `crisp-wrap-moge2` and press **Save Look**. An existing name
   is never overwritten. Protected or missing controls are listed in
   `SHOW_LOOKS/LOOK_DIFF` and omitted. Pick different names for each look.
2. Select a saved name and press **Preview Changes**. Inspect `LOOK_DIFF`
   for the context and each changed control's current and saved values.
   A look must match the installed profile, active geometry provider, layout,
   configured wall size, and completion mode. These settings are checked,
   not changed by a look. A saved control that is now bound, exported,
   expression-driven, read-only, or disabled prevents application.
3. Press **Apply Look** only after reviewing the diff. A change to the saved
   values, the context, or the sampled controls invalidates the preview. If
   application fails or readback differs, the prior editable values are
   restored; stop without saving if rollback cannot be verified.
4. **Undo Last Apply** reverses the most recent successful application in
   this session, provided the context and modified values still match. It
   will not wipe out later manual edits. On a cold reopen, use a fresh preview;
   old diff text on disk is not approval, and undo state is not saved.

The snapshot covers the point size and global scale, **only the active
provider's** scale, fog density, and grade. With a triple layout it also
captures the three wall pans/scales and the selected layout's framing. The
global controls and the pans/scales shared by both triple layouts still carry
over if you switch layouts; there is no automatic look recall. It excludes
routing, quality and geometry budgets, audio, workers, sensors, and calibration.

For live acceptance, keep the project off the audience feeds or in manual
Standby. Rehearse two distinct looks with a fixed source on the local stage.
Check recursive errors and visually compare the synchronized source reference
and the single, panoramic left/center/right, and artistic left/center/right
outputs before applying, after applying, and after undoing. Repeat for each
provider separately. The local source tests check value rollback, not pixels,
physical projectors, GPU performance, or venue acceptance. Do not promote or
save over the accepted TOE based on those tests.

## Manual audience program and wall setup

The optional **Show Ops** tab on main `SHOW_CONTROL` controls a separate
program bank at `WORKING_PIPELINE/SHOW_OPS`. It is not part of the Readiness
monitor and does not respond automatically to stale geometry.

- For one wall, use `OUT_PROGRAM_SINGLE`. For three, use `OUT_PROGRAM_LEFT`,
  `OUT_PROGRAM_CENTER`, and `OUT_PROGRAM_RIGHT`, in that order. The live input
  for the three TOPs follows the current Panoramic Wrap or Artistic layout.
  These are four independent wall TOPs, not a stretched mosaic.
- Review the `STANDBY_*` TOPs first. **Take Standby** switches the four program
  TOPs to a quiet static graphic (three contiguous panels in a triple layout).
  It does not stop geometry generation or change audio, prompts, or clocks.
- **Show Wall Test Card** sends the labeled grid, crop guides, gray steps,
  up arrow, and asymmetric top-left marker to the program bank. Inspect it on
  each wall for rotation, mirroring, cropping, and assignment. It does not
  perform warp, blend, color matching, or projector synchronization.
- **Return to Live** returns the program bank to the original render TOPs.
  Preview the current live output and check Readiness first. This is manual,
  including if the underlying feed is empty. `Audience Program` reports the
  selected route; the separate Readiness tab still reports the upstream feed.

Existing `OUT_INSTALLATION`, `OUT_TRIPLE_*` and Perform Mode mappings are
unchanged. Test the new program TOPs in viewers first. Only remap the venue's
projector/LED inputs to them after review; using the old TOPs bypasses all
three Show Ops buttons. Do not display a test card to the audience by accident.

For a separate 3080 staging TOE, follow the native Save As instructions above,
then run this in the same Textport session (substitute the exact staging name
and verified same-folder 3080 rollback path):

```python
import show_ops as ops
ops.install(root, expected_profile='3080ti_16gb',
            working_name='FlexShow-show-ops-stage-local-3080.toe',
            backup_path=Path(project.folder) / 'FlexShow-moge2-embody-podcast-local-3080.48.toe')
```

The installer does not save, start any worker or generator, or repoint the
launcher. If your local `.49` already has Show Ops, use that copy and skip
installation. During supervised rehearsal, take Standby **before** stopping
the selected geometry worker. Keep an original live-render TOP open on an
operator monitor so Readiness can observe it cooking during recovery.
Restart only that worker, confirm the synchronized result advances, and
inspect the live content before pressing **Return to Live**. Repeat with the
other provider separately. Test the single wall and both triple layouts,
verify all active feeds are the configured size, and check the intended audio
and cue route before accepting the candidate. Preserve the previous launcher
target as a rollback when deliberately promoting a stage.
