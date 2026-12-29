# FlexGPU TouchDesigner world scaffold

This repository is a deployment and TouchDesigner starter scaffold for a
real-time generated point world.  It supports:

- NVIDIA RTX 3080 Ti Laptop 16 GB, RTX 4090 24 GB, and RTX 5090 32 GB tiers.
- One GPU, two GPUs in one Windows computer, or two networked computers.
- Configuration branches for installation, VR, and combined experiences.
- Single, panoramic three-surface, and artistic three-angle installation
  outputs from one metric point world.
- Selectors for thick-points/fog, procedural backfill, and hybrid completion.
- Calibrated depth, frame-aware confidence/age persistence, and deterministic
  commissioning data for adapter development.
- A role-gated atomic RGB/raw-depth/mask/confidence atlas bridge for dual-GPU
  and two-machine preview pipelines, keeping AI generation off the world/render
  GPU.
- A default-off, replaceable no-RGB audience-sensor bridge plus optional laptop
  webcam/Depth Anything V2 Small rehearsal worker.
- Selectable MoGe-2 or Depth Anything V2 Small generated-image geometry,
  isolated from the audience-sensor path.

It does **not** bundle StreamDiffusionTD, a depth sensor SDK, an OpenXR/OpenVR
headset runtime, or model weights. The built-in demo generators make the point
world visible without those dependencies. Later, replace the labelled source
TOPs with outputs from your own `StreamDiffusionTD.tox`; the downstream TOP
contracts stay the same. Pinned external MoGe-2 and Depth Anything V2 Small
workers plus default-off live TouchDesigner bridges are included for
image-derived generated geometry, while checkpoints remain explicit ignored
local downloads. Real sensor input,
headset submission, SHARP, and Gaussian inference are user-supplied adapters.

## Prerequisites

- Windows 10/11 with PowerShell 5.1 or newer.
- An NVIDIA driver that provides `nvidia-smi`.
- TouchDesigner 2025. Build 2025.32820 is the current live-validated baseline.
  Build 2025.33060 may be installed side-by-side, but remains a compatibility
  candidate until a copied local project passes the in-process validator and
  hardware smoke/soak checks. Never upgrade the only show copy in place.
- Python 3.11+ for the isolated workers and source release tests (Pillow 13).
  The dependency-free launcher still accepts Python 3.10 or TouchDesigner's
  bundled runtime for JSON; TOML configuration requires `tomllib` (3.11+).

Dependency candidates retain Python 3.11-compatible NumPy/SciPy series;
routine numeric updates are patch-only while security updates remain enabled.
The OpenCV 5.1.0.95, Hugging Face Hub 2.5.0, and Transformers 5.27.1
candidate pins are separate from installed show workers.
See [isolated dependency maintenance](docs/DEPENDENCY_MAINTENANCE.md); pulling
source does not upgrade either machine's environment or modify a working TOE.

## What is included

```text
.github/workflows/  Windows CI for tests, benchmark smoke, and script parsing
config/             validated show profiles and quality presets
docs/               architecture and WorldBus protocol
integrations/embody/ checked public FlexGPU context for the local TD Knowledge MCP
scripts/            Windows lifecycle, release verification, and guarded sync
src/flexgpu/         planner, adaptive governor, telemetry, and WorldBus reference
tests/               runtime, transport, configuration, and publication tests
tools/               launcher, commissioning/profile, benchmark, WorldBus, sync checks
projects/            tracked FlexShow.toe starter plus ignored local-build path
touchdesigner/       TD 2025 bootstrap source and integration guide
```

## Current implementation status

| Area | Status |
| --- | --- |
| GPU discovery, tier selection, process planning and affinity | Implemented and tested |
| Safe preview/start/identity-verified stop | Implemented and tested on Windows |
| `FlexShow.toe` component layout and runtime parameters | Tracked v1.2.1 synthetic starter rebuilt in TouchDesigner 2025.32820 |
| TouchDesigner build compatibility | 2025.32820 live-validated and retained as the show baseline; 2025.33060 is selectable side-by-side but not yet accepted for show use |
| Calibrated depth, frame-aware temporal lifecycle, metric interaction, fog and procedural backfill | Implemented and synthetic combined-mode validated in TouchDesigner; physical calibration is still required |
| Dual-role direct image bridge | Atomic RGBA32F RGB/raw-depth/mask/confidence atlas; loopback Touch TCP is turnkey for two local GPUs, while Shared Mem is an explicit-metadata advanced path |
| WorldBus validation, newest-frame queue, heartbeat and replay | Dependency-free full-contract Python reference; distinct from the built-in image-only bridge |
| Adaptive quality and telemetry | Offline governor/benchmark plus live TD frame-start bindings, JSONL capture, and final summary |
| Commissioning and calibration | Deterministic synchronized demo/inspection tools and strict calibration contract; no physical sensor or venue calibration claim |
| Local GPU placement | Read-only `nvidia-smi` snapshot and starting recommendation; not a benchmark or scheduler |
| Process status, readiness and AI recovery | Atomic TouchDesigner application heartbeat, read-only alive/ready/stale status, bounded readiness waits, and operator-authorized recovery of a separate AI role; not an autonomous watchdog |
| StreamDiffusionTD and sensor SDK | Labelled manual boundaries plus opt-in private `.tox` loading with safe demo/simulated fallback; paid/private components remain excluded |
| Live MoGe-2 generated geometry | Pinned offline worker, newest-only synchronized atlas, strict camera/frame metadata, and default-off TD bridge implemented; real worker, local `.toe` path, and cold-reopen runtime imports live-accepted on the 3080 Ti Laptop, then migration-checked at 512 geometry and 15 FPS capture on the RTX 5090 |
| Depth Anything generated geometry | Selectable default-off alternative using the same synchronized generated RGB/depth atlas boundary, isolated ports, frozen relative-depth slab, fail-closed routing, and provider-specific reconstruction calibration; live-accepted with single, panoramic, and artistic 1920x1080 outputs on the 3080 Ti Laptop, then migration-checked at about 12 accepted geometry FPS on the RTX 5090 |
| Embody/knowledge MCP integration | Project-scoped context, privacy rules, output audit order, and local MCP configuration implemented and used against an ignored working TOE; Embody remains optional and untracked |
| Temporary laptop audience sensor | Default-off result-only TD bridge and optional Depth Anything V2 Small webcam worker implemented; mirrored live interaction, RGB-free transport, stale zero-gating, 5 Hz rehearsal, and gentler force tuning live-accepted on the 3080 Ti Laptop; paid-app and physical-sensor acceptance remain future local gates |
| Installation and VR | Unchanged single display, selectable three-surface panoramic wrap, artistic multi-angle outputs, parallel-camera stereo textures, and a default-off desktop mock head/hand rehearsal path; projector warping/blending, Quest/OpenXR runtime pose/input, compositor submission, and physical validation are still user-supplied |
| SHARP and Gaussian reconstruction | Disabled external-worker adapter contracts; inference is not bundled |

Experience and completion flags select the corresponding branches. The
working pipeline is a practical prototype and integration baseline, not a
calibrated projection system or headset application.

The builder sources and tracked synthetic `projects/FlexShow.toe` are version
`1.2.1`. The canonical project was rebuilt and its combined installation/stereo
branches passed the strict local validator in TouchDesigner 2025.32820 on an
RTX 3080 Ti Laptop 16 GB GPU. This was a short synthetic operator check, not a
performance or venue test. An ignored local working TOE has since been
live-accepted with the user's private StreamDiffusionTD component, the external
MoGe-2 worker, and the temporary webcam/Depth Anything rehearsal sensor on that
laptop. The tracked canonical project has not been validated with a physical
depth sensor, projection/LED mapping, an OpenXR/OpenVR compositor, or a headset.
The local acceptance publishes no private component and establishes no physical
metric, venue, or VR correctness. Treat all GPU budgets as commissioning
starting points until the target system passes thermal, latency, visual, and
failover soaks.

The 2026-07-20 RTX 5090 migration check used TouchDesigner `2025.32820`, a
private StreamDiffusionTD component, MoGe-2, and Depth Anything V2 Small in an
ignored local working project. Both geometry providers produced live changing
point clouds through the existing 512x512 geometry and 5760x1080 panoramic
output contracts with zero invalid required outputs, managed operator errors,
or shader errors in the bounded scan. The Depth Anything sample used about
12.3/32.6 GB VRAM at 77% utilization. This was a short functional test, not a
thermal, projector, interaction, or venue acceptance. The latest working TOE,
private components, weights, logs, and machine-local configuration remain
untracked.

### Verified v1.2.1 synthetic baseline

The retained machine-local evidence for the public starter was captured at
2026-07-16T16:22:54.018Z from source revision `e4cc9a3`, with TouchDesigner
2025.32820 and the RTX 3080 Ti Laptop 16 GB GPU.
Combined mode passed all 15 validator checks, including managed operator and
shader checks, exact output dimensions, nonblank finite readback, metric stereo
cameras, distinct eye images, disabled-sensor zero output, and installation and
stereo capture export. The validated local project and tracked canonical
`projects/FlexShow.toe` were byte-identical at validation handoff:

```text
SHA-256  7765FC25F107A1B77C1CA8224628E743F7285C670E0075322F400498AA669CD5
Bytes    66650
Installation capture bytes  5058804
Stereo capture bytes        9971239
```

The raw report and captures contain machine-local paths and remain gitignored.
This is reproducible synthetic/operator evidence, not a claim that the private
StreamDiffusionTD adapter, physical sensor, 4090/5090 profiles, dual-GPU
transport, headset runtime, or venue outputs have passed hardware acceptance.

## Optional Embody MCP workflow

The checked-in
[`integrations/embody/flexgpu-project-context.json`](integrations/embody/flexgpu-project-context.json)
teaches the local TD Knowledge MCP the stable FlexGPU network paths, output
comparison order, validation sequence, and private-component boundaries.
Embody Envoy then supplies live TouchDesigner inspection, TOP capture,
performance data, and reversible mutation tools through the same MCP server.

The machine-specific `.codex/config.toml` remains ignored; the sanitized
`.codex/config.toml.example` documents the required arguments without exposing
local paths. The configuration follows FlexGPU's active Envoy instance through
its ignored registry and applies the `/project1/flexgpu` identity guard, so a
second TouchDesigner project cannot be mistaken for this one.

### Optional Codex defaults for development

For the 3080 workflow, set these **top-level** keys in the ignored
`.codex/config.toml`, before the first `[table]`. Edit existing keys in place;
do not replace the file or its TD Knowledge MCP settings.

```toml
model = "gpt-6.3-astra"
model_reasoning_effort = "xhigh"
```

From the checkout root, verify the saved values with Python 3.11+:

```powershell
python .\tools\check_codex_defaults.py
```

