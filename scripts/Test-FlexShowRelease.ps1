<#
.SYNOPSIS
Runs Full (default) or Quick non-publishing FlexShow source verification.

.DESCRIPTION
Compiles Python sources, validates shipped profiles, runs the unit suite and
synthetic benchmark, parses every PowerShell script, smoke-tests the machine
initializer with synthetic hardware, verifies the default-off Depth Anything
wrapper's accepted rehearsal defaults, validates the public TD Knowledge
bridge wiring, and checks the exact public surface. The Python source tests
also require the canonical Perform Mode Window COMP contract, strict optional
live-source visibility/change gates, and both the FlexGPU and combined-podcast
public Show Control inventories, including the default-off desktop VR head/hand
foundation. A separate read-only live-report checker
rejects cooked wall dimensions that were silently clamped by the active
TouchDesigner license tier.
The unit stage includes cold-reopen bridge imports, component-qualified
TOP-to-POP attribute mappings, and native/fallback Windows process-identity
regressions.

The script never launches TouchDesigner or show processes. Live TouchDesigner,
private adapter, physical sensor, dual-GPU, headset, and venue acceptance tests
remain separate machine-local gates. It uses temporary and ignored outputs but
never changes Git state or tracked project files.
Quick runs maintenance, Show Readiness, Show Ops, Rehearsal, Show Monitor,
Performance, 3080 render efficiency and Show Looks contracts, including
offline comparison, bridge result expiry
and synthetic look rollback, without the full unit suite, benchmark, or
initializer smoke. Tests simulate the five-panel 5090 preview, PR #54
render inventory and v3 comparisons. The read-only handoff guard checks
PRs #47-#54 with simulated Git metadata. No worker, timing or render upgrade.
Quick is not release or hardware acceptance.
Both modes retain publication checks unless the caller
explicitly delegates them to CI with SkipPublicSync. Optional Config runs
read-only local diagnostics. JSON reports always enumerate unchecked areas.
#>
#Requires -Version 5.1
[CmdletBinding()]
param(
    [ValidateSet('Quick', 'Full')]
    [string]$Mode = 'Full',

    [string]$Report = '',

    # Optional read-only machine diagnostics; never start the live project.
    [string]$Config = '',

    [switch]$SkipPublicSync,

    [switch]$AllRefs
)

. (Join-Path $PSScriptRoot '_FlexShow.Common.ps1')
. (Join-Path $PSScriptRoot '_LocalVerification.Common.ps1')

if ($SkipPublicSync -and $AllRefs) {
    throw '-AllRefs cannot be combined with -SkipPublicSync.'
}

$root = Get-FlexShowRepositoryRoot
$python = Get-FlexShowPython
$releaseChecks = [System.Collections.Generic.List[object]]::new()
$releaseStarted = [DateTime]::UtcNow
$releasePassed = $false
if (-not $Report) { $Report = "runtime/validation/source-$($Mode.ToLowerInvariant())-latest.json" }
$reportPath = Resolve-FlexGpuLocalReportPath -Root $root -Path $Report
$publicChecker = Join-Path $PSScriptRoot 'Test-PublicSync.ps1'
$initializer = Join-Path $PSScriptRoot 'Initialize-FlexShow.ps1'
$startWrapper = Join-Path $PSScriptRoot 'Start-FlexShow.ps1'
$recoverWrapper = Join-Path $PSScriptRoot 'Recover-FlexShow.ps1'
$depthAnythingWrapper = Join-Path $PSScriptRoot 'Start-DepthAnythingWorker.ps1'
$tdKnowledgeBridgeChecker = Join-Path $PSScriptRoot 'Test-TDKnowledgeBridge.ps1'

function Invoke-ReleaseCheck {
    param([string]$Name, [scriptblock]$Action)
    $timer = [Diagnostics.Stopwatch]::StartNew()
    $status = 'fail'
    try {
        & $Action
        $status = 'pass'
    } finally {
        $timer.Stop()
        $releaseChecks.Add([ordered]@{
            name = $Name; status = $status; elapsed_ms = $timer.ElapsedMilliseconds
        })
    }
}

