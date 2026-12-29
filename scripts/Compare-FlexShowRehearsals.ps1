<#
.SYNOPSIS
Compare two local v2 or v3 FlexGPU rehearsal exports.
.DESCRIPTION
Read-only. Prints sampled timing, observed live/stale fractions and marked
worker recovery. Suppresses deltas when recorded conditions or coverage
differ. Use AllowProviderChange only when the provider is the variable under
test. ExpectedProvider checks both reports against one provider instead;
do not combine it with AllowProviderChange. ExpectedProfile requires both
reports to match the selected profile label; it does not probe the GPU.
Json writes a metadata-only summary to
stdout, not a file. V3 checks sampled RGB/XYZ sizing, active look and geometry
settings. A v2/v3 pair requires review. Two v2 files retain their older scope
unless RequireMonitor is set. RequireMonitor requires v3 data in both files;
it does not require the optional round-trip probe or a currently open viewer.
Two 3080 Performance exports also compare generator FPS, geometry Hz,
temperature, GPU load, VRAM and thermal flags. Do not mix a Performance
test and a regular rehearsal. Missing counters are not treated as zero.

Exit: 0 comparable, 1 review needed, 2 invalid/missing reports.
No TouchDesigner, worker, dependency installation, or Git operation.
.EXAMPLE
.\scripts\Compare-FlexShowRehearsals.ps1 -Baseline .\a.json -Candidate .\b.json -ExpectedProfile 5090 -ExpectedProvider moge2 -RequireMonitor
Compare a 5090 worker candidate to a MoGe-2 baseline on the same stage.
#>
#Requires -Version 5.1
[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)][string]$Baseline,
    [Parameter(Mandatory = $true)][string]$Candidate,
    [switch]$AllowProviderChange,
    [ValidateSet('3080ti_16gb', '4090', '5090')][string]$ExpectedProfile,
    [ValidateSet('moge2', 'depth_anything')][string]$ExpectedProvider,
    [switch]$RequireMonitor,
    [switch]$Json
)

$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot '_FlexShow.Common.ps1')
$root = Get-FlexShowRepositoryRoot
$python = Get-FlexShowPython
$tool = Join-Path $root 'tools/compare_rehearsals.py'
$arguments = @($python.PrefixArgs) + @('-B', $tool, "--baseline=$Baseline", "--candidate=$Candidate")
if ($AllowProviderChange) { $arguments += '--allow-provider-change' }
if ($RequireMonitor) { $arguments += '--require-monitor' }
if ($ExpectedProfile) { $arguments += "--expected-profile=$($ExpectedProfile.ToLowerInvariant())" }
if ($ExpectedProvider) { $arguments += "--expected-provider=$($ExpectedProvider.ToLowerInvariant())" }
if ($Json) { $arguments += '--json' }

# Wait for GUI-subsystem interpreters too, preserving stdout and exit status.
$PSNativeCommandUseErrorActionPreference = $false
& $python.Executable @arguments | Write-Output
exit $LASTEXITCODE
