$ErrorActionPreference = 'Stop'
$base = 'http://127.0.0.1:8766'
$live = Invoke-RestMethod -Uri "$base/health/live" -Method GET
if ($live.status -ne 'alive') { throw 'Liveness failed' }
try {
    Invoke-WebRequest -Uri "$base/health/ready" -Method GET -ErrorAction Stop | Out-Null
    throw 'Readiness MUST fail with 503 in DEV-03'
} catch {
    if (-not $_.Exception.Response -or [int]$_.Exception.Response.StatusCode -ne 503) { throw }
}
Write-Host 'PASS: /health/live=200; /health/ready=503 (expected).'