function Invoke-CheckedPython {
    param(
        [Parameter(Mandatory = $true)]
        [string]$Name,

        [Parameter(Mandatory = $true)]
        [string[]]$Arguments
    )

    Invoke-ReleaseCheck -Name $Name -Action {
        Write-Host "[FlexShow release] $Name"
        $commandArguments = [System.Collections.Generic.List[string]]::new()
        foreach ($prefixArgument in $python.PrefixArgs) {
            $commandArguments.Add($prefixArgument)
        }
        foreach ($argument in $Arguments) {
            $commandArguments.Add($argument)
        }

        $previousErrorActionPreference = $ErrorActionPreference
        $hadNativePreference = Test-Path Variable:PSNativeCommandUseErrorActionPreference
        $previousNativePreference = $null
        if ($hadNativePreference) {
            $previousNativePreference = $PSNativeCommandUseErrorActionPreference
            $PSNativeCommandUseErrorActionPreference = $false
        }
        try {
            # unittest writes normal progress to stderr. Do not promote it to a
            # terminating PowerShell error; the native exit code is authoritative.
            $ErrorActionPreference = 'Continue'
            # A pipeline also waits for GUI-subsystem Python launchers on
            # Windows; otherwise a child can outlive this check and its temp
            # directory, producing a premature pass or missing benchmark file.
            & $python.Executable @commandArguments | Out-Host
            $exitCode = $LASTEXITCODE
        }
        finally {
            $ErrorActionPreference = $previousErrorActionPreference
            if ($hadNativePreference) {
                $PSNativeCommandUseErrorActionPreference = $previousNativePreference
            }
        }
        if ($exitCode -ne 0) {
            throw "$Name failed with code $exitCode."
        }
    }
}

function Test-PowerShellSources {
    Write-Host '[FlexShow release] Parse PowerShell scripts'
    $failures = [System.Collections.Generic.List[string]]::new()
    $files = @(Get-ChildItem -LiteralPath $PSScriptRoot -Filter '*.ps1' -File |
        Sort-Object -Property Name)
    foreach ($file in $files) {
        $tokens = $null
        $parseErrors = $null
        [System.Management.Automation.Language.Parser]::ParseFile(
            $file.FullName,
            [ref]$tokens,
            [ref]$parseErrors
        ) | Out-Null
        foreach ($parseError in @($parseErrors)) {
            $failures.Add(
                "$($file.Name):$($parseError.Extent.StartLineNumber): $($parseError.Message)"
            )
        }
    }
    if ($failures.Count -gt 0) {
        throw "PowerShell parsing failed:`n$($failures -join [Environment]::NewLine)"
    }
    Write-Host "[FlexShow release] parsed $($files.Count) PowerShell script(s)"
}

function Test-TDKnowledgeBridgeWiring {
    Write-Host '[FlexShow release] Smoke-test TD Knowledge bridge public wiring'
    if (-not (Test-Path -LiteralPath $tdKnowledgeBridgeChecker -PathType Leaf)) {
        throw "TD Knowledge bridge checker does not exist: $tdKnowledgeBridgeChecker"
    }
    $output = & $tdKnowledgeBridgeChecker -SkipLocalConfig
    $result = @($output)[-1] | ConvertFrom-Json
    if (
        $result.status -ne 'ok' -or
        $result.project_id -ne 'flexgpu-touchdesigner' -or
        $result.root_operator -ne '/project1/flexgpu' -or
        $result.local_config -ne 'skipped'
    ) {
        throw 'TD Knowledge bridge public wiring failed its result contract.'
    }
}