The check reads only this project's config; it does not start Codex, MCP or
TouchDesigner. Exit codes: `0` match, `1` missing or different keys, `2` unavailable
or unreadable config or unsupported Python. It does not verify the active model.
[Codex project settings](https://developers.openai.com/codex/config-basic/)
require a trusted checkout and can be overridden for a session. See the
[model and reasoning settings](https://developers.openai.com/codex/config-reference/).

The [example](.codex/config.toml.example) leaves both lines commented out.
These preferences do not change StreamDiffusionTD, the geometry workers or
GPU profiles. Keep each machine's settings local; no 4090/5090 change is needed.

### Check the TD Knowledge bridge

Run the wiring preflight after restarting TouchDesigner or the MCP client:

```powershell
.\scripts\Test-TDKnowledgeBridge.ps1
.\scripts\Test-TDKnowledgeBridge.ps1 -RequireEnvoy -WaitReadyMs 30000
```

The bounded wait is recommended immediately after a cold TouchDesigner launch:
it follows the newly registered project-scoped Envoy port instead of failing
during the short listener startup window. It does not start or modify
TouchDesigner.

The preflight also runs the configured server's `--help` in its configured
Python, with a 10-second timeout (`-RuntimeTimeoutMs` overrides this). Use the
`td-knowledge-mcp` project's own `.venv` Python for `command`; the separate
`td-ai-assistant` library environment may not contain the MCP dependencies.
`python_runtime=ready` confirms that the CLI loads, not that live tools or
generated imagery have passed acceptance. No dependencies are installed.
If Envoy remains offline, check Embody's **Envoy Enable** and allow the project
timeline to advance during startup. In a combined podcast TOE, the public
podcast **Play** control can keep the timeline paused; mute audio before a
deliberate startup test and restore the previous controls afterward.

If the preflight reports that every Envoy port is occupied after an abnormal
shutdown, preview the project-scoped registry before changing it:

```powershell
.\scripts\Repair-FlexShowEnvoyRegistry.ps1
.\scripts\Repair-FlexShowEnvoyRegistry.ps1 -Repair
```

The first command is read-only. `-Repair` backs up the registry and atomically
removes only entries whose TouchDesigner PID and declared loopback listener no
longer match; it never terminates a process. Close TouchDesigner's Textport
after troubleshooting because an open Textport can pause timeline cooking and
make otherwise healthy live MCP calls appear unresponsive.

Follow [`docs/EMBODY_MCP.md`](docs/EMBODY_MCP.md) for setup, the end-to-end MCP
tool check, the ordered visual audit, and private-component boundaries.

## Quick start

Open PowerShell in the repository root. The easiest machine-local setup is to
let the initializer discover NVIDIA GPUs and TouchDesigner, then write a
gitignored UUID-based preset:

```powershell
.\scripts\Initialize-FlexShow.ps1 -ListTouchDesigner
.\scripts\Initialize-FlexShow.ps1 -ListOnly
.\scripts\Initialize-FlexShow.ps1 `
  -Topology auto `
  -Experience installation `
  -Completion hybrid `
  -TouchDesignerVersion 2025.32820
```

`auto` chooses `single` for one NVIDIA GPU and `dual_local` for two or more.
Use `-AIIndex` and `-RenderIndex` to override its assignment, `-Output` for a
different `config/local-*.json` name, and `-Force` to replace that local file.
`-DisplayProfile venue_1080p` writes native 1920x1080 single and per-surface
feeds without changing the selected GPU tier's diffusion, geometry, or point
budgets. `-DisplayMode single`, `panoramic_wrap`, or
`artistic_multi_angle` selects `OUT_DISPLAY_ACTIVE`; every fixed output remains
available. The default `tier_default` display profile retains the conservative
per-GPU surface sizes.
`-ListTouchDesigner` is read-only and reports product versions, paths, and the
deterministic default without probing GPUs. `-TouchDesignerVersion` selects one
exact installed build; `-TouchDesignerExe` selects one exact path. They cannot
be combined. With neither selector, the initializer chooses the unique validated
2025.32820 baseline; on the current machine that is the standard
`C:\Program Files\Derivative\TouchDesigner\bin\TouchDesigner.exe`. It fails
closed when that build is absent or ambiguous, so 2025.33060 cannot silently
become the show default. `-Project` selects one existing `.toe`; relative paths
resolve from the repository root.
The generated dual-local profile uses loopback Touch TCP on `127.0.0.1`, as do
the shipped dual-local presets. The initializer does not create two-computer
network profiles.

After TouchDesigner Save As creates a new ignored working TOE, retarget the
existing machine-local config without regenerating its GPU assignment or show
settings. The command is previewable with `-WhatIf`, updates only
`processes.world.project`, requires the intended tier, and refuses tracked,
cross-profile, or ambiguously named local files:

```powershell
# Run this pair only on the RTX 5090 workstation.
.\scripts\Set-FlexShowLocalProject.ps1 `
  -Config .\config\local-5090.json `
  -Project .\projects\FlexShow-moge2-embody-podcast-local-5090.71.toe `
  -ExpectedTier 5090 `
  -WhatIf

# Run this separate pair only on the RTX 3080 workstation.
.\scripts\Set-FlexShowLocalProject.ps1 `
  -Config .\config\local-moge2-3080.json `
  -Project .\projects\FlexShow-rehearsal-local-3080.52.toe `
  -ExpectedTier 3080ti_16gb `
  -WhatIf
```

Review each preview, then repeat that one command without `-WhatIf`. The helper
requires `5090` in both 5090 filenames and accepts `3080` or `3080ti` in both
3080 filenames. It will not retarget a generic `local-show.json` or
`Show-latest.toe` for a tuned hardware tier.

Stop the old managed runtime before retargeting when its manifest still owns a
live TouchDesigner process. Preview `Start-FlexShow.ps1` afterward and confirm
the selected GPU, tier, TouchDesigner build, and TOE before adding `-Start`.

### Keep 3080, 4090 and 5090 work separate

The tracked branch is shared source code, not a machine image. Each computer
must keep a different ignored configuration, working TOE name, GPU UUID, and
runtime directory. A safe naming convention is:

| Computer | Worker profile | Ignored configuration | Ignored working TOE pattern |
| --- | --- | --- | --- |
| 3080 Ti Laptop 16 GB | `3080ti_16gb` | `config/local-3080*.json` | `projects/*-3080*.toe` |
| RTX 4090 24 GB | `4090` | `config/local-4090*.json` | `projects/*-4090*.toe` |
| RTX 5090 32 GB | `5090` | `config/local-5090*.json` | `projects/*-5090*.toe` |

Generate each local configuration on its own computer. Never copy or commit
either local JSON file because it contains that computer's absolute project
path and GPU UUID. Never open the 3080 working TOE as the 5090 save target, or
vice versa. Git intentionally ignores all of these local files.

The 3080 **rehearsal launcher** now targets
`FlexShow-rehearsal-local-3080.52.toe`. It includes the Performance tab and
render efficiency changes. On that laptop, preview the next launch with
`.\scripts\Start-FlexShow.ps1 -Config .\config\local-moge2-3080.json`.
Check for `dry-run`, `3080ti_16gb` and the numbered `.52.toe` before adding
`-Start`. Don't start a second instance if the project is already open.
This is a local rehearsal target, not a venue release. To revert the launcher,
use the retargeting helper above with the previous audio checkpoint.

The accepted 3080 audio checkpoint is
`FlexShow-moge2-embody-podcast-local-3080.47.toe`, with an empty/offloaded
single-generator slot and the approved Home Podcast audio update. Its
`.46` predecessor is the rollback. Historical 5090 checkpoints such as `.71` do not identify
the latest file on another PC. Use each destination's own latest accepted TOE.
These files are not Git artifacts or interchangeable release versions; private
components, audio media and licences remain local and untracked.

To bring the new host, TOX selection, previews, smoothing, audio prompt routing
and confirmed offload controls to an existing destination, follow the
[cross-machine host upgrade](docs/STREAMDIFFUSION_HOST_UPGRADE.md). Its read-only
PowerShell preflight and default-dry-run TD helper check all three identities.
Only the optional host is installed; no full world rebuild, model-environment
upgrade, private-component deletion or automatic save is performed. Destination
acceptance remains machine-local; the limited 5090 control check below is not
4090 acceptance and does not replace a generated-imagery test.

On 2026-11-11 the 5090 user saved the host-upgraded local checkpoint
`FlexShow-moge2-embody-podcast-local-5090.80.toe`, derived from that machine's
accepted `.64`, not from the 3080 `.46`. Its installed-control audit passed
233 checks with zero restoration failures. All nine camera parameter states
were unchanged; the seven wall feeds cooked at 1920x1080 and both mosaics at
5760x1080. MoGe-2 and generated-image Depth Anything Start/Stop pairs each
launched checkout-owned `5090` processes and stopped them afterward, with RGB
delivery off. No generator was loaded or started, and the 3080 files, profiles
and model environments were not changed.

This is **not full show acceptance**. Generator load/start/stop/offload and
version replacement, audio/scene button behavior, real prompt forwarding,
fresh geometry, particle motion/perspective, physical sensors, stereo, and
thermal/venue tests remain pending. The accepted `.64` launcher target remains
in place until imagery acceptance; the saved `.80` is opened manually for the
next test. Local TOEs, audit evidence and configs remain ignored.

The subsequent **5090 podcast receiver sync** ports the reviewed 3080 `.46`
playlist data/public controls into the 5090's own world; it does not replace
that TOE or copy the 3080 configuration. It adds the 136-story/three-audio-mode
playlist and 39-control podcast panel while retaining the selected local
generator, 5090 camera/particle settings, budgets, calibration and paths.
The two separately reviewed legacy generator roots were retired only after
explicit approval and a same-machine rollback; the 3080 retirement helper was
not run. Canonical audio playback is named `3080_safe` on both machines; the
5090 Show Control and both geometry bridge profiles remain **`5090`**.
See [the bounded receiver sync and audit recipe](docs/5090_PODCAST_RECEIVER_SYNC.md).

The follow-up audit checks exact camera modes/expressions/bindings as well as
control values. The public geometry runtime now keeps a checkout- and
operator-scoped receiver registry across in-process TOE/DAT reloads: a new
instance closes only its own predecessor before rebinding. It never kills
another process or closes a different checkout's/project's receiver. Stop
generation and workers before changing projects; this guard is not a reason
to skip the normal shutdown sequence. No private media/components, local
configs, TOEs or runtime evidence are published.

The previous 5090 receiver/control baseline is the ignored
`FlexShow-moge2-embody-podcast-local-5090.90.toe`. Only this workstation's
launcher was retargeted for that baseline. The audit passed 241
control/dimension checks, 1,897 muted playlist checks and 31 safe host mapping
checks. Native generator and
worker buttons, prompt/seed forwarding, smoothing and fresh geometry were
tested separately with real imagery; inference was stopped afterward.
Same-process reopen retained all audited public values and exact camera
expressions/bindings. Startup and first-tick initialization now preserve the
saved provider/display selections and manual source routing, without changing
deterministic builder defaults or copying local config. Physical sensors,
real TOX version replacement/removal, headset VR and thermal/venue soak
remain separate tests.

The [5090 audio-only follow-up](touchdesigner/README.md#5090-audio-only-update-podcast41)
updates an already-installed `.40` receiver with the approved Home Podcast
`.41` ambient and combined tracks. It does not rerun receiver parity or use
the 3080 TOE. The local 5090 `.92` audio checkpoint was listening-accepted,
reopened paused and muted, and verified through Envoy with all three native
audio decoders. `.91` remains its local rollback. Only the 5090 launcher
was retargeted; no private payloads or runtime evidence are distributed.

The generated-geometry worker profile is mandatory and checked against the
selected physical GPU before a real worker starts. The start wrappers also
refuse to launch while another generated-geometry worker from the same checkout
is running. Switch providers in this order:

```powershell
# 1. Stop only this checkout's generated-geometry worker.
.\scripts\Stop-GeneratedGeometryWorker.ps1 -Stop

# 2. Select Moge2 or Depth Anything in SHOW_CONTROL.

# 3a. Start MoGe-2 on the 5090.
.\scripts\Start-MoGe2Worker.ps1 -Profile 5090 -GpuIndex 0 -Start

# 3b. Or start Depth Anything generated geometry on the 5090.
.\scripts\Start-DepthAnythingGeometryWorker.ps1 `
  -Profile 5090 `
  -GpuIndex 0 `
  -Start
```

On the 3080 computer use the same commands with
`-Profile 3080ti_16gb`; do not reuse the 5090 local configuration or TOE. The
stop wrapper matches this repository's exact `tools/moge2_worker.py` path, so
it does not stop the separate audience-camera Depth Anything worker or a worker
launched from another checkout. All worker commands remain preview-only without
their explicit action switch.

The `3080ti_16gb` Show Control preset uses geometry resolution 384, a 147,456
point budget, point size 4.2, and 5 Hz geometry capture. These values apply only
to the 3080 public control surface; selecting another profile uses that
profile's own limits.

For rehearsals, the optional [Show Readiness tab and runbook](docs/SHOW_READINESS.md)
show whether the generator is connected, synchronized geometry is advancing,
and the selected wall TOPs are cooking at the configured size. The panel is
read-only; it never starts a worker or changes a feed. Its opt-in performance
report stays under the local, ignored `runtime/` directory. The separate 3080
`.48` rehearsal copy cold-opened with the panel installed and the single-wall
TOP at 1920×1080. This was an idle
check with no private generator or real geometry worker running, not a visual
or recovery acceptance test. Only the source and runbook are shared.

For a later 5090 sync, use the [guarded handoff for PRs #47–#54](docs/SHOW_READINESS.md#prepare-a-later-5090-update).
This is one source update, not eight separate installs. The five existing
panels have a 5090 preview. **PR #54 is not a 5090 installer**: the
Performance tab and render efficiency changes need a separate port.
First verify the clean destination `main` against the **full reviewed merge
commit** supplied to the receiver. Run from the checkout root:

```powershell
$reviewed = Read-Host 'Paste the full reviewed handoff merge SHA'
python -I -B .\tools\check_5090_handoff.py --expected-commit $reviewed
if ($LASTEXITCODE -ne 0) { throw 'Stop and review the source checkout' }
```

Use the 40-character merge SHA of the **handoff PR**, not #54 or the
destination's current HEAD. Require `status=verified_source_only` and
`preview_in_checkout=true` before opening a stage. The check only reads
local Git and the preview file's metadata. It neither pulls source nor
changes a TOE, packages or hardware. Never reset to make the check pass.

On the workstation's own staging TOE, `preview_5090_handoff.preview`
checks Readiness, Show Ops, Rehearsal, Show Looks and Show Monitor together,
then inventories the #54 controls, point branches and shader links without
installing anything. Stop for review. When authorized, rehearse with the
current workers first. Test new worker environments separately using two
v3 exports from the same stage.
For example, substitute actual local report names for a MoGe-2 trial:

```powershell
.\scripts\Compare-FlexShowRehearsals.ps1 -ExpectedProfile 5090 -ExpectedProvider moge2 -RequireMonitor `
  -Baseline .\runtime\validation\rehearsals\accepted.json `
  -Candidate .\runtime\validation\rehearsals\candidate.json
```

For Depth Anything, use `-ExpectedProvider depth_anything` and its own pair.
This reads recorded settings, not filenames, actual hardware or worker paths.
Keep the accepted TOE, launcher and worker environments for rollback.
The 3080's local switch to Transformers 5.27.1 is **not** part of a pull.
The Depth Anything geometry and sensor launchers share one default Python.
Test both paths before any separate decision to change that default on the
5090. MoGe-2 has its own environment.

The optional [Show Ops program feeds](docs/SHOW_READINESS.md#manual-audience-program-and-wall-setup)
offer one-button manual Standby, labeled wall test cards, and an explicit
return to live. The separate per-wall program TOPs follow the chosen live
layout without changing existing renderer outputs, audio, cues, or projector
mappings. Install and rehearse on a numbered machine-local copy before use.
The 3080 `.49` candidate cold-reopened with all three controls and four
1920×1080 program TOPs. With the generator off, sampled output on Return to
Live matched the original single, panoramic, and artistic renders. Actual
generated imagery, worker recovery, and physical projectors were not tested.
The 5090 deployment is separate.

The optional [Rehearsal controls](docs/SHOW_READINESS.md#rehearsal-controls-on-the-3080)
add **Start Rehearsal**, **Mark Event**, and **Finish & Export** to a separate
3080 staging TOE with Readiness already installed. The local JSON includes
sampled frame timing, stale-geometry counts, and observed time from marked
worker restarts to advancing wall feeds. The buttons don't control the
generator, workers, or Show Ops takes. Keep the same source and wall settings
when comparing providers; the report is metadata, not visual acceptance.
The local `.51` candidate passed an idle Start → Mark → Export check on
TouchDesigner 2025.32820. No generator or geometry worker was started, and
the candidate was not promoted to the launcher.

Use [`Compare-FlexShowRehearsals.ps1`](docs/SHOW_READINESS.md#compare-two-rehearsal-exports)
to compare two local reports without opening TouchDesigner. It shows sampled
timing, stale geometry, and observed recovery, withholds deltas when the runs
aren't comparable, and leaves the input reports and workstation settings alone.

The optional [3080 Show Monitor](docs/SHOW_READINESS.md#3080-show-monitor)
opens a floating operator window from **SHOW_CONTROL → Show Monitor**. Compare
generation with synchronized RGB and the selected point-cloud wall feeds.
Watch TD FPS, GPU memory, geometry round trip and age, audio, sensor, and
the separate Show Ops route. It opens only on request and never takes a cue.
On this stage, v3 rehearsals also check the actual look, RGB/XYZ dimensions,
completion, and geometry settings. Older v2 pairs keep their previous checks.
The default is a separate 3080 staging TOE. A 5090 stage requires an
explicit profile and its own local rollback; no installation is automatic.

The optional [3080 Performance tab](docs/SHOW_READINESS.md#3080-performance-test)
separates TouchDesigner FPS, reported generator FPS and **accepted geometry
results per second**. **Start Performance Test** also samples device VRAM,
utilization, temperature and thermal slowdown flags. **Finish & Export**
writes a local report. Suggestions never change the point cloud, wall size,
worker settings or GPU clocks. The tab needs a separate 3080 staging install;
the other machines and existing rehearsal tabs are unchanged.

The [3080 render efficiency upgrade](docs/SHOW_READINESS.md#3080-render-efficiency-upgrade)
is separate and opt-in. It suppresses unused wall thumbnails, enforces
**Point Budget** across the full image, and limits old color and depth
carryover on scene changes. It does not change projector assignments.

For a 3080 performance comparison, export two runs with the same provider,
source and viewer state. Pair two Performance reports or two ordinary
rehearsals. From the repository root, substitute the actual local report names:

```powershell
.\scripts\Compare-FlexShowRehearsals.ps1 -ExpectedProfile 3080ti_16gb -RequireMonitor `
  -Baseline .\runtime\validation\rehearsals\baseline.json `
  -Candidate .\runtime\validation\rehearsals\candidate.json
```

`-RequireMonitor` prevents two older reports from being mistaken for a
verified look match. Missing optional round-trip measurements appear as
`n/a`, not zero. See the [offline Python command](docs/SHOW_READINESS.md#compare-two-rehearsal-exports)
if PowerShell starts slowly.

Optional [Show Looks](docs/SHOW_READINESS.md#save-and-recall-show-looks) saves a
named local snapshot of camera framing, point size/scale, fog, and grading on a
separate 3080 staging TOE. Preview the differences before applying them and use
Undo Last Apply to restore the previous values. Looks match the active show
context and never change how the project launches. The 3080 remains the
default; the 5090 requires its own explicit staging preview and local looks.

Alternatively, presets are ready to run in place. To make an untracked local
copy, keep it in the same directory so its relative project paths remain
valid:

```powershell
Copy-Item .\config\presets\single-3080ti-16gb.json .\config\presets\local-show.json
```

First inspect the machine without launching anything:

```powershell
.\scripts\Diagnose-FlexShow.ps1 -Config .\config\presets\local-show.json
```

Diagnostics are always read-only. Preview the complete Start preflight,
including paths, GPU affinity and runtime settings:

```powershell
.\scripts\Start-FlexShow.ps1 -Config .\config\presets\local-show.json
```

The Start script remains non-mutating unless `-Start` is present:

```powershell
.\scripts\Start-FlexShow.ps1 -Config .\config\presets\local-show.json -Start
```

Stop only identity-verified processes recorded by that configuration's runtime
manifest:

```powershell
.\scripts\Stop-FlexShow.ps1 -Config .\config\presets\local-show.json -Stop
```

### Side-by-side TouchDesigner candidate test

Keep the accepted 2025.32820 configuration and working `.toe` untouched. The
example assumes the accepted ignored project is `projects/FlexShow-local.toe`;
change that first path to your real accepted show copy. Create separate ignored
baseline/candidate configs and guard the copy destination explicitly, so an
existing candidate is never overwritten:

```powershell
.\scripts\Initialize-FlexShow.ps1 -ListTouchDesigner
$baselineProject = (Resolve-Path .\projects\FlexShow-local.toe).Path
$candidateProject = Join-Path (Resolve-Path .\projects).Path 'FlexShow-td33060-candidate-local.toe'
if (Test-Path -LiteralPath $candidateProject) {
  throw "Candidate project already exists: $candidateProject"
}
Copy-Item -LiteralPath $baselineProject -Destination $candidateProject -ErrorAction Stop

.\scripts\Initialize-FlexShow.ps1 `
  -Topology single `
  -Experience combined `
  -Completion hybrid `
  -TouchDesignerVersion 2025.32820 `
  -Project $baselineProject `
  -Output .\config\local-td32820-baseline.json
.\scripts\Initialize-FlexShow.ps1 `
  -Topology single `
  -Experience combined `
  -Completion hybrid `
  -TouchDesignerVersion 2025.33060 `
  -Project $candidateProject `
  -Output .\config\local-td33060-candidate.json
.\scripts\Diagnose-FlexShow.ps1 -Config .\config\local-td33060-candidate.json
.\scripts\Start-FlexShow.ps1 -Config .\config\local-td33060-candidate.json
```

Those commands copy/write local files but do not launch TouchDesigner. Confirm
that the preview names the candidate executable and copied candidate `.toe`
before adding `-Start`; never save the candidate over the 2025.32820 show copy.
Run the timestamped in-process validator in 2025.33060, exercise MoGe
active/stale behavior and sensor fail-closed output, then complete a GPU/thermal
soak. Source tests and GitHub CI do not establish TouchDesigner binary
compatibility.

If the candidate was started, save any work and return to 2025.32820 explicitly:

```powershell
.\scripts\Stop-FlexShow.ps1 -Config .\config\local-td33060-candidate.json -Stop
.\scripts\Diagnose-FlexShow.ps1 -Config .\config\local-td32820-baseline.json
.\scripts\Start-FlexShow.ps1 -Config .\config\local-td32820-baseline.json
```

The final command is still preview-only. Add `-Start` only after its resolved
2025.32820 path and plan are correct. Both local configs and copied working
`.toe` files stay ignored. Every `.tox` and every `.toe` except the manually
inspected canonical `projects/FlexShow.toe` must remain outside public sync,
including private StreamDiffusionTD and paid Depth Anything components.

The tracked `projects/FlexShow.toe` contains the public v1.2.1 synthetic
RGB/depth and audience-interaction starter. Build an ignored local copy before
adding any private component or site path. When your `StreamDiffusionTD.tox` is ready, replace
the inputs to `OUT_RGB` and, when available, `OUT_DEPTH` inside
`/project1/flexgpu/WORKING_PIPELINE/SOURCES/STREAMDIFFUSION_ADAPTER`. Then turn
on **Use StreamDiffusion Adapter** in the parent `SOURCES` COMP; turn on **Use
Adapter Depth** only after a valid normalized depth TOP is connected. Do not
rebuild the point pipeline around the component. Connect real sensors and
headset output at their similarly labelled boundaries. A missing required
process path is reported by validation instead of silently launching the wrong
file. See [touchdesigner/README.md](touchdesigner/README.md) for the exact
replacement and feedback-reset sequence.

For the lower-latency generated-world path, keep StreamDiffusionTD as the RGB
producer and add the external MoGe-2 bridge to an ignored working `.toe`.

The optional **single-generator front end** uses a clear sequence: select/load a
trusted local StreamDiffusion `.tox`, configure/run it and preview `OUT_RAW`, then
enable **Send RGB to 3D**. Only one selected generator is needed. Normal installs
preserve previous components; the explicitly retired 3080 working copy removes
the old dual branch and uses a saved TOE backup for rollback, not live A/B nodes.
Delivery and temporal smoothing default off. Both geometry providers receive the
same gated RGB. Pausing delivery keeps listeners available without sending
placeholder frames, and old-connection results cannot revive. The
**StreamDiffusion** Show Control tab exposes native generator controls, explicit
Start/Stop mappings and pipeline stage/status. No model is downloaded or started
by installation. See
[docs/STREAMDIFFUSION_HOST.md](docs/STREAMDIFFUSION_HOST.md) for installation,
drop-slot workflow, compatibility limits, and the separate live acceptance gate.
The host also supplies a configurable Noise TOP to the generator's public TOP
input zero, with `OUT_INPUT` preview. The StreamDiffusion tab has floating
Generation Preview, native Noise Controls and Noise Input Preview buttons;
previewing is independent of Send RGB to 3D and never starts generation.
Native noise settings are preserved on reinstall. A separate, explicit backup-gated 3080
retirement helper removes the old duplicated generator branch without deleting
podcast audio/sequencing or changing the 5090 working copy. Normal installation
never deletes private components or resurrects an explicitly retired branch.
**Offload Generator (Stop / Optional Remove)** requests the selected generator's public
shutdown control, handles a paused TD timeline, and reports confirmed versus
unconfirmed shutdown. Optional **Remove Component After Confirmed Offload**
clears only the selected inactive slot component after checking an accepted
saved rollback TOE; source `.tox` files and models are never deleted. Stop
always retains the component. Removal defaults off and is enabled explicitly
for this 3080 workflow, not other machines. Choose the next `.tox` and Load;
the file selection survives Offload and deferred UI callbacks. Known public SDTD
Start/Stop mappings are filled when empty; no unrelated process is force-killed.
For audio-driven imagery, enable **Follow Audio / Podcast Prompts**. The host
auto-detects public StreamDiffusionTD prompt/seed blocks, keeps both weighted
audio-crossfade layers in the single generator, and reports **Audio Prompt Sync
Status**. Forwarding also works before RGB delivery to 3D; it never starts the
generator. Manual prompt mode remains available, and other versions can use
explicit simple Prompt/Seed mappings.

[docs/MOGE2_LIVE.md](docs/MOGE2_LIVE.md) gives the exact offline gate,
default-off installer, local 3080 startup order, mock/real worker commands, and
one-/two-GPU network settings. The worker never imports into TouchDesigner and
normal inference never downloads a model. The bridge installer embeds a
validated hint to this checkout's public `src` tree in both generated runtime
DATs, so a saved local `.toe` can compile after a cold TouchDesigner restart
without replaying the installer Textport command. Reinstall the bridges in a
new incremented `.toe` after moving or renaming the repository.

Until a physical audience depth sensor arrives, the laptop webcam can drive a
separate temporary interaction branch. It is not the generated-world depth
path and its pseudo-metres are not physical measurement. See
[docs/DEPTH_ANYTHING_SENSOR.md](docs/DEPTH_ANYTHING_SENSOR.md) for the bounded
TouchDesigner installer, no-RGB privacy boundary, 3080 defaults, mock/webcam
acceptance sequence, and how a paid app or physical sensor later replaces the
worker without changing downstream world contracts. The webcam wrapper exposes
`-CameraBackend auto|msmf|dshow|any`; Windows `auto` prefers MSMF so a slow
DirectShow open cannot consume the TouchDesigner result receiver's idle window.
On Windows hosts where virtual cameras occupy numeric indexes, use
`-CameraName '<exact DirectShow name>'`; named capture uses an ffmpeg rawvideo
pipe in volatile memory and leaves index-based 3080 defaults unchanged.
The public **Camera Depth** Show Control page exposes the same name/index,
mirror, enable, hidden start, and checkout-scoped stop controls. The camera
worker is separate from the MoGe-2 and generated-geometry Depth Anything
workers.
The same page now has a hardware-neutral **Camera Depth Source** selector.
`Webcam + Depth Anything` remains the default and retains its saved camera
name, index, mirror, worker, and calibration values. `Femto Mega (USB)` enables
a separate native TouchDesigner Orbbec point-cloud adapter and disables the
webcam receiver; switching back restores the existing webcam path without
rewriting it. The optional Femto serial is machine-local and is never embedded
in the tracked builder. Both sources converge only at
`DEPTH_SENSOR_ADAPTER/OUT_POSITION`, `OUT_MASK`, and `OUT_CONFIDENCE`, then use
the same non-destructive venue calibration and output interaction routing.
The adjacent **Camera Calibration** page exposes a non-destructive audience
depth-position scale, world X/Y/Z trims, sensor yaw/pitch/roll trims, and a
neutral reset. These controls are layered over the four local
`Sensortoworld0..3` rows; they never replace that venue baseline. Resetting the
trim therefore returns exactly to the saved local calibration. Keep the
baseline and tuned trims in the machine-tagged ignored TOE, not in Git or the
other GPU's working file.
The separate **Interaction Routing** page exposes an enable switch and bounded
`0.0`–`10.0` intensity for the installation, left wall, center wall, and right
wall. It also exposes interaction radius, edge falloff, response, and decay;
the existing Interaction Strength and Interaction Smoothing controls remain on
the main Show Controls page. The 5090 audience-camera default is installation
plus center enabled at `1.0`, with both side walls disabled; these are
output-local render branches, so disabling a wall leaves its completed point
world unchanged. Radius controls world-space reach, falloff controls edge
softness, response controls attack speed, and decay controls the release tail.
The ignored 5090 `.67` live checkpoint was accepted with Femto audience near/far
gates of `2.0`/`5.0` metres, a `1.25` metre interaction radius, neutral `1.0`
point-cloud scale, and `1.5` metre artistic side offset. The public interaction
shader uses a bounded 32x32 sensor search so a sparse native Femto mask does not
collapse to one calibration plane. Those calibration and artistic values are
5090-local starting points, not tracked defaults and not 3080 settings.
The ignored `.71` checkpoint is the later 2026-07-29 control-audit save. Its
public Show Control audit passed all 252 checks with zero restoration failures;
MoGe-2, generated-geometry Depth Anything, and Camera Depth each started with a
real checkout-scoped PID and stopped through their matching Show Control
buttons. All seven installation and wall TOPs remained 1920x1080 with zero TOP
or recursive pipeline errors. The webcam and Femto Mega were disconnected, so
their live images and calibration were deliberately not accepted in that
audit; Femto instead reported its missing local serial and stayed fail-closed.
StreamDiffusionTD scene advance and visual-content checks also remain deferred
until the operator runs that private component. `.69`, `.67`, and `.64` remain
independent local rollback checkpoints.
The temporary bridge also defaults to audience-mirrored horizontal orientation
and exposes `OUT_INTERACTION_DEBUG` as a readable view without changing the raw
signed-force `OUT_INTERACTION` contract. The live-accepted 3080 rehearsal
defaults are 640x480 webcam capture, 384 model input, 256x144 RGB-free sensor
output, 5 Hz inference, a 0.55 m interaction radius, and 0.35 force gain. Fall
back to 3 Hz if the combined laptop workload is thermally unstable.

MoGe camera metadata remains authoritative by default. If an inferred scene's
depth scale is much larger than the audience's room-scale sensor volume, enable
the explicit **Installation Depth Override** on `RECONSTRUCTION` and calibrate
its scale, bias, near, and far values in an ignored working TOE. The frame
controller preserves that opt-in mapping across new synchronized MoGe frames;
the values are scene/venue calibration and are intentionally not hard-coded in
the public profile.

Add `-Json` to any operator script for compact machine-readable output. Start
and Diagnose also accept `-NvidiaSmi C:\path\to\nvidia-smi.exe`. Config selection
precedence is explicit `-Config`, `FLEXSHOW_CONFIG`, `FLEXGPU_CONFIG`, then
`config/flexshow.json`. Explicit or environment-provided relative paths resolve
from the caller's current PowerShell directory; the default resolves from the
repository root. The CLI accepts JSON, plus TOML when the selected Python
runtime provides `tomllib` (Python 3.11+).

For a dedicated automation process, combine `-Json -ExitWithCode` so
`powershell.exe -File` exits with the controller's `2` (configuration) or `3`
(diagnostic/runtime) status. `-ExitWithCode` deliberately exits that PowerShell
host on error, so omit it during an interactive session you want to keep open.

## Commission, profile, and supervise

Create a small deterministic synchronized RGB/depth/mask/confidence bundle,
verify its hashes and frame/calibration relationships, and validate the public
synthetic calibration example:

```powershell
python tools/commission_flexshow.py demo `
  --output commissioning/demo `
  --frames 8 `
  --width 64 `
  --height 36
python tools/commission_flexshow.py inspect commissioning/demo/manifest.json
python tools/commission_flexshow.py calibration config/calibration.example.json
```

`demo` and `inspect` exercise the `flexgpu-commissioning/v1`,
`flexgpu-frame-state/v1`, and `flexgpu-calibration/v1` contracts. Hash checking
is on by default. Demo generation is transactional: it builds and fully
validates a private staging directory before atomically publishing the complete
bundle. Inspection also decodes depth/mask/confidence, recomputes validity and
confidence metrics, verifies media byte layout and sample ranges, and binds
every frame to the canonical calibration-content digest. `inspect
--skip-hashes` skips file integrity only; those deep semantic checks remain.
The generated data and public example are synthetic. They
do not prove camera intrinsics, depth scale, sensor-to-world alignment,
projector mapping, or venue accuracy. The stock project does not automatically
play the generated bundle; a production replay/capture-import adapter is still
site-specific.

Use a read-only local snapshot to choose an initial single- or dual-GPU role
placement:

```powershell
python tools/profile_flexshow.py --topology single
python tools/profile_flexshow.py `
  --topology dual_local `
  --output runtime/hardware-profile.json
```

The profiler records current VRAM headroom, utilization, thermals, clocks,
power information when available, PCI/UUID identity, and display ownership. It
is not a throughput benchmark, soak test, dynamic scheduler, or network-pair
planner. Confirm its recommendation with the actual `.tox`, sensor, render
outputs, and thermal conditions; keep the resulting JSON machine-local.

Status is read-only. Recovery previews by default and, when authorized, is
limited to a separately planned `ai` role:

```powershell
.\scripts\Status-FlexShow.ps1 -Config .\config\presets\local-show.json
.\scripts\Status-FlexShow.ps1 -Config .\config\presets\local-show.json -Json

.\scripts\Start-FlexShow.ps1 `
  -Config .\config\presets\local-show.json `
  -WaitReadyMs 15000 `
  -Start

.\scripts\Recover-FlexShow.ps1 -Config .\config\presets\local-show.json
.\scripts\Recover-FlexShow.ps1 `
  -Config .\config\presets\local-show.json `
  -Attempts 2 `
  -WaitReadyMs 15000 `
  -Recover
```

Recovery refuses a unified/single plan and an unhealthy world dependency. It
never implicitly restarts world/render; `-RestartRunning -Recover` is the
explicit operator choice to replace an otherwise healthy AI process. The
launcher injects a private runtime heartbeat path/session into TouchDesigner;
the app atomically publishes build/config identity, cook progress, source and
sensor age, transport state, and output activation. Status distinguishes a live
PID with no ready heartbeat from `ready` and stale/frozen. `-WaitReadyMs` is a
bounded launch/recovery acceptance wait, not a background watchdog, and this
application heartbeat is separate from the WorldBus network heartbeat.
On Windows, the controller reads command-line identity from the same open
kernel process handle used for lifetime checks. It falls back to a bounded WMI
query only when the native query is unavailable. This removes cold
PowerShell/CIM startup latency from the normal readiness path without weakening
PID-reuse protection.
Readiness waiting requires a v1.2.1 `.toe` and a local profile whose process
`project` points to it. The tracked synthetic canonical project contains the
heartbeat writer; an older or privately modified project must be rebuilt before
`require_ready` is enabled. `-WaitReadyMs` also requires the selected live source
to publish accepted frames; while StreamDiffusion is stopped, a healthy project
correctly remains in `source_not_accepted` instead of reporting ready. Managed
health inspects an external TOX root for propagated errors but treats its
paid/private implementation as an opaque boundary, so it cannot exhaust the
bounded operator scan.

Private source and sensor components remain manual by default. To let the v1.2.1
runtime load your future component from a local config, set
`source.auto_load_tox` to `true`, provide `streamdiffusion_tox`, and name at
least `rgb_operator`. Paths resolve relative to the selected configuration.
Invalid paths, load errors, or missing required outputs keep the demo active
and record fallback state. In a split plan, only the AI process loads the
source `.tox`; only the world process loads a sensor `.tox`. This loader does
not install CUDA/Python packages, models, SDKs, or licenses. Because a loaded
component can be embedded when the TouchDesigner session is saved, use this
only in an ignored local `.toe` and never overwrite the canonical project. See
[config/README.md](config/README.md) for the complete source/sensor example and
calibration fields.

## Choose a deployment

| Available hardware | Start from | Recommended assignment |
| --- | --- | --- |
| 3080 Ti Laptop 16 GB | `single-3080ti-16gb.json` | Combined-lite stock preview, or installation/desktop-stereo alone |
| 4090 24 GB | `single-4090.json` | All stock experience branches with more headroom |
| 5090 32 GB | `single-5090.json` | All stock branches with more quality reserve |
| Two different local NVIDIA GPUs | `dual-local-heterogeneous.json` | AI on one GPU, show/desktop-stereo on the other |
| Two local 4090 GPUs | `dual-local-same-4090.json` | AI on one GPU, show/desktop-stereo on the other |
| Two Windows computers | worker/show network profiles | AI worker and show node separated by wired Ethernet |

For a mixed pair, put the higher-VRAM card on AI and connect projection/LED
outputs—and a future headset adapter—to the render card. This is only a
starting policy;
`gpu.ai` and `gpu.render` can be swapped in configuration after measuring the
actual show. For a future latency-critical combined headset/LED show, benchmark
the reverse assignment as well: keeping the faster card on rendering can matter
more than AI update rate. The network examples intentionally demonstrate a 3080
Ti AI worker feeding a faster 4090/5090 show node.

With `tier: auto`, a heterogeneous local pair is resolved per process. The AI
process receives the tier for `gpu.ai`, while the world/render process receives
the tier and point/geometry limits for `gpu.render`; a 5090's budgets are never
silently applied to a 3080 Ti world GPU.

The three single-GPU presets intentionally demonstrate different starting
modes: 3080 Ti uses installation/fog, 4090 uses the desktop-stereo `vr` branch
with procedural completion, and 5090 uses combined/hybrid. The `vr` branch is a
headset-integration scaffold, not an OpenXR/OpenVR runtime. Overrides let you
keep both completion options while testing:

```powershell
.\scripts\Start-FlexShow.ps1 -Config .\config\presets\single-3080ti-16gb.json -Experience combined -Completion hybrid
```

Preview a two-GPU computer with one command:

```powershell
.\scripts\Start-FlexShow.ps1 -Config .\config\presets\dual-local-heterogeneous.json
```

For two networked computers, run the matching profile on each machine. Replace
the RFC 5737 example addresses in local preset copies with the machines' static
show-network addresses first:

```powershell
# AI computer
.\scripts\Start-FlexShow.ps1 -Config .\config\presets\dual-network-ai-worker-3080ti-16gb.json

# Show/desktop-stereo computer; choose the installed render GPU profile
.\scripts\Start-FlexShow.ps1 -Config .\config\presets\dual-network-show-node-4090.json
```

These commands are previews. Add `-Start` only after both plans and diagnostics
are correct. See [config/README.md](config/README.md) for selectors, local copies,
network fields, and all supplied profiles. The built-in direct atlas bridge,
its role gates, and its boundary from full WorldBus v1 are documented in
[docs/DUAL_GPU_RUNTIME.md](docs/DUAL_GPU_RUNTIME.md).

## Quality behavior

The chosen tier changes resolution, update-rate, and point-count budgets. It
does not change the network structure.

- `3080ti_16gb`: a 147,456-sample aspect-preserving geometry budget
  (384x384 for 512x512 input, 512x284 for 1024x567, or 512x288 for
  1024x576) and lean point
  budgets; the supplied single-GPU preset starts in installation/fog mode.
- `4090`: higher update/geometry budget with room for measured conditioning.
- `5090`: larger reserve for model experiments; its default 512-square geometry
  limits the reachable stock point budget to 262,144 samples.

The v1.2.1 reconstruction path can apply normalized, metric, millimetre,
disparity, or inverse-depth calibration, including intrinsics and rigid
camera-to-world/sensor-to-world transforms. Each calibration has a canonical
`calibration_digest`; frame state must match both that digest and its
human-readable ID. Mask and confidence participate in validity. Explicit frame
metadata produces a one-cook `new_frame` pulse, rejects retired/out-of-order
state, and lets a held texture age and decay without being reabsorbed every
render cook. Without metadata the helper uses an operator cook token when one
is available; the last-resort `legacy_each_cook` mode preserves old adapters
but cannot prove producer freshness. History resets on a material contract
change such as resolution, source session/calibration identity, depth values,
or adapter identity—not merely because the same config is reapplied.

In a split process, the fallback is transport-specific. Touch TCP exposes
`num_received_frames`, so the world process can pulse once per received atlas
for preview pacing. That counter means only that Touch In received a transport
frame; it does not identify the producer generation, session, or timestamp.
Shared Mem exposes no corresponding producer/receive counter, so its
metadata-less receiver fails closed. An advanced Shared Mem config must provide
`source.frame_state_operator` backed by a metadata sidecar that actually crosses
the process boundary and resolves in both roles. Naming a local receiver-cook
operator is not valid. Use explicit transported metadata or WorldBus for exact
lifecycle semantics.

Audience force is evaluated in shared-world metres using a bounded 32x32 sensor
occupancy sample, rather than matching generated and sensor pixels by UV.
Motion integrates a clamped render delta, so force is frame-rate aware and a
debugger pause cannot launch the cloud. This is a practical low-resolution
occupancy/SDF approximation, not body tracking or a full volumetric solver.
A bounded GPU feedback stage smooths interaction with responsive attack and a
faster release, stabilizing low-rate depth updates without leaving a long
motion ghost.

Completion remains deliberately artistic. Thick point size helps cover sparse
samples. The fog branch uses nearby persistent geometry to identify
disocclusions and adds view-specific noise/fog around those gaps. Procedural
backfill writes only into holes left by the original position alpha; hybrid
mixes the two strategies there. Fog conceals temporal seams and procedural
backfill invents plausible volume—neither recovers ground-truth hidden
geometry. Point geometry remains in metres through rendering; parallel
development cameras shift by plus/minus half the preview IPD without toe-in or
moving the world. Installation and left/right views can tune their fog
independently, but the stereo textures still have no headset pose, runtime
projection, late-latching, hidden-area mesh, or compositor submission.

Installation display mode does not change the world simulation. `single`
retains the original 1280x720 center output. `panoramic_wrap` renders left,
center, and right cameras from one common origin with different yaw directions;
calibrate their yaw and FOV to the physical wall angles. `artistic_multi_angle`
translates and rotates the side cameras to expose parallax, so its seams are
intentionally not continuous. The 3080 Ti Laptop defaults to 640x360 per triple
surface, the 4090 to 960x540, and the 5090 to 1280x720. These are safe starting
budgets; measure before raising them.

The target architecture decouples AI updates from world/render cadence. On the
3080 Ti, for example, the configured 5-10 Hz diffusion-update range is a scheduling
budget for a future AI adapter; the stock demo does not prove that cadence. The
point feedback and desktop-stereo render continue on TouchDesigner's frame
clock, while headset timing requires a user-supplied runtime.

When `adaptive.enabled` is true, the embedded TouchDesigner frame-start helper
measures frame interval, applies hysteresis/cooldown, and rebinds source/depth
resolution, reconstruction resolution, and point budget at a safe frame
boundary. Render/desktop-stereo cadence remains the priority. Live telemetry can
append frame/operator timing to JSONL and write its summary on exit. The
dependency-free offline governor additionally accepts VRAM and queue-age
pressure. Exercise that policy without TouchDesigner or a GPU:

The live helper records diffusion/geometry rate budgets in runtime state, but
it cannot retime an arbitrary private `.tox`; bind those values inside that
adapter if it needs explicit generation scheduling.

```powershell
python tools/benchmark_flexshow.py synthetic `
  --tier 3080ti_16gb `
  --samples 600 `
  --pattern cycle `
  --output-jsonl runtime/adaptive-cycle.jsonl `
  --summary-json runtime/adaptive-cycle-summary.json

python tools/benchmark_flexshow.py replay runtime/adaptive-cycle.jsonl `
  --tier 3080ti_16gb `
  --summary-json runtime/adaptive-replay-summary.json
```

Synthetic results test policy behavior; they are not GPU performance numbers.
Measure the actual `.tox`, sensor, outputs, and headset on the show machine
before choosing final budgets.

## WorldBus development tools

The standard-library WorldBus reference provides strict frame validation, a
newest-only queue, stale-heartbeat state, TCP frame payloads, UDP JSON
metadata/controls, and portable `.wbr` replay. Verify the entire local path:

```powershell
python tools/worldbus_node.py loopback

python tools/worldbus_node.py replay-generate `
  --output runtime/worldbus-demo.wbr `
  --frames 8
python tools/worldbus_node.py replay-inspect runtime/worldbus-demo.wbr
```

To exercise a sender and receiver in separate terminals, run `receive`, then
`replay-send` with the reported TCP port. Its UDP messages are JSON with
OSC-like addresses, not binary OSC. The built-in TouchDesigner `ROLE_BRIDGE`
already handles direct RGBA32F RGB, raw depth, mask, and confidence transport
without clamping metric or disparity values. Its local lifecycle can use
adapter metadata. Touch TCP can use Touch In's `num_received_frames` as
transport-arrival preview freshness, but that is not producer-generation
identity. Metadata-less Shared Mem fails closed because Shared Mem In exposes no
equivalent receive counter. The atlas itself does not carry producer
string/clock identity, so the direct bridge does not implement this reference's
producer-exact metadata, camera matrices, network heartbeat, control, or replay
semantics. See
[docs/WORLDBUS_REFERENCE.md](docs/WORLDBUS_REFERENCE.md).

## TouchDesigner starter

See [touchdesigner/README.md](touchdesigner/README.md) for building the starter
`.toe`. The generated network provides a `WORKING_PIPELINE` with:

- Synthetic RGB/depth and simulated audience input that run immediately.
- A stable StreamDiffusionTD RGB/depth adapter for your later `.tox`.
- A default-off MoGe-2 bridge that returns synchronized RGB, metric depth,
  mask, confidence, frame state, and camera metadata from an external worker.
- A separate default-off Depth Anything geometry bridge that returns
  synchronized generated RGB plus frozen pseudo-metric depth and can be
  selected without rewiring the point world.
- GPU depth-to-position, one-cook frame-aware temporal persistence, and bounded
  world-space interaction fields.
- Thick/disocclusion fog, procedural backfill, and hybrid completion.
- A metric point-render contract with aligned per-point color, soft circular
  glyphs, stable density thinning, single plus two three-surface installation
  modes, and a parallel-camera stereo desktop preview.
- Role-gated loopback/network Touch TCP RGB/raw-depth/mask/confidence transport,
  plus an explicit-metadata advanced Shared Mem path.
- Live adaptive/telemetry bindings and disabled SHARP/Gaussian worker adapters.

The visible render is intentionally sparser than the reconstruction texture.
`WORKING_PIPELINE/POINT_RENDER/Pointkeep` defaults to `0.68`, so a stable
random subset reads as discrete geometry instead of a nearly solid image
sheet. `Pointsize` controls thickness and `Pointopacity` controls the sprite
alpha. `SHOW_CONTROL/Pointcloudscale` changes perspective framing without
destroying metric depth; `Moge2scale` and `Depthanythingscale` keep separate
provider corrections so tuning one path does not disturb the other. Each point
carries its aligned source `Color`; the material uses a small
circular alpha glyph rather than mapping the full generated image onto every
point. Raise `Pointkeep` toward `1.0` only when the measured GPU budget and the
desired visual density justify it. Fog/noise and procedural backfill remain
separate completion layers around disocclusions.
Set `render.point_keep_fraction` in a local runtime profile to persist that
choice. The local 3080 detail profile uses `1.0` with all 147,456 samples from
the 384-square geometry texture, removing the deliberate black sampling holes.

The installation output choices are always retained:

| Output | Meaning |
| --- | --- |
| `OUT_SOURCE_COLOR` | Exact synchronized generated image before fog/procedural completion |
| `OUT_COLOR` | Completed geometry-aligned color used by the point renderer |
| `OUT_INSTALLATION` | Original single display |
| `OUT_TRIPLE_WRAP_LEFT/CENTER/RIGHT` | Common-origin panoramic surface feeds |
| `OUT_TRIPLE_WRAP` | Left-center-right panoramic mosaic |
| `OUT_TRIPLE_ARTISTIC_LEFT/CENTER/RIGHT` | Deliberately offset multi-angle feeds |
| `OUT_TRIPLE_ARTISTIC` | Left-center-right artistic mosaic |
| `OUT_DISPLAY_ACTIVE` | Mode selected by `render.display_mode` or the `WORKING_PIPELINE` Display Mode menu |

For the current 3080 Ti local project, keep `display_mode` at `single` until
the new network has been validated. A new ignored local profile for three
native 1080p projectors can be created without raising the 3080's internal
512-square diffusion or 384-square geometry budgets:

```powershell
.\scripts\Initialize-FlexShow.ps1 `
  -Topology single `
  -Experience installation `
  -Completion hybrid `
  -DisplayProfile venue_1080p `
  -DisplayMode single `
  -TouchDesignerVersion 2025.32820 `
  -Project .\projects\FlexShow-local.toe `
  -Output .\config\local-venue-1080p.json
```

The initializer refuses to replace an existing local profile unless `-Force`
is explicit. Do not use `-Force` on a profile containing private adapter paths
until those settings have been backed up. The generated render contract is:

```json
"render": {
  "display_mode": "single",
  "installation_width": 1920,
  "installation_height": 1080,
  "triple_surface_width": 1920,
  "triple_surface_height": 1080
}
```

Change only `display_mode` to `panoramic_wrap` or
`artistic_multi_angle` and restart after the single view passes. The individual
wall feeds remain 1920x1080; each horizontal mosaic is 5760x1080.

The three individual TOPs are the actual projector/LED feeds. Mosaics are for
desktop preview, capture, or a downstream mapper. Venue edge blend, warp,
color matching, and frame synchronization still belong in the projector/LED
mapping layer.

Selecting a generated-geometry provider on `SHOW_CONTROL` also enables and
initializes that provider's TouchDesigner result listener. Both generated-
geometry launchers wait up to 120 seconds for their matching local result port
(`9221` for MoGe-2, `9261` for Depth Anything) instead of failing immediately
with Windows `10061` during a cold start. Use `-ListenerWaitSeconds` to override
that bounded wait; selecting the provider before starting its worker remains
the required routing step.
Provider selection also changes the strict frame-state and camera-metadata
reader used by the temporal world. This makes MoGe-2 and Depth Anything safely
switchable in one TouchDesigner session without a stopped previous worker
forcing all point alpha to zero.
Each provider keeps its own reconstruction calibration: MoGe can retain its
commissioned installation scale while Depth Anything defaults to its native
`0.5–4.0 m` pseudo-metric slab.

The current 30-degree panoramic yaw intentionally overlaps a monocular
image-derived cloud across the side feeds. Increasing it toward 45 degrees is
appropriate only when the reconstructed world contains enough off-axis
geometry; otherwise the side cameras correctly see mostly empty background.
The wrap path now has its own 78-degree starting FOV and panoramic-only
procedural atmosphere. The atmosphere backfills empty wall pixels with
seam-continuous fog/noise; it never copies or stretches the generated source
image. `single` and `artistic_multi_angle` bypass this coverage stage.

For live tuning, open
`/project1/flexgpu/WORKING_PIPELINE/SHOW_CONTROL`. It provides one public
surface for geometry provider, display mode, completion/fog, interaction
strength/smoothing, panoramic yaw/FOV/coverage/noise, artistic yaw/offset/FOV,
optional audio routing, final-view color adjustment, and the 3080/4090/5090
quality profiles.
`Wallwidth` and `Wallheight` set every individual installation feed;
the wrap and artistic mosaics remain exactly three wall widths. Point-cloud
framing has one creative scale plus separate MoGe-2 and Depth Anything
provider scales. Quality changes preserve the configured wall outputs and do
not modify private StreamDiffusionTD internals.

The separate `Color Adjustment` tab controls `Brightness`, `Contrast`,
`Saturation`, `Gamma`, `Hue Shift`, `Temperature`, and `Tint`. It grades only
the public rendered point-cloud views: the single installation wall, all six
panoramic/artistic wall feeds, and both stereo preview eyes. It does not alter
`OUT_SOURCE_COLOR`, `OUT_COLOR`, or private StreamDiffusionTD output. Defaults
are neutral; disocclusion fog/background is left ungraded, and `Reset Color
Adjustment` returns every color value to neutral.

### Headset-independent VR rehearsal

The public builder now includes a default-off `VR_OUTPUT` foundation that can
be installed and tested before a Meta Quest 3 is available. It adds
`VR Simulation` and `VR Mock Hands` pages to `SHOW_CONTROL`, publishes
`VR_OUTPUT/OUT_LEFT_EYE`, `VR_OUTPUT/OUT_RIGHT_EYE`, and the sparse
`VR_OUTPUT/OUT_HAND_POSITIONS` contract, and routes two bounded mock hand
samples into the existing world-space interaction field. The installation and
all three-wall outputs keep their existing cameras and resolutions.

To add the foundation to an ignored 3080 working TOE, first save a rollback
checkpoint, stop streaming, and run this in the TouchDesigner Textport:

```python
from pathlib import Path
import importlib, sys
root = Path(r'C:\path\to\flexgpu-touchdesigner')
sys.path.insert(0, str(root / 'touchdesigner'))
import runtime_pipeline as rp
importlib.reload(rp)
rp.install_vr_foundation(op('/project1/flexgpu'))
```

Leave `Experience Mode` at `Installation Only` for the accepted wall show. For
desktop rehearsal, choose `VR` or `Combined`, keep `VR Pose / Hand Provider` at
`Desktop Mock`, and adjust mock head pose, eye size/IPD/FOV, hand positions,
and hand gain. `Reset Mock Head Pose` and `Reset Mock Hands` restore neutral
positions; switch `Mock Hand Interaction Enabled` off when the rehearsal ends.
The tracked implementation deliberately fails closed if `OpenVR` is selected:
it creates no OpenVR/OpenXR operator and never claims Quest tracking,
asymmetric runtime projection, predicted timing, lens correction, or compositor
submission. Those become a separate adapter and hardware acceptance step when
the headset is present.

The reversible live control validator now inventories 101 values, 12 pulses,
and 8 read-only statuses (121 FlexGPU controls total). Its 3080 report checker
requires the desktop-mock head/hand, eye-dimension, reset, and
installation-only restoration checks while explicitly returning
`headset_validation=not_performed`. Working TOE files and their ignored JSON
reports remain machine-local and are never part of the public sync.

The optional `Audio` tab mirrors the public
`STREAMDIFFUSION_ADAPTER` audio contract. `Audio Enabled` controls the one
active audio output, while `Audio Source` selects either `Human Voices Only`
or `Soundscape Only` through `audiosource_switch`; the two tracks are never
mixed. The public builder and bounded installer contain no audio filenames,
media, or machine paths. A combined local TOE must provide its own
`voices_only_audio`, `soundscape_audio`, `audiosource_switch`, and `audio_out`
operators at the documented adapter boundary.

The artistic offset has a separate outward/inward direction menu. `outward`
moves visible content away from the center wall (left farther left, right
farther right); `inward` restores the older motion. It affects only the two
artistic side cameras. The artistic center and all panoramic-wrap cameras are
unchanged.

`Left Wall View Scale`, `Center Wall View Scale`, and `Right Wall View Scale`
independently zoom the corresponding panoramic and artistic wall cameras. They
multiply the existing global/provider point-cloud scale, do not change the
1920x1080 wall resolution, and do not affect the single or stereo views.
Each wall also has signed horizontal and vertical camera-pan controls in
degrees. Zero preserves the base panoramic/artistic orientation; nonzero
values add a local pan only to that wall in both triple-wall modes.

The `Workers` page can open either public worker wrapper in its own visible
PowerShell console. It selects and initializes the matching provider before
launch, uses the selected quality profile and physical GPU index, and refuses
duplicate clicks from the same TouchDesigner session. `Stop MoGe-2 Worker` and
`Stop Depth Anything Worker` call the existing checkout-scoped public stop
wrapper, so `Ctrl+C` is not required. Stop the active provider before starting
the other one. The console exits with the foreground worker, so a stopped or
failed worker cannot leave an empty `-NoExit` shell that blocks the next launch
as "already running." The buttons never embed model weights, credentials, or
private component paths.

For combined podcast checkpoints, the validator also treats the nested public
`STREAMDIFFUSION_ADAPTER/show_control` as a black-box integration boundary. It
requires all 19 exposed values and pulses (playback, original/human-figure
visual path, crossfade/random seed, exclusive audio source, and source-side
color controls) while never reading private StreamDiffusionTD internals. The
bounded `touchdesigner/update_combined_podcast_3080.py` updater can refresh
that public adapter from a local home-podcast checkout without saving the TOE,
starting a model server, changing the StreamDiffusion operator list, or
accepting a 5090 project name. Run the timeline/scene pulses from the visible
panel and compare two stable `OUT_RGB` samples after a scene interval; an
unchanged or effectively near-black frame is a failed visual check even when
operator errors and output dimensions are clean.

The local `podcast.40.toe` introduced a different, reviewed storytelling
playlist: 136 stories, 619 scenes in each of three visual paths, 2,862 captions,
and a 3:18:58.720 audio clock. For this edition use
`touchdesigner/update_combined_storytelling_3080.py` and
`touchdesigner/validate_combined_storytelling_3080.py` instead of the legacy
dual-path updater. The migration extends the public podcast panel, retains a
disabled panel backup, adds three audio modes and story navigation, and binds
the continuous-image hold/interpolation modules from the local home-podcast
checkout. It preserves the current renderer list and geometry bridge inputs.
The main FlexGPU Audio page gains Narration + Ambient only when a combined
audio track exists. See [the combined playlist procedure](touchdesigner/README.md#combined-3080-storytelling-playlist-podcast40).

The approved Home Podcast `.41` audio update changes **Ambient Only** and
**Narration + Ambient** without replacing narration, captions, visual cues,
story navigation, or the clock. The accepted 3080 `.47` already uses these
tracks and passed all three native audio routes, a reopen/decode check, and
listening review. For an earlier accepted 3080 copy with the existing
playlist and single-generator host, run the read-only
`Test-HomePodcastAudioSync.ps1` preflight and follow the
[audio-only sync procedure](touchdesigner/README.md#3080-audio-only-update-podcast41).
The 3080 updater previews by default, requires a distinct saved 3080 rollback,
and does not change 4090/5090 projects, start models, or save the TOE. For an
existing 5090 receiver use the [separate 5090 audio-only procedure](touchdesigner/README.md#5090-audio-only-update-podcast41)
and its 5090-tagged rollback. The offline asset verifier is shared; the live
updates are not interchangeable.

Audio, reviewed manifests and playback helper modules are linked from the
local Home Podcast checkout. GitHub sync distributes scripts and docs only;
it does not transfer the assets, working TOE, or launcher config. The legacy
updater refuses a playlist-equipped adapter to avoid restoring the historical
two-path setup.

The playlist/control baseline was
`FlexShow-moge2-embody-podcast-local-3080.43.toe`. Its cold-reopen audit retained
the 136-story edition, passed 2,598 playlist checks and 311 FlexGPU control
checks, and confirmed seven 1920x1080 wall TOPs plus two 5760x1080 mosaics.
Generated-image, physical-sensor, headset and thermal acceptance remain
separate. The earlier single-generator 3080 front-end checkpoint was
`FlexShow-moge2-embody-podcast-local-3080.45.toe`: one selected private `.tox`,
native noise controls and previews, public Stop Server/offload, weighted audio
prompt forwarding, and optional temporal smoothing. On November 10, live audio
cue handoff and a 120-frame smoothing probe passed with no operator/shader
errors; the probe preserved settings and was removed. Smoothing was on at
50 ms, while RGB delivery to 3D remained off. A fresh two-provider/single/triple
visual audit, physical sensor/headset test, and thermal soak are **not** implied
by those front-end checks and were deferred for this source/GitHub sync.
The local launcher should target the latest accepted 3080 checkpoint with
`Set-FlexShowLocalProject.ps1 -ExpectedTier 3080ti_16gb`; the working TOE and
local config remain ignored. The migration and audit reject 5090 project names.

For a read-only host wiring/control report, use
`validate_streamdiffusion_host.validate()` inside the live TD Python namespace.
The mutating full Show Control audit now refuses **Follow Audio / Podcast
Prompts = On** so it cannot silently overwrite generator prompts while testing
scene controls. Turn follow off deliberately before that audit; native
Load/Start/Stop/Offload buttons still need separate live acceptance. The report
checker verifies all optional host value, pulse and status controls, including
audio sync status, without calling any of those buttons. See
[the host audit procedure](docs/STREAMDIFFUSION_HOST.md#install-and-validate).

For an existing destination with older controls, the validator can explicitly
audit installed features with `allow_absent_optional=True`. Only wholly absent
desktop-VR, separate Femto calibration-trim, and podcast scene-variant groups
are allowed; partial groups or other missing controls fail. It installs
nothing and never treats absent VR as a desktop-mock pass. The 5090 `.80` has
86 core controls plus 32 host controls, and an 18-control older podcast panel.
Use `expected_profile='5090'` and `operator_lookup=op` when importing the
validator in Textport. The read-only report checker takes
`-ExpectedProfile 5090` (or `4090` / `3080ti_16gb`); the memory-suffixed
`5090_32gb` and `4090_24gb` names are not worker profiles. See
[the 5090 audit procedure](docs/5090_MIGRATION.md#saved-80-host-and-control-audit).

If F1 reports that
`/project1/flexgpu/INSTALLATION_OUT/window1` is missing, run
`runtime_pipeline.install_perform_window(op('/project1/flexgpu'))` in the
TouchDesigner Textport. This bounded installer creates only the canonical
Window COMP and points it at `WORKING_PIPELINE/OUT_DISPLAY_ACTIVE`; it does not
select a monitor or save the TOE. Use Window Placement locally on each machine,
then re-run `validate_project.validate(..., require_live_source=True)` twice,
passing the first report's live-source digest to the second call.

For the current 3080 installation, generated-image aspect is preserved before
unprojection instead of forcing every source into a square. The MoGe-2 and
Depth Anything geometry launchers both use `-TargetPixels 147456` and
`-MaxEdge 512` when `-Profile 3080ti_16gb` is selected: a 512x512
StreamDiffusion frame becomes a 384x384 geometry texture, a 1024x567 frame
becomes 512x284, and a 1024x576 frame becomes 512x288. The 4090 and 5090
profiles do not inherit this 3080 pixel cap; unless explicitly overridden,
they keep their own worker-profile geometry limits. Changing between source
formats starts a new worker output session and resets temporal history; it does
not require different projector outputs. The single and six wall feeds remain
1920x1080, and the two mosaics remain 5760x1080.
The mosaics explicitly use square-pixel resolution aspect and TouchDesigner's
`Left to Right` Layout TOP mode, so mapper and floating-viewer consumers see a
true 16:3 left-center-right canvas rather than an inherited 16:9 aspect.

Do not accept the resolution parameter fields by themselves. A TouchDesigner
license tier can leave `resolutionw` and `resolutionh` at the requested values
while clamping the cooked TOP to a lower size. The live Show Control validator
now reads the actual `width` and `height` of the single wall, all six individual
triple-wall feeds, and both three-wide mosaics after restoring the venue
settings. For a commissioned 1920x1080 setup it therefore requires seven
1920x1080 wall TOPs and two 5760x1080 mosaic TOPs. If those checks report
1280x720 or 1280x240, activate a Commercial or Pro license, restart
TouchDesigner so the process picks it up, and rerun the validation.

Verify the ignored live report from PowerShell after the in-TouchDesigner
control sweep:

```powershell
.\scripts\Test-FlexShowControlReport.ps1 `
  -Report .\runtime\validation\show-controls-3080.json `
  -ExpectedProfile 3080ti_16gb
```

The checker is read-only. Worker and combined-podcast timeline/scene buttons
remain explicit live checks and are reported as
`external_validation_required`, rather than being silently counted as
automated passes.
Both reports label their scope as `public_control_mapping_and_output_dimensions`
and set `complete_live_acceptance=false`. A passing control sweep is not a
claim that every worker button, live image, sensor, headset, or thermal soak
has been tested. Test each geometry Start/Stop pair separately on the 3080,
including duplicate-start rejection and fresh results before stopping; use
actual generated imagery for the subsequent single/triple-output comparison.

MoGe-2 uses CUDA for model inference but also performs significant CPU work for
image resizing, tensor-to-array transfer, atlas packing, and transport. On the
accepted RTX 3080 Ti Laptop profile, keep `Geometry Capture FPS` at `5` unless
a measured test supports more. A live acceptance sample held 59-60
TouchDesigner FPS with fresh synchronized MoGe results at this setting; the
worker still consumed roughly 60% of total 20-thread CPU capacity. This is a
3080 operating note only and does not change the independent 4090 or 5090
profiles.

To refresh an older ignored working TOE without rebuilding the rest of the
network, stop the geometry worker and run these bounded Textport installers:

```python
from pathlib import Path; import importlib, sys; root = Path(r'C:\path\to\flexgpu-touchdesigner'); sys.path.insert(0, str(root / 'touchdesigner')); import runtime_pipeline as rp; importlib.reload(rp); flex = op('/project1/flexgpu'); rp.install_adaptive_source_resolution(flex); rp.install_output_framing_controls(flex); rp.install_wall_view_controls(flex); rp.install_worker_stop_controls(flex); rp.install_color_adjustment_controls(flex); rp.install_venue_1080p_outputs(flex)
```

The installers update only public reconstruction, managed Camera/Render
parameters, wall TOP resolutions, and `SHOW_CONTROL`. They never save the TOE
or inspect private StreamDiffusionTD internals. The wall-view installer adds
outward/inward artistic offset direction, independent left/center/right view
scale, and independent horizontal/vertical camera pan. The worker-stop
installer adds checkout-scoped stop buttons for MoGe-2 and Depth Anything.
The color installer updates only the nine public final-view grade shaders and
adds neutral, bounded controls; it leaves source RGB and geometry untouched.

For 3080 parity, pull this same published branch on the 3080 computer, open
only the latest `*-3080*.toe`, run the command above, select
`3080ti_16gb`, verify the physical GPU index, and pulse `Apply All Show
Controls`. Test both generated-geometry providers and all three display modes
before saving a new 3080-tagged checkpoint. Do not copy the 5090 `.toe`,
`config/local-5090*.json`, GPU UUID, worker state, or private component into
the 3080 project. The public installers are the migration path.

TouchDesigner Non-Commercial limits every image to 1280x1280. For development
without a Commercial/Educational/Pro key, apply the separate bounded preview
profile after the adaptive-resolution installer:

```python
rp.install_noncommercial_preview_outputs(op('/project1/flexgpu'))
```

This sets the single and six individual wall previews to 1280x720, both
three-wall mosaics to 1280x240, and the stereo development preview to
1280x360. It does not redefine the commissioned venue: after installing the
appropriate show license, restore native projector outputs with
`rp.install_venue_1080p_outputs(op('/project1/flexgpu'))`, yielding 1920x1080
per wall and 5760x1080 mosaics.

Native output resolution reduces final scaling blur but cannot create point
detail missing from the source or geometry grid. On the 3080, 1024x567 input
uses a 512x284 geometry grid and 1024x576 uses 512x288, near the same pixel
budget as 384x384 square input. Raising only the projector TOP dimensions still
merely resamples the existing cloud. On a 4090 or 5090, increase generated RGB,
geometry inference, and point budget together only after measuring that
machine; changing only projector dimensions does not add detail.

The scaffold is deliberately adapter-based. Connect the exact StreamDiffusionTD
component, camera SDK, and VR component available on the show machine rather
than burying those dependencies in the launcher.

After building `projects/FlexShow-local.toe`, select the intended experience
and save the project. Paste the validator into a Text DAT in that open project
and choose **Run Script**, or use another in-process TouchDesigner context with
the live `op()` namespace. Do not run it with system Python or the standalone
TouchDesigner `bin/python.exe`. Use a new evidence directory for every run:

```python
from datetime import datetime, timezone
from pathlib import Path
import sys

root = Path(r'C:\path\to\flexgpu-touchdesigner')
sys.path.insert(0, str(root / 'touchdesigner'))
import validate_project as validator

run = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
report = validator.validate(
    expected_build='1.2.1',
    expected_experience='combined',
    report_path=str(root / 'runtime' / 'td-validation' / run / 'report.json'),
    capture_dir=str(root / 'captures' / 'td-validation' / run),
)
failed = [item for item in report['checks'] if item['status'] != 'pass']
assert report['status'] == 'pass' and not failed, failed
print(report['status'], len(report['checks']), report['report_path'])
```

For a public handoff, remove private/paid components and machine-local paths
before that save and do not modify or rebuild the live project between saving
and validation. After the PASS, hash the exact ignored file, copy that inspected
file to the canonical path, and require byte-for-byte hash equality:

```powershell
$local = (Resolve-Path .\projects\FlexShow-local.toe).Path
$localHash = (Get-FileHash -LiteralPath $local -Algorithm SHA256).Hash
Copy-Item -LiteralPath $local -Destination .\projects\FlexShow.toe
$publicHash = (Get-FileHash -LiteralPath .\projects\FlexShow.toe -Algorithm SHA256).Hash
if ($publicHash -ne $localHash) { throw 'Canonical project does not match the validated file.' }
```

Then repeat the compressed-project manual inspection described below before
using `-AllowCanonicalProjectUpdate`. A hash proves file identity, not that a
`.toe` is free of private, paid, credential, or machine-local content.

It force-cooks managed shaders and active outputs, checks managed operator
types/errors, enforces exact active-mode dimensions, rejects blank/non-finite
visual readbacks, and verifies nontrivial synthetic installation/stereo capture
files. The local `.toe`, report, and captures are ignored and blocked from
public sync. Passing this validator still does not establish artistic quality,
calibrated scale, physical sensor behavior, headset comfort, sustained frame
rate, or venue readiness.

## Move the show to a 5090 workstation

Use two deliberately separate transfer channels:

1. **GitHub** carries the public, reproducible project: builders, runtime
   modules, launchers, tests, documentation, public presets, and the inspected
   canonical starter.
2. **A private local transfer** carries the accepted working `.toe`, private or
   paid `.tox` components, legally transferable model checkpoints, and any
   venue calibration. Never place credentials in either transfer.

On the 5090 PC, clone this repository and check out the same published branch.
Install the validated TouchDesigner baseline `2025.32820`, NVIDIA Studio
driver, Git, and Python 3.11. Do not copy `.venv`, `.flexgpu`, runtime manifests,
GPU UUIDs, logs, caches, or the old machine's `config/local-*.json`; regenerate
them for the new hardware.

After privately copying the accepted working TOE into `projects/`, generate a
new machine-local 5090 configuration. Choose the provider that should be active
when the project opens; both remain switchable later from `SHOW_CONTROL`:

```powershell
cd C:\path\to\flexgpu-touchdesigner
.\scripts\Initialize-FlexShow.ps1 `
  -Topology single `
  -Experience installation `
  -Completion hybrid `
  -DisplayProfile venue_1080p `
  -DisplayMode panoramic_wrap `
  -GeometryProvider moge2 `
  -Project .\projects\FlexShow-moge2-embody-podcast-local-5090.71.toe `
  -Output .\config\local-5090.json
```

Install the workers locally rather than copying their virtual environments:

```powershell
.\scripts\Initialize-MoGe2.ps1 -Install -DownloadModel
.\scripts\Initialize-DepthAnything.ps1 -Install -DownloadModel
.\scripts\Diagnose-FlexShow.ps1 -Config .\config\local-5090.json
.\scripts\Start-FlexShow.ps1 -Config .\config\local-5090.json
```

The last command is a launch preview; add `-Start` only after the plan names the
5090, the intended TOE, and the correct TouchDesigner build. Reaccept MoGe-2
and Depth Anything independently, then single, panoramic, artistic, stereo
preview, performance, and thermal behavior. A 5090 provides more quality
reserve but does not make the 3080's calibration, camera framing, or venue warp
portable. See [docs/5090_MIGRATION.md](docs/5090_MIGRATION.md) for the complete
source/destination checklist and private-transfer boundary.

## Testing and security

The optional Depth Anything runtime pins `transformers==5.27.1` and
`safetensors==0.8.0`. Both geometry runtimes pin `huggingface-hub==2.5.0`
and `opencv-python==5.1.0.95`. The candidate includes the
[Transformers serving fix](https://github.com/advisories/GHSA-p9cj-vqc4-6qf6).
FlexGPU does not launch `transformers serve`. The Depth Anything worker runs normal
inference offline with `trust_remote_code=False`, loads safetensors only, and
verifies the exact model, model-config, and processor-config SHA-256 values
before Transformers parses them. Treat any dependency update as one coherent
runtime candidate: repeat the pinned local-model inference audit and never
activate untested packages in either the 3080 or 5090 working environment.
Merging source does not install or activate a candidate.

**Open Pillow advisory:** the workers and tests still pin `Pillow==13.0.0`.
[GHSA-rr9w-vmjp-9cg9](https://github.com/advisories/GHSA-rr9w-vmjp-9cg9)
lists no patched release as of the December 2026 review. The project does not
call the affected `ImageMath` operations. Keep the alerts open and retest
all three manifests together when a fix ships.

The October 2026 security update replaces the incomplete Transformers 5.10.1
proposal and raises the source-test Python baseline to 3.11. A preview-first
offline CUDA smoke tool checks the installed pins, the custom-generation
consent regression, and synchronized geometry at 512x512, 1024x567, and
1024x576 source sizes. Stage it in a separate environment before replacing a
working worker environment; syncing source alone does not update installed
packages. See [dependency maintenance](docs/DEPENDENCY_MAINTENANCE.md).

The routine-update candidate retains Python 3.11 compatibility with
`numpy==2.4.6` and `scipy==1.17.1`; the newer NumPy 2.5 and SciPy 1.18 series
require Python 3.12. Source checks use `jsonschema==4.26.0`. These are staged
dependency pins, not authorization to upgrade either machine's live workers.

### Public GitHub sync policy

Sync project-owned source, documentation, tests, public configurations, CI,
the stock `projects/FlexShow.toe`, and original or explicitly redistributable
assets. Do **not** sync any of the following:

- credentials, API keys, access tokens, passwords, private keys, certificates,
  credential-bearing URLs, or non-placeholder `.env` files;
- the private `StreamDiffusionTD.tox`, machine-local components/configuration,
  site calibration, audience captures, depth/mask/confidence recordings,
  commissioning bundles, hardware profiles, telemetry, logs, or runtime state.
  All `.tox` files and every `.toe` except `projects/FlexShow.toe` are
  deliberately local by default; relax the `.tox` rule only after you explicitly
  confirm a component is project-owned or redistributable;
- model weights, paid SDKs/plugins/assets, or anything whose license does not
  explicitly permit redistribution. Free-to-use does not necessarily mean
  GitHub-redistributable; include the required license or notice for any
  redistributable third-party item;
- opaque archives (`.zip`, `.7z`, `.rar`, compressed tar files, and similar
  bundles). The guard does not unpack them, so distribute reviewed public
  contents in inspectable form or use a separately reviewed release process.

Keep excluded material in an ignored `private/`, `paid/`, `licensed/`,
`local-components/`, `models/`, `weights/`, `calibration/`, `captures/`,
`commissioning/`, `recordings/`, or `runtime/` directory. The public
`config/calibration.example.json` is synthetic documentation data, not a venue
profile. Never use `git add -f` to bypass this boundary. `.env.example` may
contain placeholders only.

The guard also recognizes structured local JSON/JSONL by content even after a
rename: hardware profiles, commissioning/frame-state data, real calibration,
runtime manifests, telemetry, TouchDesigner validation reports, support
bundles, and audience/sensor captures are blocked. Only the exact synthetic
`config/calibration.example.json` at that public path is exempt. This is defense
in depth; private `.tox`, credentials, paid/licensed material, local `.toe`
files, and captured audience data must never enter Git in the first place.

For audience-facing capture, define consent, purpose, retention, access, and
deletion rules before recording any RGB, depth, mask, confidence, or inferred
body data. The repository guard reduces accidental publication; it is not a
legal/privacy review and cannot make a capture safe to collect or retain.

Run the read-only guard at any time:

```powershell
.\scripts\Test-PublicSync.ps1 -Scope All -SelfTest -ExitWithCode
.\scripts\Sync-PublicRepo.ps1
```

The first command scans every non-ignored sync candidate, the exact Git index,
all local ref and annotated-tag metadata, and every historical blob reachable
from local refs (including a stash). It reports only path, rule, and line,
never the matched value; secret-bearing filenames are replaced with a hash.
Files above the 100 MiB scan ceiling fail closed and require a separate reviewed
distribution plan. The second command is also read-only without action
switches.
For an intentional full update:

```powershell
.\scripts\Sync-PublicRepo.ps1 `
  -Stage `
  -Commit `
  -Message "Describe the public update" `
  -Push
```

The guarded sync scans before staging, scans the resulting index and commit
message, and scans the complete history reachable from the exact `HEAD` it will
publish. A private local stash or unrelated private branch is therefore not
published and does not block that branch's sync. The script requires an
explicit commit message and refuses to push a dirty or uncommitted tree. It
pushes only the current branch with automatic tag following disabled. A change
to `projects/FlexShow.toe` additionally requires
`-AllowCanonicalProjectUpdate` after manual inspection: a compressed `.toe` can
embed a private component that a text scanner cannot reliably see. Keep the
working integration in ignored `projects/FlexShow-local.toe`; publish the
canonical project only after removing private `.tox`, credentials, paid assets,
and private paths.

These checks are defense in depth, not a license oracle. If a credential is ever
committed, revoke or rotate it immediately and purge it from Git history;
deleting it only from the latest revision is insufficient.

### Test suite

Local-first maintenance is the default: tests do not require a GitHub workflow,
and a source sync does not upgrade the installed worker environments. GitHub
keeps the publication and security backstops; the show does not call GitHub to
run these checks during playback.

Point the gate at the Python 3.11+ interpreter you intend to use, install the
same pinned source-test dependencies used by CI into that exact interpreter,
then run the complete non-publishing source release gate:

```powershell
$env:FLEXSHOW_PYTHON = (Get-Command python).Source
& $env:FLEXSHOW_PYTHON -m pip install --disable-pip-version-check -r .\requirements-test.txt
.\scripts\Test-FlexShowRelease.ps1

# Fast edit-time check; explicitly NOT full release or live-show acceptance.
.\scripts\Test-FlexShowRelease.ps1 -Mode Quick

# Optional read-only machine/config/ownership diagnostics in the same report.
.\scripts\Test-FlexShowRelease.ps1 -Mode Quick -Config .\config\local-moge2-3080.json
```

`Full` remains the default. Both modes check dependencies, compile Python,
validate public configurations, parse PowerShell, preview the sensor wrapper,
check TD Knowledge public wiring, and scan publication candidates/history.
Quick runs maintenance, Show Readiness, Show Ops, Rehearsal, Show Looks,
Show Monitor, Performance and 3080 render efficiency contracts. It tests
the handoff source checker with simulated
Git metadata, simulates the five-panel 5090 preview and #54 inventory, and checks
for the wrong profile, provider or workload without touching a workstation.
Full additionally runs the complete unit suite, synthetic benchmark, and
initializer/launcher smoke. The rehearsal contracts cover stale and paused
status, the combined staging preview, manual takes, wall routing, event
marking, guarded report export, and offline comparison without opening a `.toe`
or starting a worker.
Quick never substitutes for a pre-release Full check.

Each run writes pass/fail, stage timings, and an explicit `not_checked` list to
`runtime/validation/source-{quick|full}-latest.json`, including on test failure.
Use `-Report runtime/validation/my-check.json` for a retained checkpoint.
Reports must stay inside this checkout's ignored `runtime/`; symlink/junction
destinations are rejected. No report claims GPU, live visual, headset, or
thermal acceptance. Without `-Config`, local runtime readiness is not checked.

Set `FLEXSHOW_PYTHON` directly to `.venv\Scripts\python.exe` or another full
path when that is the intended runtime. The release script reports a focused
failure if the selected interpreter cannot load the schema validator or NumPy.

The release script selects an interpreter through the same logic as the
launcher, then requires Python 3.11+ and the reviewed Pillow pin before it
compiles `src`, `tools`, `tests`, and `touchdesigner`,
validates every shipped JSON profile, runs the unit suite and deterministic
3080 Ti benchmark, parses every PowerShell script, validates the public
TD Knowledge bridge contract, smoke-tests initializer write/read/validation
with synthetic GPUs, and scans the exact candidates, index, and history
reachable from `HEAD`. `-AllRefs` performs the stricter scan of every local
branch, tag, and stash. CI uses `-SkipPublicSync` only because its separate
publication-safety job already performs that all-ref scan.
Regression coverage includes bridge DAT imports in a clean interpreter,
component-qualified TOP-to-POP position/color attributes, native Windows
process identity with its compatibility fallback, and heartbeat publication
without relying on process-launch delay.

This source gate uses temporary and gitignored outputs, but it does not mutate
Git or tracked project files. It does not launch TouchDesigner, open the
canonical `.toe`, load private adapters, or exercise physical sensors, GPUs,
transport, headset, or venue output. Run the timestamped TouchDesigner validator
above and complete hardware acceptance separately. `Sync-PublicRepo.ps1` still
repeats its own publication checks before staging, committing, or pushing.

For a focused unit-only rerun:

```powershell
python -m unittest discover -s tests -v
```

GitHub runs fewer repeated jobs while preserving the full release path:

| Event | Source checks after publication safety |
| --- | --- |
| PR changing code, dependencies, workflows, or unknown paths | Full on Windows/Python 3.11 |
| PR changing only README, `docs/*.md`, or LICENSE | Quick on Windows/Python 3.11 |
| Push to `main` after merge | Quick on Windows/Python 3.11 |
| Actions **Run workflow**, or a published release | Full on Windows/Python 3.11 and 3.12, plus portable Linux/Python 3.12 tests |

Publication safety always runs, including docs-only changes. Missing/invalid
diff information takes the full PR path. New PR commits cancel obsolete PR
runs, never a manual or release run. GitHub CodeQL default setup and Dependabot
alerts remain enabled independently of this workflow. Routine Python and
Actions dependency PRs are grouped monthly (one open routine group per
ecosystem); security-update groups are separate and do not wait for that
routine schedule. Nothing auto-merges or installs an update on either GPU.

This public repository uses standard runners, whose compute minutes are
[free](https://docs.github.com/en/billing/concepts/product-billing/github-actions).
Reduced runs save repeat work, not a promised dollar amount. No workflow
artifacts, paid larger runners, self-hosted show-machine runners, or additional
caches are introduced. Keeping CodeQL and Dependabot means GitHub usage is
reduced, not zero. Their dynamic jobs are not controlled solely by `ci.yml`.
For candidate worker validation, explicit per-launch acceptance, and rollback,
see [dependency maintenance](docs/DEPENDENCY_MAINTENANCE.md).

Superseded test copies can be retired after target/dependency review. The
read-only `scripts/Get-TestEnvironmentInventory.ps1` reports explicit staging
environments and tracked-file/reference/keep guards; it never deletes files or
infers non-use from age. Keep the working environments, latest unactivated candidates, source
tester, validation evidence, models, TOEs, MCP/library, and machine-local settings.
Prefer recoverable Recycle Bin cleanup of verified disposable task artifacts;
see [test-artifact retirement](docs/DEPENDENCY_MAINTENANCE.md#retire-disposable-test-artifacts-after-verification).

`AGENTS.md` records the standing task-completion cleanup preference: after
verification, the agent cleans up known disposable task artifacts without asking
again, checks shared dependencies, keeps anything uncertain, and briefly reports
material cleanup and recoverability. This does not enable background sweeps,
startup deletion, or automatic Recycle Bin emptying.

Configuration files may contain arbitrary process commands. Treat downloaded
or shared configurations as executable input: inspect them before using
`-Start`. Shutdown records include process creation time, executable identity,
and a command-line hash so stale PID reuse fails closed. Do not edit or trust a
runtime manifest supplied by another user.

Process configuration cannot override launcher-owned `CUDA_*` or `FLEXGPU_*`
variables. Secret-like environment values, command arguments, credentialed
URLs, plans, manifests, diagnostics, and CLI errors are redacted for display;
the real launch command/environment still receives values where needed.
Redaction is not permission to store credentials in a public configuration—use
machine-local environment/secret management and keep credentials out of Git.

If `-Experience`, `-Completion`, `-Tier`, GPU selection, or another injected
launch setting differs from an already running process, Start refuses to reuse
the old environment. Stop the owned process, preview again, and then restart.

On Windows, an authorized `-Stop` force-terminates only the identity-verified
show processes recorded by this project. Save any interactive TouchDesigner
edits in those launched processes before stopping them.

## Production order

1. Rebuild an ignored v1.2.1 local `.toe`, run `validate_project.py`, and inspect
   its synthetic captures without publishing the local report or project.
2. Generate/inspect a synthetic commissioning bundle, then measure and validate
   the real camera/sensor calibration locally under an explicit privacy plan.
3. Profile the target GPU layout and make installation-only work with sensor
   geometry and generated color.
4. Tune thick points/fog and procedural backfill separately, then hybrid.
5. Add VR-only and keep the headset renderer independent from AI updates.
6. Test combined mode at the 3080 preset before increasing any budget.
7. Exercise readiness-aware status, controlled AI recovery, and thermal/transport
   soaks before an audience run.
8. Move AI to a second GPU/computer using a profile change, without changing
   the artistic world network.

For the process split and failure behavior, read
[docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).  For the frame/metadata interface,
read [docs/WORLDBUS.md](docs/WORLDBUS.md).
For the selectable relative-depth generated geometry path, read
[docs/DEPTH_ANYTHING_GEOMETRY.md](docs/DEPTH_ANYTHING_GEOMETRY.md).

## License

This project is released under the [MIT License](LICENSE).
