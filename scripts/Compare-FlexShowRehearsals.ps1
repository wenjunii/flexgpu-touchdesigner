<#
.SYNOPSIS
Compare two local v2 FlexGPU rehearsal exports.
.DESCRIPTION
Read-only. Prints sampled timing, observed live/stale fractions and marked
worker recovery. Suppresses deltas when recorded conditions or coverage
differ. Use AllowProviderChange only when the provider is the variable under
test. ExpectedProfile requires both reports to match the selected profile
label; it does not probe the GPU. Json writes a metadata-only summary to
stdout, not a file.

Exit: 0 comparable, 1 review needed, 2 invalid/missing reports.
No TouchDesigner, worker, dependency installation, or Git operation.
#>
#Requires -Version 5.1
[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)][string]$Baseline,
    [Parameter(Mandatory = $true)][string]$Candidate,
    [switch]$AllowProviderChange,
    [ValidateSet('3080ti_16gb', '4090', '5090')][string]$ExpectedProfile,
    [switch]$Json
)

$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot '_FlexShow.Common.ps1')
$root = Get-FlexShowRepositoryRoot
$python = Get-FlexShowPython
$tool = Join-Path $root 'tools/compare_rehearsals.py'
$arguments = @($python.PrefixArgs) + @('-B', $tool, "--baseline=$Baseline", "--candidate=$Candidate")
if ($AllowProviderChange) { $arguments += '--allow-provider-change' }
if ($ExpectedProfile) { $arguments += "--expected-profile=$($ExpectedProfile.ToLowerInvariant())" }
if ($Json) { $arguments += '--json' }

# Wait for GUI-subsystem interpreters too, preserving stdout and exit status.
$PSNativeCommandUseErrorActionPreference = $false
& $python.Executable @arguments | Write-Output
exit $LASTEXITCODE