function Test-DepthAnythingWrapperPreview {
    Write-Host '[FlexShow release] Smoke-test Depth Anything wrapper accepted rehearsal defaults'
    $previewOutput = & $depthAnythingWrapper -Backend mock -Capture mock
    $preview = @($previewOutput)[-1] | ConvertFrom-Json
    if ($preview.status -ne 'preview' -or
        $preview.profile -ne '3080ti_16gb' -or
        $preview.backend -ne 'mock' -or
        $preview.capture -ne 'mock' -or
        $preview.webcam_will_open -or
        $preview.camera_backend -ne 'auto' -or
        $preview.camera_resolution[0] -ne 640 -or
        $preview.camera_resolution[1] -ne 480 -or
        $preview.input_size -ne 384 -or
        $preview.output_size[0] -ne 256 -or
        $preview.output_size[1] -ne 144 -or
        $preview.inference_hz -ne 5.0 -or
        $preview.contains_rgb) {
        throw 'Depth Anything wrapper preview does not match the accepted default-off 3080 rehearsal contract.'
    }
}

function Test-InitializerSmoke {
    param(
        [Parameter(Mandatory = $true)]
        [string]$TemporaryDirectory,

        [Parameter(Mandatory = $true)]
        [string]$LocalConfig
    )

    Write-Host '[FlexShow release] Smoke-test machine initializer'
    $fakeSmi = Join-Path $TemporaryDirectory 'nvidia-smi.cmd'
    $fakeTouchDesigner = Join-Path $TemporaryDirectory 'TouchDesigner.exe'
    $fakeProgramFiles = Join-Path $TemporaryDirectory 'Program Files'
    $fakeTouchDesignerStandard = Join-Path $fakeProgramFiles 'Derivative\TouchDesigner\bin\TouchDesigner.exe'
    $fakeTouchDesigner32820 = Join-Path $fakeProgramFiles 'Derivative\TouchDesigner.2025.32820\bin\TouchDesigner.exe'
    $fakeTouchDesigner33060 = Join-Path $fakeProgramFiles 'Derivative\TouchDesigner.2025.33060\bin\TouchDesigner.exe'
    $fakeProject = Join-Path $TemporaryDirectory 'FlexShow-candidate-local.toe'
    $smiOutput = @'
@echo off
echo 0, GPU-low, 00000000:01:00.0, NVIDIA GeForce RTX 3080 Ti Laptop GPU, 16384, 555.10
echo 1, GPU-high, 00000000:02:00.0, NVIDIA GeForce RTX 4090, 24564, 555.10
'@
    [System.IO.File]::WriteAllText(
        $fakeSmi,
        $smiOutput,
        [System.Text.Encoding]::ASCII
    )
    [System.IO.File]::WriteAllBytes($fakeTouchDesigner, [byte[]]@())
    foreach ($fakeVersionedExecutable in @(
        $fakeTouchDesignerStandard,
        $fakeTouchDesigner32820,
        $fakeTouchDesigner33060
    )) {
        New-Item -ItemType Directory -Path ([System.IO.Path]::GetDirectoryName($fakeVersionedExecutable)) -Force | Out-Null
        [System.IO.File]::WriteAllBytes($fakeVersionedExecutable, [byte[]]@())
    }
    [System.IO.File]::WriteAllBytes($fakeProject, [byte[]]@())

    Write-Host '[FlexShow release] Smoke-test TouchDesigner version inventory and selectors'
    $previousProgramFiles = $env:ProgramFiles
    $previousPath = $env:PATH
    try {
        $env:ProgramFiles = $fakeProgramFiles
        $env:PATH = ''
        $inventoryOutput = & $initializer -ListTouchDesigner -Json
        $inventoryValue = @($inventoryOutput)[-1] | ConvertFrom-Json
        $inventory = @($inventoryValue | ForEach-Object { $_ })
        if (@($inventory | Where-Object { $_.version -eq '2025.32820' }).Count -ne 1 -or
            @($inventory | Where-Object { $_.version -eq '2025.33060' }).Count -ne 1) {
            throw 'Initializer did not report both synthetic TouchDesigner versions.'
        }

        $defaultPreview = & $initializer `
            -Topology auto `
            -NvidiaSmi $fakeSmi `
            -Output $LocalConfig `
            -WhatIf `
            -Json
        $defaultResult = @($defaultPreview)[-1] | ConvertFrom-Json
        if ($defaultResult.touchdesigner_selection -ne 'validated_baseline' -or
            $defaultResult.touchdesigner_version -ne '2025.32820' -or
            -not [string]::Equals(
                [System.IO.Path]::GetFullPath($defaultResult.touchdesigner),
                [System.IO.Path]::GetFullPath($fakeTouchDesigner32820),
                [System.StringComparison]::OrdinalIgnoreCase
            )) {
            throw 'Initializer did not preserve the validated TouchDesigner baseline.'
        }

        $disabledBaseline = "$fakeTouchDesigner32820.disabled"
        Move-Item -LiteralPath $fakeTouchDesigner32820 -Destination $disabledBaseline
        try {
            $candidateOnlyRejected = $false
            try {
                & $initializer `
                    -Topology auto `
                    -NvidiaSmi $fakeSmi `
                    -Output $LocalConfig `
                    -WhatIf `
                    -Json *> $null
            }
            catch {
                if ($_.Exception.Message -like '*validated TouchDesigner baseline*not found uniquely*') {
                    $candidateOnlyRejected = $true
                }
                else {
                    throw
                }
            }
            if (-not $candidateOnlyRejected) {
                throw 'Initializer automatically selected an unvalidated TouchDesigner candidate.'
            }
        }
        finally {
            Move-Item -LiteralPath $disabledBaseline -Destination $fakeTouchDesigner32820
        }

        foreach ($versionCase in @(
            [pscustomobject]@{ Version = '2025.32820'; Executable = $fakeTouchDesigner32820 },
            [pscustomobject]@{ Version = '2025.33060'; Executable = $fakeTouchDesigner33060 }
        )) {
            $versionPreview = & $initializer `
                -Topology auto `
                -NvidiaSmi $fakeSmi `
                -TouchDesignerVersion $versionCase.Version `
                -Output $LocalConfig `
                -WhatIf `
                -Json
            $versionResult = @($versionPreview)[-1] | ConvertFrom-Json
            if ($versionResult.touchdesigner_version -ne $versionCase.Version -or
                $versionResult.touchdesigner_selection -ne 'explicit_version' -or
                -not [string]::Equals(
                    [System.IO.Path]::GetFullPath($versionResult.touchdesigner),
                    [System.IO.Path]::GetFullPath($versionCase.Executable),
                    [System.StringComparison]::OrdinalIgnoreCase
                )) {
                throw "Initializer selected the wrong TouchDesigner executable for $($versionCase.Version)."
            }
            if (Test-Path -LiteralPath $LocalConfig) {
                throw 'TouchDesigner version selector preview unexpectedly wrote a local configuration.'
            }

            $versionWriteOutput = & $initializer `
                -Topology auto `
                -NvidiaSmi $fakeSmi `
                -TouchDesignerVersion $versionCase.Version `
                -Project $fakeProject `
                -Output $LocalConfig `
                -Force `
                -Json
            $versionWriteResult = @($versionWriteOutput)[-1] | ConvertFrom-Json
            $versionWritten = Get-Content -LiteralPath $LocalConfig -Raw | ConvertFrom-Json
            if (-not [string]::Equals(
                [System.IO.Path]::GetFullPath($versionWriteResult.project),
                [System.IO.Path]::GetFullPath($fakeProject),
                [System.StringComparison]::OrdinalIgnoreCase
            )) {
                throw "Initializer did not report the selected project for $($versionCase.Version)."
            }
            foreach ($processProperty in $versionWritten.processes.psobject.Properties) {
                if (-not [string]::Equals(
                    [System.IO.Path]::GetFullPath($processProperty.Value.executable),
                    [System.IO.Path]::GetFullPath($versionCase.Executable),
                    [System.StringComparison]::OrdinalIgnoreCase
                ) -or -not [string]::Equals(
                    [System.IO.Path]::GetFullPath($processProperty.Value.project),
                    [System.IO.Path]::GetFullPath($fakeProject),
                    [System.StringComparison]::OrdinalIgnoreCase
                )) {
                    throw "Initializer wrote the wrong executable or project for $($versionCase.Version)."
                }
            }
            Remove-Item -LiteralPath $LocalConfig -Force
        }

        $mutualExclusionRejected = $false
        try {
            & $initializer `
                -Topology auto `
                -NvidiaSmi $fakeSmi `
                -TouchDesignerExe $fakeTouchDesigner32820 `
                -TouchDesignerVersion '2025.32820' `
                -Output $LocalConfig `
                -WhatIf `
                -Json *> $null
        }
        catch {
            if ($_.Exception.Message -like '*cannot be combined*') {
                $mutualExclusionRejected = $true
            }
            else {
                throw
            }
        }
        if (-not $mutualExclusionRejected) {
            throw 'Initializer accepted conflicting TouchDesigner selectors.'
        }

        $unknownVersionRejected = $false
        try {
            & $initializer `
                -Topology auto `
                -NvidiaSmi $fakeSmi `
                -TouchDesignerVersion '2025.99999' `
                -Output $LocalConfig `
                -WhatIf `
                -Json *> $null
        }
        catch {
            if ($_.Exception.Message -like '*was not found*') {
                $unknownVersionRejected = $true
            }
            else {
                throw
            }
        }
        if (-not $unknownVersionRejected) {
            throw 'Initializer accepted an unavailable TouchDesigner version.'
        }
    }
    finally {
        if ($null -eq $previousProgramFiles) {
            Remove-Item Env:ProgramFiles -ErrorAction SilentlyContinue
        }
        else {
            $env:ProgramFiles = $previousProgramFiles
        }
        if ($null -eq $previousPath) {
            Remove-Item Env:PATH -ErrorAction SilentlyContinue
        }
        else {
            $env:PATH = $previousPath
        }
    }

    $preview = & $initializer `
        -Topology auto `
        -NvidiaSmi $fakeSmi `
        -TouchDesignerExe $fakeTouchDesigner `
        -Output $LocalConfig `
        -WhatIf `
        -Json
    if (Test-Path -LiteralPath $LocalConfig) {
        throw 'Initializer -WhatIf unexpectedly wrote a local configuration.'
    }
    $previewResult = @($preview)[-1] | ConvertFrom-Json
    if ($previewResult.status -ne 'ok' -or $previewResult.topology -ne 'dual_local') {
        throw 'Initializer -WhatIf returned an unexpected plan.'
    }

    $output = & $initializer `
        -Topology auto `
        -DisplayProfile venue_1080p `
        -DisplayMode panoramic_wrap `
        -GeometryProvider depth_anything `
        -NvidiaSmi $fakeSmi `
        -TouchDesignerExe $fakeTouchDesigner `
        -Output $LocalConfig `
        -Force `
        -Json
    if (-not (Test-Path -LiteralPath $LocalConfig -PathType Leaf)) {
        throw 'Initializer smoke test did not write its local configuration.'
    }
    $result = @($output)[-1] | ConvertFrom-Json
    if ($result.status -ne 'ok' -or $result.topology -ne 'dual_local' -or
        $result.tier -ne 'auto' -or $result.ai_tier -ne '4090' -or
        $result.render_tier -ne '3080ti_16gb' -or
        $result.display_profile -ne 'venue_1080p' -or
        $result.display_mode -ne 'panoramic_wrap' -or
        $result.geometry_provider -ne 'depth_anything' -or
        $result.ai_gpu.index -ne 1 -or $result.render_gpu.index -ne 0) {
        throw 'Initializer smoke test returned an unexpected GPU assignment.'
    }

    $written = Get-Content -LiteralPath $LocalConfig -Raw | ConvertFrom-Json
    if ($written.topology -ne $result.topology -or
        $written.tier -ne $result.tier -or
        $written.gpu.ai.uuid -ne $result.ai_gpu.uuid -or
        $written.gpu.render.uuid -ne $result.render_gpu.uuid -or
        $written.processes.ai.executable -ne $fakeTouchDesigner -or
        $written.processes.world.executable -ne $fakeTouchDesigner -or
        $written.source.geometry_provider -ne 'depth_anything' -or
        $written.source.frame_state_operator -ne 'DEPTH_ANYTHING_GEOMETRY_BRIDGE/FRAME_STATE' -or
        $written.source.camera_metadata_operator -ne 'DEPTH_ANYTHING_GEOMETRY_BRIDGE/CAMERA_METADATA' -or
        $written.render.display_mode -ne 'panoramic_wrap' -or
        $written.render.installation_width -ne 1920 -or
        $written.render.installation_height -ne 1080 -or
        $written.render.triple_surface_width -ne 1920 -or
        $written.render.triple_surface_height -ne 1080 -or
        $written.transport.type -ne 'touch_tcp') {
        throw 'Written initializer configuration does not match its result.'
    }

    # The release smoke runs safely while a real show session is active. Give
    # its dry-run Start/Recover checks an isolated manifest directory instead
    # of allowing the generated config to inspect .flexgpu/local.
    $releaseRuntime = Join-Path $TemporaryDirectory 'runtime'
    $written.runtime_dir = $releaseRuntime
    $utf8WithoutBom = [System.Text.UTF8Encoding]::new($false)
    [System.IO.File]::WriteAllText(
        $LocalConfig,
        (($written | ConvertTo-Json -Depth 100) + "`n"),
        $utf8WithoutBom
    )

    Invoke-CheckedPython -Name 'Validate initializer output' -Arguments @(
        'tools/validate_configs.py',
        $LocalConfig
    )

    Write-Host '[FlexShow release] Smoke-test Start/Recover readiness arguments'
    foreach ($wrapper in @($startWrapper, $recoverWrapper)) {
        foreach ($testCase in @(
            [pscustomobject]@{ Name = 'omitted'; Include = $false; Expected = 0 },
            [pscustomobject]@{ Name = 'zero'; Include = $true; Expected = 0 },
            [pscustomobject]@{ Name = 'nonzero'; Include = $true; Expected = 2500 }
        )) {
            $wrapperArguments = @{
                Config = $LocalConfig
                NvidiaSmi = $fakeSmi
                Json = $true
            }
            if ($testCase.Include) {
                $wrapperArguments['WaitReadyMs'] = $testCase.Expected
            }
            $wrapperOutput = & $wrapper @wrapperArguments
            $wrapperResult = @($wrapperOutput)[-1] | ConvertFrom-Json
            if ($wrapperResult.status -ne 'dry-run' -or
                [int]$wrapperResult.runtime.wait_ready_ms -ne $testCase.Expected) {
                $wrapperName = [System.IO.Path]::GetFileName($wrapper)
                throw "$wrapperName failed the $($testCase.Name) WaitReadyMs preview contract."
            }
        }
    }
}

