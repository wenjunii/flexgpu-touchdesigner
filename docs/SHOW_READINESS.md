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

This handoff builds on the combined Readiness/Show Ops preview (PR #41),
the Rehearsal controls (PR #43), and the reviewed worker pins (PR #42).
Review source and run `.\scripts\Test-FlexShowRelease.ps1 -Mode Quick`
during preparation. Quick exercises the complete staged preview and simulated
5090 recovery without opening a TOE or testing the GPU. Nothing in this
runbook should be applied to the 5090 until the rollout is authorized.

### Stage the controls with the existing workers

When authorized, use the 5090's own checkout and sync reviewed source that
contains these three merges and `show_rehearsal.preview_5090_handoff`.
Fast-forward only a clean compatible branch; stop for review if local work
or divergence is present. Preserve the accepted 5090 TOE, launcher, local
profile, installed environments, and venue settings. Do not copy the 3080
TOEs (including `.51`), configs, private inputs, or reports to this machine.

On the 5090, use native **Save As** to make a separate, same-folder staging
TOE with `5090` in its name. Leave audio muted and generation stopped. Use the
Textport import snippet above, then substitute the exact staging basename and
the actual accepted 5090 rollback file:

```python
import show_ops as ops
import show_rehearsal as rehearsal
options = dict(expected_profile='5090',
               working_name='FlexShow-show-stage-local-5090.toe',
               backup_path=Path(project.folder) / 'FlexShow-accepted-local-5090.toe')
print(rehearsal.preview_5090_handoff(root, **options))
```

Use the actual versioned staging basename shown by TouchDesigner, not its
unnumbered companion. The preview checks the exact stage, same-folder 5090
rollback, main Show Control and both geometry bridge profiles, existing
generator host, local installation role, original wall TOPs, and ownership
of all three sets of controls. `add_rehearsal_after_readiness` means the
observer has to be installed first. `worker_candidates.status=deferred`
means no environment was installed, audited, or activated. A rejection stops
the rollout before installation. The preview does not create operators,
start workers, save, or verify a physical GPU, license, or wall feed. The
original two-panel `ops.preview_handoff(root, **options)` remains available.

Only after review and explicit approval, use `rd.install(root, **options)`
for missing Readiness and `ops.install(root, **options)` for missing Show Ops.
Then run `rehearsal.preview_install(root, **options)` and, if requested and
missing, `rehearsal.install(root, **options)`. Use the **same** options for all
three. Verify existing managed controls instead of reinstalling them blindly.
Do not save a partial install if any guard or build fails.

Save a new 5090 candidate and cold-reopen it before changing worker packages.
Check recursive errors, the seven Readiness fields, all three Show Ops takes,
and the configured single and triple-wall TOP sizes. With the timeline running
but generation and audio off, use Start, Mark, and Finish & Export. Confirm a
local `rehearsal-5090-*.json` is created and that an idle run is not labeled
live. Keep the current launcher, Perform Mode, and projector mappings intact.

### Review the worker pins separately

The reviewed PR #42 pins are OpenCV 5.1.0.95 and Hugging Face Hub 2.5.0 for
both providers, and Transformers 5.24.1 for Depth Anything. The 3080 offline
checks are not 5090 acceptance. Pulling source does not install any package.
The installers' previews identify the local Python 3.11 and CUDA 12.8 wheel
targets; check those against the destination before installing.

On the 5090, at a later approved maintenance window, preview the two fresh
candidate names first. Add `-Install` only then; do not use `-DownloadModel`
if the existing verified model is available. Do not reinstall into the
working environment or copy a 3080 venv.

```powershell
.\scripts\Initialize-MoGe2.ps1 -CandidateName 5090-dec2026-review
.\scripts\Initialize-DepthAnything.ps1 -CandidateName 5090-dec2026-review

# After the separate installs, audit without starting workers:
$moge = (Resolve-Path .\.venv\moge2-candidate-5090-dec2026-review\Scripts\python.exe).Path
$depth = (Resolve-Path .\.venv\depth-anything-candidate-5090-dec2026-review\Scripts\python.exe).Path
.\scripts\Test-WorkerCandidate.ps1 -Provider moge2 -Profile 5090 -WorkerPython $moge -AuditOnly
.\scripts\Test-WorkerCandidate.ps1 -Provider depth_anything -Profile 5090 -WorkerPython $depth -AuditOnly
```

The current `-RunGpuSmoke` contract is 3080-only; do not use it to certify
the 5090. For a later live test, use the 5090's own GPU index and an explicit
`-WorkerPython` override for **one provider at a time**, without changing the
saved launcher. Follow the existing [5090 geometry start order](5090_MIGRATION.md#rebuild-inference-environments)
using the staging TOE and the destination's port and profile settings. Add
`-WorkerPython $moge` to `Start-MoGe2Worker.ps1` or `-WorkerPython $depth` to
`Start-DepthAnythingGeometryWorker.ps1`. Leave the separate audience-camera
worker unchanged. Keep the trusted generator and downstream output mappings
as they were. Compare the accepted worker against its candidate in the staging
TOE. Verify synchronized freshness, original render and program TOPs in
single, panoramic, and artistic layouts, manual Standby and recovery, and a
sustained thermal soak. Keep the accepted TOE and worker paths as rollback;
switch back to those if any gate fails. No preview, source sync, or audit
promotes a candidate automatically.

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

The v2 report includes elapsed times, readiness counts, wall settings,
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

## Compare two rehearsal exports

Run the read-only comparison from PowerShell. Substitute two actual v2 reports
from the same workstation. If comparing MoGe-2 against Depth Anything, run
each separately and keep the generator source, input resolution, wall layout,
wall size, and rehearsal actions the same.

```powershell
.\scripts\Compare-FlexShowRehearsals.ps1 `
  -Baseline .\runtime\validation\rehearsals\moge2-3080.json `
  -Candidate .\runtime\validation\rehearsals\depth-anything-3080.json `
  -AllowProviderChange
```

For two runs with the same provider, omit `-AllowProviderChange`. The tool
reports sample coverage, fractions of observed live and stale samples, sampled
frame interval and geometry age p95, and each marked restart's time to an
observed live sample. Change is candidate minus baseline. An unobserved
recovery stays unknown. It shows a recovery delta only for one measured restart
in each run; check multi-restart results individually.

Changes are suppressed when a recorded profile, wall layout or size differs,
settings change during a run, restart counts differ, or either run never
observed live wall feeds. Use at least 20 samples and 80% coverage (roughly one
sample per second) in both runs; the shorter elapsed window must be at least 90%
of the longer one. Each timing delta needs at least 20 measured values per run.
These are comparison gates, not acceptance thresholds. Different GPU profile
labels cannot be compared, even with `-AllowProviderChange`.

Add `-Json` for a metadata-only summary on stdout. Status codes: `0` comparable,
`1` review needed (shows values without deltas), `2` invalid or missing input.
The script doesn't change either report, write files, open a TOE, or start a
worker. Export a new report if you only have a v1 file. The measurements don't
verify identical source content or generator settings, prove actual downtime,
or replace inspection of wall visuals and a thermal soak. Keep reports and any
redirected summary in local ignored storage.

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
and cue route before accepting the candidate. Keep `.47` as the accepted
launch target until deliberate promotion.
