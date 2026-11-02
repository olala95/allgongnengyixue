$ErrorActionPreference = 'Stop'
Set-Location (Join-Path $PSScriptRoot '..')
if (-not (Test-Path '.venv\Scripts\python.exe')) {
    Write-Error 'No .venv. Run py -3.13 -m venv .venv, then .\.venv\Scripts\python.exe -m pip install -e ".[dev]"'
}
$env:PN_ENVIRONMENT = 'local'
Write-Host 'Starting DEV-03 database foundation on 127.0.0.1:8766 (NO business endpoints).'
.\.venv\Scripts\python.exe -m uvicorn nutrition_agent.main:app --host 127.0.0.1 --port 8766