$temporaryRoot = [System.IO.Path]::GetFullPath([System.IO.Path]::GetTempPath())
$verificationId = [guid]::NewGuid().ToString('N')
$temporaryDirectory = [System.IO.Path]::GetFullPath(
    (Join-Path $temporaryRoot ("flexshow-release-$verificationId"))
)
$localConfig = Join-Path $root ("config\local-release-$verificationId.json")
$benchmarkSummary = Join-Path $temporaryDirectory 'benchmark-summary.json'

Push-Location $root
try {
    New-Item -ItemType Directory -Path $temporaryDirectory -Force | Out-Null

    Write-Host "[FlexShow release] Python source: $($python.Source)"
    try {
        Invoke-CheckedPython -Name 'Check source-test Python baseline' -Arguments @(
            '-c',
            'import sys; sys.exit(0 if sys.version_info >= (3, 11) else 1)'
        )
    }
    catch {
        throw 'The source release gate requires Python 3.11+ for the pinned Pillow version. Set FLEXSHOW_PYTHON to a separate test environment; the dependency-free launcher still supports Python 3.10.'
    }
    try {
        Invoke-CheckedPython -Name 'Check pinned schema validator' -Arguments @(
            '-c',
            "import importlib.metadata as m; raise SystemExit(0 if m.version('jsonschema') == '4.26.0' else 1)"
        )
    }
    catch {
        throw "The selected Python runtime ($($python.Source)) must contain jsonschema==4.26.0. Install it into that exact interpreter or set FLEXSHOW_PYTHON. $($_.Exception.Message)"
    }

    try {
        Invoke-CheckedPython -Name 'Check NumPy source-test dependency' -Arguments @(
            '-c',
            "import numpy"
        )
    }
    catch {
        throw "The selected Python runtime ($($python.Source)) must contain NumPy. Install requirements-test.txt into that exact interpreter or set FLEXSHOW_PYTHON. $($_.Exception.Message)"
    }

    try {
        Invoke-CheckedPython -Name 'Check pinned Pillow source-test dependency' -Arguments @(
            '-c',
            "import importlib.metadata as m; from PIL import Image; raise SystemExit(0 if m.version('Pillow') == '13.0.0' else 1)"
        )
    }
    catch {
        throw "The selected Python runtime ($($python.Source)) must contain Pillow==13.0.0. Install requirements-test.txt into that exact interpreter or set FLEXSHOW_PYTHON. $($_.Exception.Message)"
    }

    Invoke-CheckedPython -Name 'Compile Python sources' -Arguments @(
        '-m', 'compileall', '-q', 'src', 'tools', 'tests', 'touchdesigner'
    )
    Invoke-CheckedPython -Name 'Validate shipped configurations' -Arguments @(
        'tools/validate_configs.py'
    )
    if ($Mode -eq 'Full') {
        Invoke-CheckedPython -Name 'Run unit tests' -Arguments @(
            # Quiet mode still prints failures and the final count while avoiding
            # hundreds of progress lines on constrained CI/operator log pipes.
            '-m', 'unittest', 'discover', '-s', 'tests', '-q'
        )
        Invoke-CheckedPython -Name 'Run synthetic 3080 Ti benchmark' -Arguments @(
            'tools/benchmark_flexshow.py',
            'synthetic',
            '--tier', '3080ti_16gb',
            '--samples', '32',
            '--pattern', 'cycle',
            '--summary-json', $benchmarkSummary,
            '--compact'
        )
        if (-not (Test-Path -LiteralPath $benchmarkSummary -PathType Leaf)) {
            throw 'Synthetic benchmark did not write its summary.'
        }
        $benchmark = Get-Content -LiteralPath $benchmarkSummary -Raw | ConvertFrom-Json
        if ($benchmark.status -ne 'ok' -or $benchmark.processed_samples -ne 32) {
            throw 'Synthetic benchmark summary failed its result contract.'
        }
    } else {
        Invoke-CheckedPython -Name 'Run quick maintenance and show-control contracts (not the full suite)' -Arguments @(
            '-m', 'unittest', '-q',
            'tests.test_ci_scope', 'tests.test_local_maintenance', 'tests.test_codex_defaults',
            'tests.test_5090_handoff',
            'tests.test_dependency_maintenance', 'tests.test_release_script_source',
            'tests.test_show_readiness', 'tests.test_show_ops', 'tests.test_show_rehearsal',
            'tests.test_compare_rehearsals', 'tests.test_show_looks', 'tests.test_show_monitor',
            'tests.test_show_performance', 'tests.test_render_efficiency_3080',
            'tests.test_moge2_bridge_runtime.BridgeThreadingTests.test_result_freshness_expires_after_worker_loss'
        )
    }

    Invoke-ReleaseCheck -Name 'Parse PowerShell scripts' -Action { Test-PowerShellSources }
    Invoke-ReleaseCheck -Name 'TD Knowledge public wiring' -Action { Test-TDKnowledgeBridgeWiring }
    Invoke-ReleaseCheck -Name 'Worker preview contract' -Action { Test-DepthAnythingWrapperPreview }
    if ($Mode -eq 'Full') {
        Invoke-ReleaseCheck -Name 'Initializer and launcher smoke' -Action {
            Test-InitializerSmoke `
                -TemporaryDirectory $temporaryDirectory `
                -LocalConfig $localConfig
        }
    }
    if ($Config) {
        Invoke-ReleaseCheck -Name 'Read-only local configuration and runtime diagnostics' -Action {
            & (Join-Path $PSScriptRoot 'Diagnose-FlexShow.ps1') -Config $Config -Json
        }
    }

    if (-not $SkipPublicSync) {
        Invoke-ReleaseCheck -Name 'Publication safety' -Action {
            if (-not (Test-Path -LiteralPath $publicChecker -PathType Leaf)) {
                throw "Public-sync checker does not exist: $publicChecker"
            }
            if ($AllRefs) {
                Write-Host '[FlexShow release] Scan all local refs and public candidates'
                & $publicChecker -Scope All -SelfTest
            }
            else {
                Write-Host '[FlexShow release] Scan exact publish candidates and index'
                & $publicChecker -Scope Both -SelfTest
                Write-Host '[FlexShow release] Scan history reachable from HEAD'
                & $publicChecker -Scope History -Revision HEAD
            }
        }
    }

    $releasePassed = $true
    Write-Host "[FlexShow release] PASS ($Mode): all selected source checks completed. Live/GPU/venue acceptance was not performed."
}
finally {
    $notChecked = @('live_touchdesigner', 'gpu_inference', 'physical_sensors', 'headset', 'visual_acceptance',
                    'thermal_soak', 'live_5090_handoff', 'worker_environment_acceptance')
    if ($Mode -eq 'Quick') { $notChecked += @('full_unit_suite', 'synthetic_benchmark', 'initializer_smoke') }
    if (-not $Config) { $notChecked += 'local_runtime_readiness' }
    if ($SkipPublicSync) { $notChecked += 'publication_safety_external_gate_required' }
    if (-not $releasePassed) { $notChecked += 'remaining_source_checks_after_failure' }
    try {
        Write-FlexGpuLocalReport -Root $root -Path $reportPath -Value ([ordered]@{
            version = 'flexgpu-source-verification/v1'
            status = if ($releasePassed) { 'pass' } else { 'fail' }
            mode = $Mode.ToLowerInvariant()
            source = Get-FlexGpuVerificationSource -Root $root
            source_release_accepted = [bool]($releasePassed -and $Mode -eq 'Full' -and -not $SkipPublicSync)
            started_utc = $releaseStarted.ToString('o')
            completed_utc = [DateTime]::UtcNow.ToString('o')
            checks = $releaseChecks.ToArray()
            not_checked = $notChecked
            changed_installed_environments = $false
        })
        Write-Host "[FlexShow release] Local report: $reportPath"
    } finally {
        if (Test-Path -LiteralPath $localConfig) {
            Remove-Item -LiteralPath $localConfig -Force -ErrorAction SilentlyContinue
        }
        $temporaryParent = [System.IO.Path]::GetFullPath(
            [System.IO.Path]::GetDirectoryName($temporaryDirectory)
        )
        $temporaryLeaf = [System.IO.Path]::GetFileName($temporaryDirectory)
        if ($temporaryParent.TrimEnd('\') -eq $temporaryRoot.TrimEnd('\') -and
            $temporaryLeaf.StartsWith('flexshow-release-', [System.StringComparison]::Ordinal) -and
            (Test-Path -LiteralPath $temporaryDirectory -PathType Container)) {
            Remove-Item -LiteralPath $temporaryDirectory -Recurse -Force -ErrorAction SilentlyContinue
        }
        Pop-Location
    }
}
