[CmdletBinding()]
param(
    [string]$WorkbookPath = "",
    [string]$ReportPath = ""
)

Write-Warning "Legacy filename only. This validator targets WPS Office; Microsoft Excel is not required."
$target = Join-Path $PSScriptRoot "verify_v03_wps_desktop.ps1"
& $target -WorkbookPath $WorkbookPath -ReportPath $ReportPath
exit $LASTEXITCODE
