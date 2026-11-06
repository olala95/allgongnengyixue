[CmdletBinding()]
param(
 [string]$RepoRoot=(Resolve-Path (Join-Path $PSScriptRoot '..\..\..')).Path,
 [int]$Port=55433
)
$ErrorActionPreference='Stop'
$runId='gdec04_'+[DateTime]::UtcNow.ToString('yyyyMMdd_HHmmss')+'_'+[Guid]::NewGuid().ToString('N').Substring(0,8)
$containerName='gdec04-pg16-'+$runId
$dbName='fm_v14_synthetic_gdec04_'+[DateTime]::UtcNow.ToString('yyyyMMddHHmmss')+'_'+[Guid]::NewGuid().ToString('N').Substring(0,6)
$password=[Guid]::NewGuid().ToString('N')+[Guid]::NewGuid().ToString('N')
$containerId=$null
$exitCode=2
$outDir=Join-Path $PSScriptRoot ('runs\'+$runId)
New-Item -ItemType Directory -Path $outDir -Force | Out-Null

$coreSql=Join-Path $outDir 'core_contracts.pg16_candidate.sql'
$prepareScript=Join-Path $PSScriptRoot 'prepare_gdec04_pg16_candidate.py'
$baseTest=Join-Path $RepoRoot '04_方案编写工作区\20261102_架构优化升级与模块补齐\tests\pg16_contract_regression.sql'
$gdecTest=Join-Path $PSScriptRoot 'tests\pg16_gdec04_regression.sql'
if(-not (Test-Path -LiteralPath $prepareScript)) { throw "Required preparation script missing: $prepareScript" }
if(-not (Get-Command python -ErrorAction SilentlyContinue)) { throw 'Python CLI unavailable; PG16 remains NOT_RUN' }
& python $prepareScript --output $coreSql
if($LASTEXITCODE -ne 0 -or -not (Test-Path -LiteralPath $coreSql)) { throw 'Candidate core SQL preparation failed; authoritative SingleSource was not modified' }
foreach($p in @($coreSql,$baseTest,$gdecTest)) {
 if(-not (Test-Path -LiteralPath $p)) { throw "Required test asset missing: $p" }
}
if(-not (Get-Command docker -ErrorAction SilentlyContinue)) { throw 'Docker CLI unavailable; PG16 remains NOT_RUN' }

$listener=[Net.Sockets.TcpListener]::new([Net.IPAddress]::Parse('127.0.0.1'),$Port)
try { $listener.Start() } finally { $listener.Stop() }

function Invoke-DockerLogged {
 param([string]$Name,[string[]]$Args)
 $output=& docker @Args 2>&1 | Out-String
 $nativeExit=$LASTEXITCODE
 $output | Out-File -LiteralPath (Join-Path $outDir ($Name+'.log')) -Encoding utf8
 if($nativeExit -ne 0) { throw "$Name failed with exit $nativeExit" }
 return $output.Trim()
}
function To-ContainerPath {
 param([string]$Path)
 $relative=[IO.Path]::GetRelativePath($RepoRoot,$Path).Replace('\','/')
 return '/workspace/'+$relative
}

try {
 $RepoRoot=(Resolve-Path -LiteralPath $RepoRoot).Path
 $gitSha='UNKNOWN'
 if(Get-Command git -ErrorAction SilentlyContinue) {
  $gitSha=(& git -C $RepoRoot rev-parse HEAD 2>$null | Out-String).Trim()
 }
 $null=Invoke-DockerLogged 'docker_pull' @('pull','postgres:16')
 $imageId=Invoke-DockerLogged 'docker_image_id' @('image','inspect','postgres:16','--format','{{.Id}}')
 $repoDigest=Invoke-DockerLogged 'docker_repo_digest' @('image','inspect','postgres:16','--format','{{json .RepoDigests}}')
 $mount="type=bind,source=$RepoRoot,target=/workspace,readonly"
 $containerId=Invoke-DockerLogged 'container_create' @(
  'run','--detach','--rm','--name',$containerName,
  '--label','fm.gdec04=owned','--label',("fm.run_id="+$runId),
  '--publish',("127.0.0.1:{0}:5432" -f $Port),
  '--tmpfs','/var/lib/postgresql/data:rw,nosuid,noexec,size=512m',
  '--mount',$mount,
  '--env','POSTGRES_USER=postgres',
  '--env',("POSTGRES_PASSWORD="+$password),
  '--env',("POSTGRES_DB="+$dbName),
  'postgres:16'
 )
 if($containerId -notmatch '^[0-9a-f]{64}$') { throw 'Unexpected container identity' }

 $ready=$false
 for($i=0;$i -lt 45;$i++) {
  & docker exec $containerId pg_isready -U postgres -d $dbName 2>$null | Out-Null
  if($LASTEXITCODE -eq 0) { $ready=$true; break }
  Start-Sleep -Seconds 2
 }
 if(-not $ready) { throw 'Disposable PG16 container did not become ready' }

 $sqlPaths=@(
  (To-ContainerPath $coreSql),
  (To-ContainerPath $baseTest),
  (To-ContainerPath $gdecTest)
 )
 $sqlNames=@('core_contracts_pg16_candidate','existing_m02_pg16_regression','gdec04_pg16_regression')
 for($i=0;$i -lt $sqlPaths.Count;$i++) {
  $logPath=Join-Path $outDir ($sqlNames[$i]+'.log')
  $output=& docker exec -e ("PGPASSWORD="+$password) $containerId psql -U postgres -d $dbName -v ON_ERROR_STOP=1 -f $sqlPaths[$i] 2>&1 | Out-String
  $nativeExit=$LASTEXITCODE
  $output | Out-File -LiteralPath $logPath -Encoding utf8
  if($nativeExit -ne 0) { throw ($sqlNames[$i]+' failed with exit '+$nativeExit) }
 }

 $version=Invoke-DockerLogged 'pg_version' @('exec','-e',("PGPASSWORD="+$password),$containerId,'psql','-U','postgres','-d',$dbName,'-Atc','SHOW server_version_num')
 if($version -notmatch '^16') { throw 'PG server version is not PostgreSQL 16' }
 $exitCode=0
 [ordered]@{
  run_id=$runId; status='PG16_SQL_CANDIDATE_TESTS_COMPLETED';
  git_sha=$gitSha; database=$dbName; port=$Port; server_version_num=$version;
  container_id=$containerId; image_id=$imageId; repo_digest=$repoDigest;
  base_m02_pg16_sql='EXECUTED'; gdec04_pg16_sql='EXECUTED';
  full_runtime_integration='NOT_RUN'; independent_judge='NOT_RUN'; owner_cr_approval='NOT_APPROVED'
 } | ConvertTo-Json -Depth 6 | Out-File -LiteralPath (Join-Path $outDir 'run_receipt.json') -Encoding utf8
 Write-Output "PG16 SQL candidate tests completed. Runtime integration and independent acceptance remain separate."
}
catch {
 $safeType=$_.Exception.GetType().Name
 [ordered]@{
  run_id=$runId; status='BLOCKED_OR_FAILED'; exception_type=$safeType;
  pg16='NOT_RUN_UNLESS_EXECUTION_LOGS_PROVE_START'; production_target='FORBIDDEN';
  independent_judge='NOT_RUN'; release='HOLD'
 } | ConvertTo-Json -Depth 4 | Out-File -LiteralPath (Join-Path $outDir 'run_receipt.json') -Encoding utf8
 Write-Output "GDEC04 runner stopped: $safeType; evidence directory: $outDir"
 $exitCode=2
}
finally {
 if($containerId -match '^[0-9a-f]{64}$') {
  $owner=& docker inspect --format '{{index .Config.Labels "fm.run_id"}}' $containerId 2>$null
  if($LASTEXITCODE -eq 0 -and $owner -eq $runId) {
   & docker stop $containerId *> (Join-Path $outDir 'owned_container_stop.log')
  }
 }
}
exit $exitCode
