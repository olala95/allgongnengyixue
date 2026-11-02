# Read-only preflight for M00-DEV03-AT. Must be run from actual repo root.
# Does not install packages, start services, migrate DB, or mutate git.
$ErrorActionPreference = 'Stop'
Write-Host '=== M00-DEV03-AT readonly preflight ==='
Write-Host ('PWD=' + (Get-Location).Path)
if (-not (Test-Path 'pyproject.toml')) { throw 'Not in repository root: pyproject.toml missing' }
if (-not (Test-Path 'contracts/p0_candidate_openapi.yaml')) { throw 'OpenAPI missing' }
if (Get-Command git -ErrorAction SilentlyContinue) {
    git status --short
    git branch --show-current
    git rev-parse HEAD
} else { Write-Host 'Git unavailable: report BLOCKED for git baseline checks' }
$hash = (Get-FileHash 'contracts/p0_candidate_openapi.yaml' -Algorithm SHA256).Hash.ToLowerInvariant()
Write-Host ('Candidate OpenAPI SHA256=' + $hash)
Write-Host ('Contract hash match=' + ($hash -eq 'd95f56d24b483f30469bbdb0aced6b6b83532acf330852fa9cf4ac76cebb7688'))
Write-Host 'Migrations:'
Get-ChildItem 'migrations/versions' -Filter '*.py' | Select-Object -ExpandProperty Name
Write-Host 'PG test definitions (static index; pytest collect-only required later):'
Get-ChildItem 'backend/tests' -Filter '*.py' | Select-String -Pattern '^def test_pg_|^def test_postgres|^def test_atomic' | ForEach-Object { Write-Host ($_.Path + ':' + $_.LineNumber + ' ' + $_.Line.Trim()) }
Write-Host 'Docker/PG NOT STARTED. CI NOT TRIGGERED. No PASS claim.'
