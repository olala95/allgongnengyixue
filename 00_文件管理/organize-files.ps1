param([switch]$Apply)
$ErrorActionPreference = 'Stop'
$workspaceRoot = (Resolve-Path -LiteralPath 'D:\功能医学agent').Path.TrimEnd('\')
$workspacePrefix = $workspaceRoot + '\'
$managementRoot = Join-Path $workspaceRoot '00_文件管理'

function Assert-WorkspacePath([string]$Path) {
    $absolute = [IO.Path]::GetFullPath($Path)
    if (-not $absolute.StartsWith($workspacePrefix, [StringComparison]::OrdinalIgnoreCase)) {
        throw "路径超出工作区或指向工作区根目录：$absolute"
    }
    return $absolute
}
function Relative-WorkspacePath([string]$Path) {
    return (Assert-WorkspacePath $Path).Substring($workspacePrefix.Length).Replace('\','/')
}

$moves = [Collections.Generic.List[object]]::new()
function Add-Move([string]$SourceRelative, [string]$DestinationRelative, [string]$Reason) {
    $source = Assert-WorkspacePath (Join-Path $workspaceRoot $SourceRelative)
    $destination = Assert-WorkspacePath (Join-Path $workspaceRoot $DestinationRelative)
    if (-not (Test-Path -LiteralPath $source)) { throw "源路径不存在：$source" }
    if (Test-Path -LiteralPath $destination) { throw "目标已存在，拒绝覆盖：$destination" }
    if ($destination.StartsWith($source + '\', [StringComparison]::OrdinalIgnoreCase)) {
        throw "目标不能位于源目录内部：$destination"
    }
    $moves.Add([pscustomobject]@{
        source = $source; destination = $destination
        is_directory = (Get-Item -LiteralPath $source -Force).PSIsContainer
        reason = $Reason
    })
}

foreach ($file in Get-ChildItem -LiteralPath $workspaceRoot -File -Force) {
    $destinationFolder = switch -Regex ($file.Name) {
        '^功能医学健康管理Agent_项目总控(清单|台账)_V1\.2\.' { '01_项目总控'; break }
        '^功能医学健康管理Agent_项目总控(清单|台账)_V1\.1\.' { '01_项目总控/90_历史版本/V1.1'; break }
        '^(00_Codex开发总控手册_|Codex开发包路线图与验收台账_)' { '01_项目总控/开发交接参考'; break }
        '^01_P0架构裁决' { '02_架构与跨模块契约/01_P0架构候选'; break }
        '^CR-FACT01-032_' { '02_架构与跨模块契约/02_CR032_对象归属'; break }
        '^(CR-M01-033_|M01_身份字段契约交叉复核报告_)' { '02_架构与跨模块契约/03_CR033_身份字段'; break }
        '^M00_总体架构审查' { '03_模块方案/M00_工程底座/00_总体审查'; break }
        '^M00-DEV03验收补齐_' { '03_模块方案/M00_工程底座/DEV03_验收任务/90_历史参考'; break }
        '^M00-DEV05_' { '03_模块方案/M00_工程底座/DEV05_异步任务'; break }
        '^M00-DEV06_' { '03_模块方案/M00_工程底座/DEV06_工程治理'; break }
        '^M01_总体架构审查' { '03_模块方案/M01_身份与授权/00_总体审查'; break }
        '^M01-AUTH01_' { '03_模块方案/M01_身份与授权/AUTH01_账户与健康主体'; break }
        '^M01-AUTH02_' { '03_模块方案/M01_身份与授权/AUTH02_关系监护与角色'; break }
        '^M01-AUTH03_' { '03_模块方案/M01_身份与授权/AUTH03_同意策略与授权'; break }
        '^M01-AUTH04_' { '03_模块方案/M01_身份与授权/AUTH04_撤权与传播'; break }
        '^M02-FACT01-00_.*V1\.0候选版\.docx$' { '03_模块方案/M02_健康事实与HFG/90_历史版本'; break }
        '^M02-FACT01-00_' { '03_模块方案/M02_健康事实与HFG/01_总体设计与审查_候选'; break }
        '^02_M02健康事实' { '03_模块方案/M02_健康事实与HFG/02_HFG基础规格_候选'; break }
        '^03_DomainCapabilityContract' { '03_模块方案/M04_动态决策与领域能力'; break }
        default { throw "发现未分类的根目录文件，请先确认分类：$($file.Name)" }
    }
    Add-Move $file.Name "$destinationFolder/$($file.Name)" '分散文件按用途与模块归组，保留原文件名'
}

Add-Move 'M00-DEV03-AT' '03_模块方案/M00_工程底座/DEV03_验收任务/M00-DEV03-AT' '成套任务包整体保留内部结构'
Add-Move 'M00-DEV04_可靠事件系统_Codex正式开发包_V1.0' '03_模块方案/M00_工程底座/DEV04_可靠事件/M00-DEV04_可靠事件系统_Codex正式开发包_V1.0' '成套任务包整体保留内部结构'
Add-Move '方案定稿工作区_20261031' '04_方案编写工作区/方案定稿工作区_20261031' '保留原编写约定与原目录名'
Add-Move 'Agent项目_当前工作资料包_20261031' '90_来源资料包/Agent项目_当前工作资料包_20261031' '来源包整体归档；其中现行参考基线仍有效，归档不代表作废'
Add-Move 'review_work' '99_审阅缓存/review_work' '将文本提取、临时脚本与正式方案分开'
Add-Move '.review_architecture' '99_审阅缓存/.review_architecture' '保留隐藏审阅缓存'

$destinations = @($moves | ForEach-Object { $_.destination })
if (@($destinations | Sort-Object -Unique).Count -ne $destinations.Count) { throw '目标路径重复' }
$allOriginalFiles = @(Get-ChildItem -LiteralPath $workspaceRoot -File -Recurse -Force | Where-Object {
    -not $_.FullName.StartsWith($managementRoot + '\', [StringComparison]::OrdinalIgnoreCase)
})
$inventory = [Collections.Generic.List[object]]::new()
foreach ($file in $allOriginalFiles) {
    $matchingMoves = @($moves | Where-Object {
        $file.FullName.Equals($_.source, [StringComparison]::OrdinalIgnoreCase) -or
        ($_.is_directory -and $file.FullName.StartsWith($_.source + '\', [StringComparison]::OrdinalIgnoreCase))
    })
    if ($matchingMoves.Count -ne 1) { throw "文件没有唯一迁移规则：$($file.FullName)" }
    $entry = $matchingMoves[0]
    $newPath = Assert-WorkspacePath ($entry.destination + $file.FullName.Substring($entry.source.Length))
    if ($newPath.Length -ge 250) { throw "移动后路径过长，需调整分类：$newPath" }
    $inventory.Add([pscustomobject]@{
        old_relative_path = Relative-WorkspacePath $file.FullName
        new_relative_path = Relative-WorkspacePath $newPath
        old_path = $file.FullName; new_path = $newPath
        size_bytes = $file.Length
        sha256 = (Get-FileHash -LiteralPath $file.FullName -Algorithm SHA256).Hash.ToLowerInvariant()
        last_write_time = $file.LastWriteTime.ToString('o')
    })
}

$plan = [ordered]@{
    workspace_root = $workspaceRoot
    scope = '仅整理当前工作区所提供的部分项目资料，不代表完整项目盘点'
    file_count = $inventory.Count
    total_bytes = ($inventory | Measure-Object size_bytes -Sum).Sum
    moves = $moves.ToArray()
    files = $inventory.ToArray()
}
$planPath = Join-Path $managementRoot '整理前清单与移动计划.json'
$plan | ConvertTo-Json -Depth 8 | Set-Content -LiteralPath $planPath -Encoding utf8

if (-not $Apply) {
    [pscustomobject]@{ mode = 'PREVIEW'; original_files = $inventory.Count; move_operations = $moves.Count; max_new_path_length = ($inventory | ForEach-Object { $_.new_path.Length } | Measure-Object -Maximum).Maximum; plan = $planPath } | ConvertTo-Json
    exit 0
}

# Before every directory move, recheck both absolute paths and reject overwrites.
$completed = [Collections.Generic.List[object]]::new()
foreach ($entry in $moves) {
    $source = Assert-WorkspacePath $entry.source
    $destination = Assert-WorkspacePath $entry.destination
    if (-not (Test-Path -LiteralPath $source)) { throw "移动前源已变化：$source" }
    if (Test-Path -LiteralPath $destination) { throw "移动前目标已存在：$destination" }
    $parent = Assert-WorkspacePath (Split-Path -Parent $destination)
    [void](New-Item -ItemType Directory -Path $parent -Force)
    Move-Item -LiteralPath $source -Destination $destination -ErrorAction Stop
    $completed.Add($entry)
    $completed.ToArray() | ConvertTo-Json -Depth 5 | Set-Content -LiteralPath (Join-Path $managementRoot '已完成移动记录.json') -Encoding utf8
}

$mismatches = [Collections.Generic.List[string]]::new()
foreach ($file in $inventory) {
    if (-not (Test-Path -LiteralPath $file.new_path -PathType Leaf)) { $mismatches.Add("缺文件：$($file.new_path)"); continue }
    $current = Get-Item -LiteralPath $file.new_path -Force
    $hash = (Get-FileHash -LiteralPath $file.new_path -Algorithm SHA256).Hash.ToLowerInvariant()
    if ($current.Length -ne $file.size_bytes -or $hash -ne $file.sha256) { $mismatches.Add("内容不一致：$($file.new_path)") }
}
$inventory | Select-Object old_relative_path,new_relative_path,size_bytes,sha256 | Export-Csv -LiteralPath (Join-Path $managementRoot '原路径与新路径对照.csv') -NoTypeInformation -Encoding utf8BOM
$verification = [ordered]@{
    status = $(if ($mismatches.Count -eq 0) { 'PASS' } else { 'FAIL' })
    checked_original_files = $inventory.Count
    original_total_bytes = $plan.total_bytes
    completed_move_operations = $completed.Count
    missing_or_changed = $mismatches.ToArray()
    meaning = '此结果仅验证文件整理前后内容一致，不是方案审批或系统运行验收结果'
}
$verification | ConvertTo-Json -Depth 6 | Set-Content -LiteralPath (Join-Path $managementRoot '原件完整性校验.json') -Encoding utf8
if ($mismatches.Count -ne 0) { throw ($mismatches -join "`n") }
$verification | ConvertTo-Json -Depth 6
