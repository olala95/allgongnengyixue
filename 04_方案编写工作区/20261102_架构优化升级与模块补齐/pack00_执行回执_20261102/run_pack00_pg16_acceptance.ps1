# Starts a NEW disposable PG16 container only. Never reuses existing DBs/volumes.
# Does not push, run remote CI, modify source, or grant Pack1 release.
[CmdletBinding()]
param(
 [string]$CodeRoot=(Join-Path $PSScriptRoot '..\..\..\99_审阅缓存\code_workspace_dev03\M00_DEV03_project'),
 [string]$PythonExe=(Join-Path $PSScriptRoot '..\..\..\99_审阅缓存\code_workspace_dev03\.venv-pack00\Scripts\python.exe')
)
$ErrorActionPreference='Stop'
$runId='p00_'+[DateTime]::UtcNow.ToString('yyyyMMdd_HHmmss')+'_'+[Guid]::NewGuid().ToString('N').Substring(0,8)
$taskContainerName='pack00-pg16-'+$runId
$taskContainerId=$null
$taskOutput=Join-Path $PSScriptRoot ('pg16_runs\'+$runId)
New-Item -ItemType Directory -Path $taskOutput -Force | Out-Null
$envNames=@('PN_ENVIRONMENT','PN_DB_ENABLED','PN_DATABASE_URL','PYTHONPATH','PYTHONPYCACHEPREFIX','PYTHONDONTWRITEBYTECODE','PYTHONUTF8','POSTGRES_USER','POSTGRES_DB','POSTGRES_PASSWORD','PACK00_DISPOSABLE_RUN_ID')
$oldEnv=@{}
foreach ($key in $envNames) {$oldEnv[$key]=[Environment]::GetEnvironmentVariable($key,'Process')}
$scriptExit=2
function Invoke-LoggedNative {
 param([string]$Name,[string]$Exe,[string[]]$ArgumentList)
 $text=& $Exe @ArgumentList 2>&1 | Out-String
 $nativeExit=$LASTEXITCODE
 $text | Out-File -LiteralPath (Join-Path $taskOutput ($Name+'.log')) -Encoding utf8
 if ($nativeExit -ne 0) {throw ($Name+' failed with exit '+$nativeExit)}
 return $text.Trim()
}
try {
 $CodeRoot=(Resolve-Path -LiteralPath $CodeRoot).Path
 $driver=Join-Path $PSScriptRoot 'pack00_pg16_driver.py'
 $source=Get-Content -Raw -LiteralPath (Join-Path $PSScriptRoot 'dev03_source_manifest.json') | ConvertFrom-Json
 foreach ($file in $source.files) {
  $resolvedSource=Join-Path $CodeRoot $file.path
  if ((Get-FileHash -LiteralPath $resolvedSource -Algorithm SHA256).Hash.ToLowerInvariant() -ne $file.sha256) {throw ('Source changed; re-inventory '+$file.path)}
 }
 if (-not (Test-Path -LiteralPath $PythonExe)) {
  $venvDirectory=Split-Path (Split-Path $PythonExe -Parent) -Parent
  & py -3.13 -m venv $venvDirectory
  if ($LASTEXITCODE -ne 0) {throw 'Install Python 3.13 and create sandbox venv first'}
 }
 $PythonExe=(Resolve-Path -LiteralPath $PythonExe).Path
 $version=Invoke-LoggedNative 'python_version' $PythonExe @('--version')
 if ($version -notmatch '^Python 3\.13\.') {throw 'Python 3.13 is required by source'}
 $null=Invoke-LoggedNative 'dependencies' $PythonExe @('-m','pip','install','--disable-pip-version-check','--index-url','https://pypi.org/simple','-r',(Join-Path $PSScriptRoot 'dev03_resolved_environment.txt'))
 $null=Invoke-LoggedNative 'pip_check' $PythonExe @('-m','pip','check')
 if (-not (Get-Command docker -ErrorAction SilentlyContinue)) {throw 'Install Docker Desktop with Linux containers first'}
 & docker version --format '{{.Server.Version}}' 2>$null | Out-Null
 if ($LASTEXITCODE -ne 0) {
  $desktop=Join-Path $env:ProgramFiles 'Docker\Docker\Docker Desktop.exe'
  if (-not (Test-Path -LiteralPath $desktop)) {throw 'Docker engine unavailable and Docker Desktop not found'}
  Start-Process -FilePath $desktop -WindowStyle Hidden
  $engineReady=$false
  for ($i=0;$i -lt 30;$i++) {
   Start-Sleep -Seconds 3
   & docker version --format '{{.Server.Version}}' 2>$null | Out-Null
   if ($LASTEXITCODE -eq 0) {$engineReady=$true;break}
  }
  if (-not $engineReady) {throw 'Docker engine did not start; check Desktop Linux/WSL2 setup'}
 }
 $null=Invoke-LoggedNative 'docker_version' 'docker' @('version','--format','{{json .Server}}')
 # Refuse occupied fixed DEV03 target instead of connecting to an unknown instance.
 $listener=[Net.Sockets.TcpListener]::new([Net.IPAddress]::Parse('127.0.0.1'),55432)
 try {$listener.Start()} finally {$listener.Stop()}
 $env:POSTGRES_USER='dev03';$env:POSTGRES_DB='nutrition_dev03'
 $env:POSTGRES_PASSWORD=[Guid]::NewGuid().ToString('N')+[Guid]::NewGuid().ToString('N')
 $null=Invoke-LoggedNative 'docker_pull' 'docker' @('pull','postgres:16')
 $taskContainerId=Invoke-LoggedNative 'docker_create_owned' 'docker' @('run','-d','--rm','--name',$taskContainerName,
  '--label','fm.pack=pack00','--label',('fm.run_id='+$runId),'--restart=no',
  '--publish','127.0.0.1:55432:5432','--tmpfs','/var/lib/postgresql/data:rw,nosuid,noexec,size=512m',
  '--env','POSTGRES_USER','--env','POSTGRES_PASSWORD','--env','POSTGRES_DB','postgres:16')
 if ($taskContainerId -notmatch '^[0-9a-f]{64}$') {throw 'Unexpected new container identity'}
 $inspection=& docker inspect --format '{{json .}}' $taskContainerId | ConvertFrom-Json
 if ($LASTEXITCODE -ne 0 -or $inspection.Config.Labels.'fm.run_id' -ne $runId -or $inspection.Config.Labels.'fm.pack' -ne 'pack00') {throw 'Owned container label mismatch'}
 $binding=$inspection.NetworkSettings.Ports.'5432/tcp'
 if ($binding.Count -ne 1 -or $binding[0].HostIp -ne '127.0.0.1' -or $binding[0].HostPort -ne '55432') {throw 'Container is not isolated at fixed loopback target'}
 if (-not ($inspection.Mounts | Where-Object {$_.Type -eq 'tmpfs' -and $_.Destination -eq '/var/lib/postgresql/data'})) {throw 'Disposable in-memory data mount missing'}
 # Only non-secret inspect fields are retained; Config.Env is never logged.
 [ordered]@{run_id=$runId;container_id=$taskContainerId;name=$taskContainerName;image_id=$inspection.Image;labels=$inspection.Config.Labels;ports=$inspection.NetworkSettings.Ports;mounts=$inspection.Mounts} |
  ConvertTo-Json -Depth 8 | Out-File -LiteralPath (Join-Path $taskOutput 'container_identity.json') -Encoding utf8
 $null=Invoke-LoggedNative 'image_digests' 'docker' @('image','inspect','postgres:16','--format','{{json .RepoDigests}}')
 $dbReady=$false
 for ($i=0;$i -lt 30;$i++) {
  & docker exec $taskContainerId pg_isready -U dev03 -d nutrition_dev03 2>$null | Out-Null
  if ($LASTEXITCODE -eq 0) {$dbReady=$true;break}
  Start-Sleep -Seconds 2
 }
 if (-not $dbReady) {throw 'New PG16 container not ready'}
 $env:PN_ENVIRONMENT='local';$env:PN_DB_ENABLED='true'
 $env:PN_DATABASE_URL='postgresql+psycopg://dev03:'+$env:POSTGRES_PASSWORD+'@127.0.0.1:55432/nutrition_dev03'
 $env:PACK00_DISPOSABLE_RUN_ID=$runId
 $env:PYTHONPATH=Join-Path $CodeRoot 'backend\src'
 $env:PYTHONPYCACHEPREFIX=Join-Path $taskOutput 'pycache';$env:PYTHONDONTWRITEBYTECODE='1';$env:PYTHONUTF8='1'
 & $PythonExe $driver --code-root $CodeRoot --evidence-root $taskOutput --run-id $runId *> (Join-Path $taskOutput 'driver_console.log')
 $scriptExit=$LASTEXITCODE
 Write-Output ('Local acceptance exit='+$scriptExit+'; CI=NOT_RUN; independent release=NOT_APPROVED; Pack1=HOLD')
} catch {
 # Only controlled error summaries; never print an environment URL/password.
 $safeFailure=$_.Exception.GetType().Name
 [ordered]@{run_id=$runId;status='FAIL_OR_ENVIRONMENT_BLOCKED';exception_type=$safeFailure;L1_PG16='NOT_RUN_UNLESS_DRIVER_RECEIPT_PROVES_EXECUTION';CI='NOT_RUN';Pack1='HOLD'} |
  ConvertTo-Json | Out-File -LiteralPath (Join-Path $taskOutput 'launcher_failure.json') -Encoding utf8
 Write-Output ('Pack00 stopped: '+$safeFailure+'; evidence='+$taskOutput)
 $scriptExit=2
} finally {
 if ($taskContainerId -match '^[0-9a-f]{64}$') {
  $ownerRun=& docker inspect --format '{{index .Config.Labels "fm.run_id"}}' $taskContainerId 2>$null
  if ($LASTEXITCODE -eq 0 -and $ownerRun -eq $runId) {
   # Stop only the container created by THIS invocation; --rm removes its tmpfs.
   & docker stop $taskContainerId *> (Join-Path $taskOutput 'owned_container_stop.log')
  }
 }
 foreach ($key in $envNames) {[Environment]::SetEnvironmentVariable($key,$oldEnv[$key],'Process')}
 $hashes=Get-ChildItem -LiteralPath $taskOutput -File | ForEach-Object {
  [ordered]@{file=$_.Name;sha256=(Get-FileHash -LiteralPath $_.FullName -Algorithm SHA256).Hash.ToLowerInvariant()}
 }
 $hashes | ConvertTo-Json -Depth 4 | Out-File -LiteralPath (Join-Path $taskOutput 'log_sha256.json') -Encoding utf8
}
exit $scriptExit
