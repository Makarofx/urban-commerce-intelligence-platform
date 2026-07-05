<#
.SYNOPSIS
Runs the final local portfolio verification workflow after real raw data is available.

.DESCRIPTION
Use this after placing the five required raw datasets under data/raw/ and installing
the project environment with pip install -e ".[dev]". Runtime URL and Docker checks
are optional because they require API/Streamlit services and Docker Desktop to be
available on the local machine.
#>

[CmdletBinding()]
param(
    [int]$M5ItemLimit = 500,
    [int]$ForecastHorizon = 28,
    [int]$MaxSeries = 20,
    [switch]$CheckRuntimeUrls,
    [switch]$CheckDockerRuntime
)

$ErrorActionPreference = "Stop"
$ProjectRoot = Split-Path -Parent $PSScriptRoot
Set-Location $ProjectRoot

function Invoke-UrbanCommerceCli {
    param(
        [Parameter(Mandatory = $true)]
        [string[]]$Arguments
    )

    $display = "python -m urban_commerce.cli " + ($Arguments -join " ")
    Write-Host ""
    Write-Host "==> $display"
    & python -m urban_commerce.cli @Arguments
    if ($LASTEXITCODE -ne 0) {
        throw "Command failed with exit code ${LASTEXITCODE}: $display"
    }
}

Invoke-UrbanCommerceCli @("write-data-checklist")
Invoke-UrbanCommerceCli @("validate-raw-data")

Invoke-UrbanCommerceCli @(
    "run-pipeline",
    "--m5-item-limit",
    [string]$M5ItemLimit,
    "--forecast-horizon",
    [string]$ForecastHorizon,
    "--max-series",
    [string]$MaxSeries
)

Invoke-UrbanCommerceCli @("write-business-report")
Invoke-UrbanCommerceCli @("write-business-metrics")

$auditArgs = @("audit-readiness")
if ($CheckRuntimeUrls) {
    $auditArgs += @(
        "--api-url",
        "http://127.0.0.1:8000/health",
        "--dashboard-url",
        "http://127.0.0.1:8501"
    )
}
if ($CheckDockerRuntime) {
    $auditArgs += "--check-docker-runtime"
}

Invoke-UrbanCommerceCli $auditArgs

Write-Host ""
Write-Host "Final portfolio verification finished. Review reports/portfolio_readiness_report.md."
